import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
THIS_DIR = Path(__file__).resolve().parent
SHARED_DIR = THIS_DIR.parent.parent
SRC_CIR = SHARED_DIR / "New_3Branch_100k_1M_10M.cir"
REL_MODELS = r"..\..\..\models"
REL_BIAS = r"..\.."

BASE_J309_BETA = 4.682e-3
BASE_J309_VTO = -2.075
BASE_J309_LAM = 14.5e-3
BASE_J309_CGD = 6.2e-12
BASE_J309_CGS = 6.2e-12

BASE_JFE_BETA = 14.24e-3
BASE_JFE_VTO = -0.975

FREQS = [10, 100, 1e3, 1e4, 1e5, 1e6, 3e6, 1e7]
FLABELS = ["10", "100", "1k", "10k", "100k", "1M", "3M", "10M"]


def db20(x):
    if x is None or x <= 0 or math.isnan(x):
        return float("nan")
    return 20.0 * math.log10(x)


def load_base_lines():
    out = []
    for line in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if line.startswith(".lib "):
            nm = Path(line.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".lib {REL_MODELS}\\{nm}")
        elif line.startswith(".loadbias "):
            nm = Path(line.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".loadbias {REL_BIAS}\\{nm}")
        elif line.startswith(".meas AC "):
            continue
        elif line.startswith(".ac "):
            out.append(".ac dec 50 1 30Meg")
        else:
            out.append(line)
    return out


def make_netlist(
    base_lines,
    *,
    mode: str,
    dvto=0.0,
    dbeta_pct=0.0,
    dlam_pct=0.0,
    dcap_pct=0.0,
    jfe_dvto=0.0,
    jfe_dbeta_pct=0.0,
    extra_opts=None,
):
    """mode in ('op', 'vin', 'p7', 'm3', 'noise')"""
    b309 = BASE_J309_BETA * (1.0 + dbeta_pct / 100.0)
    v309 = BASE_J309_VTO + dvto
    l309 = BASE_J309_LAM * (1.0 + dlam_pct / 100.0)
    cgd = BASE_J309_CGD * (1.0 + dcap_pct / 100.0)
    cgs = BASE_J309_CGS * (1.0 + dcap_pct / 100.0)

    extra = [
        f".model MMBFJ309_MM NJF(Beta={b309:.6g} Betatce=-0.5 Rd=1 Rs=1 Lambda={l309:.6g} Vto={v309:.6g}"
        f" Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u"
        f" Vk=74.1 Cgd={cgd:.6g} M=0.3622 Pb=0.5 Fc=0.5 Cgs={cgs:.6g} Kf=3.19e-18 Af=1)"
    ]
    need_jfe_mm = (jfe_dvto != 0.0 or jfe_dbeta_pct != 0.0)
    if need_jfe_mm:
        bj = BASE_JFE_BETA * (1.0 + jfe_dbeta_pct / 100.0)
        vj = BASE_JFE_VTO + jfe_dvto
        extra.extend([
            ".SUBCKT JFEx140_MM D G S VCH VCL",
            ".model DJFEx140_MM D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
            f".model NJFEx140_MM NJF (BETA={bj:.6g} BETATCE=-0.22 VTO={vj:.6g} VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
            "J_J1 D G S NJFEx140_MM",
            "D_D1 G D DJFEx140_MM",
            "X_U1 D VCH VCL ESD_OUT_JFEx140",
            "X_U2 G VCH VCL ESD_OUT_JFEx140",
            "X_U3 S VCH VCL ESD_OUT_JFEx140",
            ".ENDS JFEx140_MM",
        ])

    lines = []
    for line in base_lines:
        if line.startswith(".options solver=alt") and extra_opts:
            lines.append(f".options solver=alt {extra_opts}")
            continue
        if line.startswith(".ac "):
            if mode == "op":
                lines.append(".op")
            elif mode == "noise":
                lines.append(".noise V(OUT_10M) V2 dec 30 1 20Meg")
            else:
                lines.append(line)
            continue
        if line.startswith("V2 VIN 0 "):
            line = "V2 VIN 0 AC 1" if mode in ("vin", "noise") else "V2 VIN 0 DC 0"
        elif line.startswith("V3 7V 0 "):
            line = "V3 7V 0 DC 7 AC 1" if mode == "p7" else "V3 7V 0 7V"
        elif line.startswith("V4 -3V 0 "):
            line = "V4 -3V 0 DC -3 AC 1" if mode == "m3" else "V4 -3V 0 -3V"
        elif line.startswith(("JF1 ", "JF3 ")) and (dvto or dbeta_pct or dlam_pct or dcap_pct):
            line = line.replace(" MMBFJ309", " MMBFJ309_MM")
        elif need_jfe_mm and line.startswith(("X§U2 ", "X§U6 ")):
            line = line.replace(" JFEx140", " JFEx140_MM")
        elif line.startswith(".end"):
            lines.extend(extra)
            if mode == "op":
                for expr, lbl in [
                    ("V(N011)", "vn011"),
                    ("V(N012)", "vn012"),
                    ("V(N015)", "vn015"),
                    ("V(VO1+)", "vvo1p"),
                    ("V(VO1-)", "vvo1m"),
                    ("V(OUT1)", "vout1"),
                    ("V(N010)", "vn010"),
                    ("I(R6)", "ir6"),
                    ("I(R7)", "ir7"),
                ]:
                    lines.append(f".meas OP {lbl} PARAM {expr}")
            elif mode in ("vin", "p7", "m3"):
                for lbl, fv in zip(FLABELS, FREQS):
                    lines.append(f".meas AC m_{lbl} FIND mag(V(OUT_10M)) AT={fv}")
                if mode == "vin":
                    lines.append(".meas AC av_max MAX mag(V(OUT_10M)) FROM=100 TO=30Meg")
                    lines.append(".meas AC bw_3db WHEN mag(V(OUT_10M))=m_1k/sqrt(2) CROSS=LAST")
            elif mode == "noise":
                for lbl, fv in zip(FLABELS, FREQS):
                    lines.append(f".meas NOISE en_{lbl} FIND V(inoise) AT={fv}")
            lines.append(line)
            continue
        lines.append(line)
    return lines


