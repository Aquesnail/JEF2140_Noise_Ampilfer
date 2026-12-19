import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
THIS_DIR = Path(__file__).resolve().parent
SHARED_DIR = THIS_DIR.parent.parent
MODELS_DIR = SHARED_DIR.parent / "models"
REL_MODELS = r"..\..\..\models"
REL_BIAS = r"..\.."

SRC_CIR = SHARED_DIR / "New_3Branch_100k_1M_10M.cir"

FREQS = [1, 10, 100, 1e3, 1e4, 1e5, 1e6, 3e6, 1e7]
FREQ_LABELS = ["1", "10", "100", "1k", "10k", "100k", "1M", "3M", "10M"]

BASE_BETA = 14.24e-3
BASE_VTO = -0.975
BASE_J309_BETA = 4.682e-3
BASE_J309_VTO = -2.075


def build_base_lines(use_rc_7v: bool = False):
    text = SRC_CIR.read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        if line.startswith(".lib C:\\Users\\16879\\"):
            out.append("* removed hardcoded user-specific standard.jft path")
        elif line.startswith(".lib "):
            libname = line.split(None, 1)[1].strip()
            out.append(f".lib {REL_MODELS}\\{Path(libname.replace('\\', '/')).name}")
        elif line.startswith(".loadbias "):
            biasname = line.split(None, 1)[1].strip()
            out.append(f".loadbias {REL_BIAS}\\{Path(biasname.replace('\\', '/')).name}")
        elif line.startswith(".meas AC "):
            continue
        elif line.startswith(".ac "):
            out.append(".ac dec 40 1 20Meg")
        elif use_rc_7v and line.startswith("R6 7V VO1-"):
            out.append("Rfilt7 7V 7V_JFET 22R")
            out.append("Cfilt7a 7V_JFET 0 10uF Rser=0.01 Lser=2nH")
            out.append("Cfilt7b 7V_JFET 0 100nF Lser=1nH")
            out.append("Cfilt7c 7V_JFET 0 10nF Lser=0.8nH")
            out.append("R6 7V_JFET VO1- 1.8K")
        elif use_rc_7v and line.startswith(("R7 7V VO1+", "R14 7V VO2-", "R17 7V VO2+")):
            out.append(line.replace(" 7V ", " 7V_JFET ", 1))
        else:
            out.append(line)
    return out


def apply_case(
    lines,
    *,
    dvto_jfe=0.0,
    dbeta_jfe_pct=0.0,
    dvto_j309=0.0,
    dbeta_j309_pct=0.0,
    drd_pct=0.0,
    dlambda_jfe_pct=0.0,
    source="VIN",
    out_node="OUT_10M",
    extra_opts=None,
):
    new_lines = []
    extra = []
    need_jfe_mm = (dvto_jfe != 0.0 or dbeta_jfe_pct != 0.0 or dlambda_jfe_pct != 0.0)
    if need_jfe_mm:
        beta_mm = BASE_BETA * (1.0 + dbeta_jfe_pct / 100.0)
        vto_mm = BASE_VTO + dvto_jfe
        lam_mm = 11.9e-3 * (1.0 + dlambda_jfe_pct / 100.0)
        extra.extend([
            ".SUBCKT JFEx140_MM D G S VCH VCL",
            ".model DJFEx140_MM D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
            f".model NJFEx140_MM NJF (BETA={beta_mm:.6g} BETATCE=-0.22 VTO={vto_mm:.6g} VTOTC=0.45m LAMBDA={lam_mm:.6g} RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
            "J_J1 D G S NJFEx140_MM",
            "D_D1 G D DJFEx140_MM",
            "X_U1 D VCH VCL ESD_OUT_JFEx140",
            "X_U2 G VCH VCL ESD_OUT_JFEx140",
            "X_U3 S VCH VCL ESD_OUT_JFEx140",
            ".ENDS JFEx140_MM",
        ])

    need_j309_mm = (dvto_j309 != 0.0 or dbeta_j309_pct != 0.0)
    if need_j309_mm:
        b309 = BASE_J309_BETA * (1.0 + dbeta_j309_pct / 100.0)
        v309 = BASE_J309_VTO + dvto_j309
        extra.append(
            f".model MMBFJ309_MM NJF(Beta={b309:.6g} Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto={v309:.6g}"
            " Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u"
            " Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)"
        )

    for line in lines:
        if line.startswith(".options solver=alt") and extra_opts:
            new_lines.append(f".options solver=alt {extra_opts}")
            continue
        if line.startswith(".end"):
            new_lines.extend(extra)
            for lbl, fval in zip(FREQ_LABELS, FREQS):
                new_lines.append(f".meas AC m_{lbl} FIND mag(V({out_node})) AT={fval}")
            new_lines.append(line)
            continue

        if line.startswith("V2 VIN 0 "):
            line = "V2 VIN 0 AC 1" if source == "VIN" else "V2 VIN 0 DC 0"
        elif line.startswith("V3 7V 0 "):
            line = "V3 7V 0 DC 7 AC 1" if source == "+7V" else "V3 7V 0 7V"
        elif line.startswith("V4 -3V 0 "):
            line = "V4 -3V 0 DC -3 AC 1" if source == "-3V" else "V4 -3V 0 -3V"

        if need_jfe_mm and (line.startswith("X§U2 ") or line.startswith("X§U6 ")):
            line = line.replace(" JFEx140", " JFEx140_MM")
        if need_j309_mm and (line.startswith("JF1 ") or line.startswith("JF3 ")):
            line = line.replace(" MMBFJ309", " MMBFJ309_MM")
        if drd_pct != 0.0 and (line.startswith("R6 ") or line.startswith("R14 ")):
            rval = 1800.0 * (1.0 + drd_pct / 100.0)
            parts = line.split()
            parts[3] = f"{rval:.4f}"
            line = " ".join(parts)

        new_lines.append(line)
    return new_lines