def parse_meas(log_txt: str, keys):
    out = {}
    for k in keys:
        # Handle OP, AC (dB, deg), and NOISE scalar formats
        m = re.search(rf"^{k}\s*:\s*[^=]+=\s*\(([^,]+),", log_txt, re.IGNORECASE | re.MULTILINE)
        if not m:
            m = re.search(rf"^{k}\s*:\s*[^=]+=\s*([0-9eE+\-\.]+)", log_txt, re.IGNORECASE | re.MULTILINE)
        if not m:
            m = re.search(rf"^{k}\s*=\s*([0-9eE+\-\.]+)", log_txt, re.IGNORECASE | re.MULTILINE)
        if m:
            s = m.group(1).strip()
            out[k] = 10 ** (float(s[:-2]) / 20.0) if s.endswith("dB") else float(s)
        else:
            out[k] = float("nan")
    return out


def parse_op_raw_ascii(raw_path: Path):
    txt = raw_path.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines()
    names = []
    i = 0
    nvars = 0
    while i < len(lines):
        if lines[i].startswith("No. Variables:"):
            nvars = int(lines[i].split(":", 1)[1].strip())
        elif lines[i].startswith("Variables:"):
            i += 1
            for _ in range(nvars):
                names.append(lines[i].strip().split()[1].lower())
                i += 1
            continue
        elif lines[i].startswith("Values:"):
            i += 1
            break
        i += 1
    vals = {}
    for k, nm in enumerate(names):
        parts = lines[i + k].strip().split()
        vals[nm] = float(parts[1] if k == 0 else parts[0])
    return vals


def run_mode(tag, base_lines, kw, mode):
    cir = THIS_DIR / f"_tmp_{tag}_{mode}.cir"
    attempts = [None, "noopiter gmin=1e-11", "noopiter srcsteps=0 gmin=1e-10"]
    for opts in attempts:
        lines = make_netlist(base_lines, mode=mode, extra_opts=opts, **kw)
        cir.write_text("\n".join(lines) + "\n", encoding="utf-8")
        args = [LTSPICE, "-b"] + (["-ascii"] if mode == "op" else []) + [str(cir)]
        res = subprocess.run(args, cwd=str(THIS_DIR), capture_output=True, text=True)
        log_p = cir.with_suffix(".log")
        raw_p = cir.with_suffix(".raw")
        if res.returncode == 0 and log_p.exists():
            if mode == "op" and raw_p.exists():
                opv = parse_op_raw_ascii(raw_p)
                cleanup(cir)
                return {
                    "vn011": opv.get("v(n011)", float("nan")),
                    "vn012": opv.get("v(n012)", float("nan")),
                    "vn015": opv.get("v(n015)", float("nan")),
                    "vvo1p": opv.get("v(vo1+)", float("nan")),
                    "vvo1m": opv.get("v(vo1-)", float("nan")),
                    "vout1": opv.get("v(out1)", float("nan")),
                    "vn010": opv.get("v(n010)", float("nan")),
                    "ir6": opv.get("i(r6)", float("nan")),
                    "ir7": opv.get("i(r7)", float("nan")),
                }
            ltxt = log_p.read_text(encoding="utf-8", errors="replace")
            if mode in ("vin", "p7", "m3"):
                keys = [f"m_{l}" for l in FLABELS]
                if mode == "vin":
                    keys += ["av_max", "bw_3db"]
                out = parse_meas(ltxt, keys)
                cleanup(cir)
                return out
            elif mode == "noise":
                # Parse noise directly from .raw for exact precision
                keys = [f"en_{l}" for l in FLABELS]
                out = parse_meas(ltxt, keys)
                cleanup(cir)
                return out
    cleanup(cir)
    return None


def cleanup(cir: Path):
    for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):
        p = cir.with_suffix(ext)
        if p.exists():
            p.unlink()


def run_case(item):
    name, kw = item
    tag = re.sub(r"[^A-Za-z0-9_]", "_", name)
    base = load_base_lines()
    op = run_mode(tag, base, kw, "op")
    vin = run_mode(tag, base, kw, "vin")
    p7 = run_mode(tag, base, kw, "p7")
    m3 = run_mode(tag, base, kw, "m3")
    ns = run_mode(tag, base, kw, "noise")
    print(f"DONE {name}", flush=True)
    return (name, kw, op, vin, p7, m3, ns)