def run_one_cir(cir_path: Path, base_lines, kw, source):
    attempts = [None, "noopiter gmin=1e-11", "noopiter srcsteps=0 gmin=1e-10"]
    for opts in attempts:
        content = apply_case(base_lines, source=source, extra_opts=opts, **kw)
        cir_path.write_text("\n".join(content) + "\n", encoding="utf-8")
        res = subprocess.run([LTSPICE, "-b", str(cir_path)], cwd=str(THIS_DIR), capture_output=True, text=True)
        log_path = cir_path.with_suffix(".log")
        if res.returncode == 0 and log_path.exists():
            txt = log_path.read_text(encoding="utf-8", errors="replace")
            vals = {}
            for lbl in FREQ_LABELS:
                m = re.search(rf"m_{lbl}\s*:\s*mag\(v\([^)]+\)\)\s*=\s*\(([^,]+),", txt, re.IGNORECASE)
                if not m:
                    m = re.search(rf"m_{lbl}\s*:\s*mag\(v\([^)]+\)\)\s*=\s*([0-9eE+\-\.]+)", txt, re.IGNORECASE)
                if m:
                    vstr = m.group(1).strip()
                    vals[lbl] = 10 ** (float(vstr[:-2]) / 20.0) if vstr.endswith("dB") else float(vstr)
                else:
                    vals[lbl] = float("nan")
            return vals
    return None


def db20(x):
    if x is None or x <= 0 or math.isnan(x):
        return float("nan")
    return 20.0 * math.log10(x)


def run_case(args):
    name, kw, use_rc = args
    base = build_base_lines(use_rc_7v=use_rc)
    tag = re.sub(r"[^A-Za-z0-9_]", "_", name)
    res_map = {}
    for src, stag in (("VIN", "vin"), ("+7V", "p7"), ("-3V", "m3")):
        cir = THIS_DIR / f"_tmp_{tag}_{stag}.cir"
        res_map[src] = run_one_cir(cir, base, kw, src)
        for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):
            p = cir.with_suffix(ext)
            if p.exists():
                p.unlink()
    av, ap, an = res_map["VIN"], res_map["+7V"], res_map["-3V"]
    if av is None or ap is None or an is None:
        print(f"  FAILED: {name}")
        return (name, None, None, None)
    pp = {lbl: db20(av[lbl]) - db20(ap[lbl]) for lbl in FREQ_LABELS}
    pn = {lbl: db20(av[lbl]) - db20(an[lbl]) for lbl in FREQ_LABELS}
    print(
        f"  DONE {name:<26} | Av@1k={db20(av['1k']):.2f}dB | "
        f"PSRR+[10/1k/100k/1M/10M]={pp['10']:.1f}/{pp['1k']:.1f}/{pp['100k']:.1f}/{pp['1M']:.1f}/{pp['10M']:.1f} | "
        f"PSRR-={pn['10']:.1f}/{pn['1k']:.1f}/{pn['100k']:.1f}/{pn['1M']:.1f}/{pn['10M']:.1f}"
    )
    return (name, av, pp, pn)