def main():
    base_cases = [
        ("00_Nominal", dict()),
        ("01_Vto_-1.0V", dict(dvto=-1.0)),
        ("02_Vto_-0.5V", dict(dvto=-0.5)),
        ("03_Vto_+0.2V", dict(dvto=+0.2)),
        ("04_Vto_+0.5V", dict(dvto=+0.5)),
        ("05_Vto_+1.0V", dict(dvto=+1.0)),
        ("06_Beta_-30pct", dict(dbeta_pct=-30.0)),
        ("07_Beta_+50pct", dict(dbeta_pct=+50.0)),
        ("08_Lambda_+100pct", dict(dlam_pct=+100.0)),
        ("09_Cap_+30pct", dict(dcap_pct=+30.0)),
        ("10_Realistic_unmatched", dict(dvto=+0.5, dbeta_pct=-30.0, dlam_pct=+50.0, dcap_pct=+30.0)),
        ("11_Extreme_unmatched_hiVto", dict(dvto=+1.0, dbeta_pct=-30.0, dlam_pct=+100.0, dcap_pct=+30.0)),
        ("12_Extreme_unmatched_loVto", dict(dvto=-1.0, dbeta_pct=+50.0, dlam_pct=+100.0, dcap_pct=+30.0)),
        ("13_J309_real_plus_JFE_2mV_2pct", dict(dvto=+0.5, dbeta_pct=-30.0, dlam_pct=+50.0, dcap_pct=+30.0, jfe_dvto=0.002, jfe_dbeta_pct=2.0)),
    ]

    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(run_case, base_cases))

    # Build Markdown report
    md = [
        "# 新方案 MMBFJ309（Cascode 管）失配全面评估报告",
        "",
        "测试基准：`New_3Branch_100k_1M_10M.cir`（输出节点 `OUT_10M`），直接通过相对路径引用 `..\\..\\..\\models\\` 与 `..\\..\\3V_VGND_JFET_FILTER_BJT.txt`。",
        "失配以**同向最坏情况**加在两路通道的 `JF1` / `JF3` 上（覆盖 `Vto`、`Beta`、`Lambda`、`Cgd/Cgs` 全参数，以及叠加 `JFE2140` 轻度失配）。",
        "",
        "## 1. 直流工作点与饱和裕量（通道 1）",
        "",
        "| 工况 | Vds(U2) [V] | Vds(U3) [V] | ΔVds [V] | V(OUT1) [mV] | V(VO1-) [V] | I(R6) [mA] | I(R7) [mA] |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, kw, op, vin, p7, m3, ns in results:
        if not op:
            md.append(f"| {name} | FAIL | - | - | - | - | - | - |")
            continue
        vds1 = op["vn011"] - op["vn015"]
        vds2 = op["vn012"] - op["vn015"]
        md.append(
            f"| {name} | {vds1:.3f} | {vds2:.3f} | {vds1 - vds2:+.3f} | {op['vout1']*1e3:+.2f} | {op['vvo1m']:.3f} | {op['ir6']*1e3:.3f} | {op['ir7']*1e3:.3f} |"
        )

    md.extend([
        "",
        "## 2. 交流增益、带宽与峰化（`OUT_10M`）",
        "",
        "| 工况 | Av@1k [dB] | Av@1M [dB] | Av@10M [dB] | 最大增益 [dB] | 峰化 [dB] | -3dB 上限 [MHz] |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for name, kw, op, vin, p7, m3, ns in results:
        if not vin:
            md.append(f"| {name} | FAIL | - | - | - | - | - |")
            continue
        a1k = db20(vin["m_1k"])
        amax = db20(vin["av_max"])
        md.append(
            f"| {name} | {a1k:.2f} | {db20(vin['m_1M']):.2f} | {db20(vin['m_10M']):.2f} | {amax:.2f} | {amax - a1k:+.2f} | {vin['bw_3db']/1e6:.2f} |"
        )

    md.extend([
        "",
        "## 3. 输入等效噪声 `e_n,in` [nV/√Hz]（`OUT_10M`）",
        "",
        "| 工况 | 10 Hz | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 3 MHz | 10 MHz |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for name, kw, op, vin, p7, m3, ns in results:
        if not ns:
            md.append(f"| {name} | FAIL | - | - | - | - | - | - | - |")
            continue
        row = [name] + [f"{ns[f'en_{l}']*1e9:.4f}" for l in FLABELS]
        md.append("| " + " | ".join(row) + " |")

    md.extend([
        "",
        "## 4. +7V PSRR+ [dB]（`OUT_10M`）",
        "",
        "| 工况 | 10 Hz | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 3 MHz | 10 MHz |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for name, kw, op, vin, p7, m3, ns in results:
        if not (vin and p7):
            md.append(f"| {name} | FAIL | - | - | - | - | - | - | - |")
            continue
        row = [name] + [f"{db20(vin[f'm_{l}']) - db20(p7[f'm_{l}']):.2f}" for l in FLABELS]
        md.append("| " + " | ".join(row) + " |")

    md.extend([
        "",
        "## 5. -3V PSRR- [dB]（`OUT_10M`）",
        "",
        "| 工况 | 10 Hz | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 3 MHz | 10 MHz |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for name, kw, op, vin, p7, m3, ns in results:
        if not (vin and m3):
            md.append(f"| {name} | FAIL | - | - | - | - | - | - | - |")
            continue
        row = [name] + [f"{db20(vin[f'm_{l}']) - db20(m3[f'm_{l}']):.2f}" for l in FLABELS]
        md.append("| " + " | ".join(row) + " |")

    (THIS_DIR / "MMBFJ309_MISMATCH_RESULTS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("Saved MMBFJ309_MISMATCH_RESULTS.md", flush=True)


if __name__ == "__main__":
    main()