def main():
    THIS_DIR.mkdir(parents=True, exist_ok=True)
    # Clean any stale temp files
    for p in THIS_DIR.glob("_sweep_runner.*"):
        p.unlink()
    for p in THIS_DIR.glob("_tmp_*"):
        p.unlink()

    cases = [
        ("00_Nominal", dict(), False),
        ("01_JFE_2mV_2pct", dict(dvto_jfe=0.002, dbeta_jfe_pct=2.0), False),
        ("02_JFE_5mV_5pct", dict(dvto_jfe=0.005, dbeta_jfe_pct=5.0), False),
        ("03_JFE_10mV_10pct", dict(dvto_jfe=0.010, dbeta_jfe_pct=10.0), False),
        ("04_JFE_20mV_20pct", dict(dvto_jfe=0.020, dbeta_jfe_pct=20.0), False),
        ("05_JFE_VTO_10mV_only", dict(dvto_jfe=0.010), False),
        ("06_JFE_BETA_10pct_only", dict(dbeta_jfe_pct=10.0), False),
        ("07_JFE_LAMBDA_30pct_only", dict(dlambda_jfe_pct=30.0), False),
        ("08_J309_Vto_0.2V", dict(dvto_j309=0.2), False),
        ("09_J309_Vto_0.5V", dict(dvto_j309=0.5), False),
        ("10_J309_Beta_20pct", dict(dbeta_j309_pct=20.0), False),
        ("11_Rd_0.1pct", dict(drd_pct=0.1), False),
        ("12_Rd_1pct", dict(drd_pct=1.0), False),
        ("13_C2_doc_baseline", dict(dvto_jfe=0.002, dbeta_jfe_pct=2.0, dvto_j309=0.2, drd_pct=0.1), False),
        ("14_Worst_realistic", dict(dvto_jfe=0.005, dbeta_jfe_pct=5.0, dvto_j309=0.5, dbeta_j309_pct=20.0, drd_pct=0.1), False),
        ("15_Worst_extreme", dict(dvto_jfe=0.010, dbeta_jfe_pct=10.0, dvto_j309=0.5, dbeta_j309_pct=20.0, drd_pct=1.0), False),
        ("16_Worst_extreme_7V_RC", dict(dvto_jfe=0.010, dbeta_jfe_pct=10.0, dvto_j309=0.5, dbeta_j309_pct=20.0, drd_pct=1.0), True),
    ]

    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(run_case, cases))

    # Save a clean reusable worst-case netlist (no hardcoded absolute paths)
    base_wc = build_base_lines(use_rc_7v=False)
    (THIS_DIR / "PSRR_JFET_Mismatch_WorstCase.cir").write_text(
        "\n".join(apply_case(base_wc, source="+7V", dvto_jfe=0.010, dbeta_jfe_pct=10.0, dvto_j309=0.5, dbeta_j309_pct=20.0, drd_pct=1.0)) + "\n",
        encoding="utf-8",
    )

    md = [
        "# 新方案 PSRR — JFET 失配敏感度扫描结果",
        "",
        "本目录**不复制** `.lib`/`.asy`/`.txt` 模型库，直接通过相对路径引用 `..\\新方案_三路分级后级_100k_1M_10M\\`。",
        "测量节点：`OUT_10M`（`OUT_1M` 在 `1 MHz` 以下基本一致），失配以**同向最坏情况**加在两路通道的 `U2/U6` (`JFE2140`)、`JF1/JF3` (`MMBFJ309`)、`R6/R14` (`1.8 kΩ`) 上。",
        "",
        "## +7V PSRR+ (dB)",
        "",
        "| 工况 | Av@1k | 1 Hz | 10 Hz | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 3 MHz | 10 MHz |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, av, pp, pn in results:
        if av is None:
            md.append(f"| {name} | FAILED | - | - | - | - | - | - | - | - | - |")
            continue
        row = [name, f"{db20(av['1k']):.2f}"] + [f"{pp[l]:.2f}" for l in FREQ_LABELS]
        md.append("| " + " | ".join(row) + " |")
    md.extend([
        "",
        "## -3V PSRR- (dB)",
        "",
        "| 工况 | Av@1k | 1 Hz | 10 Hz | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 3 MHz | 10 MHz |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for name, av, pp, pn in results:
        if av is None:
            md.append(f"| {name} | FAILED | - | - | - | - | - | - | - | - | - |")
            continue
        row = [name, f"{db20(av['1k']):.2f}"] + [f"{pn[l]:.2f}" for l in FREQ_LABELS]
        md.append("| " + " | ".join(row) + " |")

    (THIS_DIR / "PSRR_MISMATCH_RESULTS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\nSaved results to PSRR_MISMATCH_RESULTS.md")


if __name__ == "__main__":
    main()
