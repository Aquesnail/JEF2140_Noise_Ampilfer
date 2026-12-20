import json
import math
import os
import re
import subprocess
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
NVG = THIS_DIR.parent.parent
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
BIAS_FILE = NVG / "pm6_pm5_bias_named.txt"
SUMMARY_JSON = Path(
    r"C:\Users\16879\.gemini\antigravity\brain\bd26bcb7-bc3e-480f-a815-dad06c8c8bd6\scratch\input_clamp_v11_summary.json"
)

LTSPICE = str(
    next(
        p
        for p in (
            Path(r"C:\Users\16879\AppData\Local\Programs\ADI\LTspice\LTspice.exe"),
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
            Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
        )
        if p.exists()
    )
)

NFREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]
NFLBL = ["1Hz", "10Hz", "100Hz", "1kHz", "100kHz", "1MHz", "10MHz"]

CANDIDATES = [
    ("C0_v10_Baseline", None, False),
    (
        "C1_2R2_ES1D_BAV199",
        ".model CLAMP_D D(Is=0.5u Rs=25m N=2 Cjo=10.5p M=0.4 tt=15n)",
        True,
    ),
    (
        "C2_2R2_S1M_BAV199",
        ".model CLAMP_D D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)",
        True,
    ),
    (
        "C3_2R2_MURS120_BAV199",
        ".model CLAMP_D D(Is=33.8n Rs=23.6m N=1.718 Cjo=45p M=0.6 tt=45n)",
        True,
    ),
    (
        "C4_2R2_MURS320_BAV199",
        ".model CLAMP_D D(Is=1.06n Rs=11.1m N=1.367 Cjo=135p M=0.45 tt=45n)",
        True,
    ),
]


def load_v10_lines():
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(rf".lib ..\..\..\models\{nm}")
        elif l.startswith(".loadbias "):
            out.append(rf".loadbias ..\..\{BIAS_FILE.name}")
        elif l.startswith(".meas AC "):
            continue
        else:
            out.append(l)
    return out


def build_full_cir(model_line, has_2r2, *, rs=0.0, analysis_lines, v2_line, save_nodes):
    lines = load_v10_lines()
    out = []
    for l in lines:
        s = l.strip()
        if s == ".end" or l.startswith(".ac "):
            continue
        if l.startswith("V2 VIN 0 "):
            out.append(v2_line)
            continue
        if (rs > 0.0 or has_2r2) and re.match(r"^(R_pre|R_run_sw)\s+VIN\s+", l):
            if has_2r2:
                out.append(re.sub(r"\bVIN\b", "VIN_LIM", l, count=1))
            else:
                out.append(re.sub(r"\bVIN\b", "VIN_SRC", l, count=1))
            continue
        out.append(l)

    if rs > 0.0:
        if has_2r2:
            out.append(f"Rs_ext VIN VIN_SRC {rs}")
            out.append("R_lim_in VIN_SRC VIN_LIM 2.2R")
        else:
            out.append(f"Rs_ext VIN VIN_SRC {rs}")
    else:
        if has_2r2:
            out.append("R_lim_in VIN VIN_LIM 2.2R")

    if model_line:
        out.append(model_line)
        out.append("D_s1p VIN_AC 0 CLAMP_D")
        out.append("D_s1n 0 VIN_AC CLAMP_D")

    # Real loads for OUT_100K and OUT_1M (Rload_10M 50R is already in v10 deck)
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
    ])
    if save_nodes:
        out.append(".save " + " ".join(save_nodes))
    if isinstance(analysis_lines, str):
        out.append(analysis_lines)
    else:
        out.extend(analysis_lines)
    out.append(".end")
    return "\n".join(out) + "\n"


def parse_raw_ascii(raw_p: Path, is_complex: bool):
    lines = raw_p.read_text(encoding="utf-8", errors="replace").splitlines()
    nvars = npts = 0
    names = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("No. Variables:"):
            nvars = int(lines[i].split(":", 1)[1].strip())
        elif lines[i].startswith("No. Points:"):
            npts = int(lines[i].split(":", 1)[1].strip())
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
    data = {n: [] for n in names}
    for _ in range(npts):
        if i >= len(lines):
            break
        tok0 = lines[i].strip().split()[1]
        data[names[0]].append(float(tok0.split(",")[0] if is_complex else tok0))
        i += 1
        for v in range(1, nvars):
            tok = lines[i].strip().split()[0]
            if is_complex:
                rv, iv = tok.split(",")
                data[names[v]].append(math.hypot(float(rv), float(iv)))
            else:
                data[names[v]].append(float(tok))
            i += 1
    return data


def run_ltspice(tag: str, netlist: str, is_complex: bool, timeout_s: int = 90):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True, timeout=timeout_s)
    dt = time.monotonic() - t0
    raw_p = cir.with_suffix(".raw")
    log_p = cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
        return None, f"rc={r.returncode} dt={dt:.2f}s err={log_txt[-300:]}", dt
    return parse_raw_ascii(raw_p, is_complex=is_complex), log_txt, dt


def interp_xy(xs, ys, xt, log_x=True):
    if xt <= xs[0]:
        return ys[0]
    if xt >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0)) if (log_x and x0 > 0 and x1 > 0) else (xt - x0) / (x1 - x0)
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(freqs, mags):
    m1k = interp_xy(freqs, mags, 1e3, log_x=True)
    av1k = 20.0 * math.log10(max(m1k, 1e-30))
    m10m = interp_xy(freqs, mags, 10e6, log_x=True)
    err10m = 20.0 * math.log10(max(m10m, 1e-30)) - av1k
    hi = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 30e6]
    pk = (20.0 * math.log10(max(max(hi), 1e-30)) - av1k) if hi else float("nan")
    thr = m1k / math.sqrt(2.0)
    f_hi = freqs[-1]
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            break
    f_lo = freqs[0]
    for j in range(len(freqs) - 1, 0, -1):
        if freqs[j] <= 1e3 and mags[j] >= thr and mags[j - 1] < thr:
            t = (thr - mags[j]) / (mags[j - 1] - mags[j])
            f_lo = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j - 1]) - math.log(freqs[j])))
            break
    return {
        "av_1k_db": round(av1k, 3),
        "f_lo_hz": round(f_lo, 3),
        "f_hi_mhz": round(f_hi / 1e6, 4),
        "err_10m_db": round(err10m, 3),
        "pk_100k_30m_db": round(pk, 3),
    }


def run_surge(cname, model_line, has_2r2, sname, vsrc_line, run_sw_closed, ic_lines=None):
    lines = [
        f"* Standalone surge test: {cname} / {sname}",
        r".lib ..\..\..\models\BAV199.lib",
        vsrc_line,
        "Rsrc IN_SRC IN_PORT 0.5",
    ]
    if has_2r2:
        lines.append("R_lim_in IN_PORT IN_LIM 2.2R")
        pre_l = "IN_LIM"
    else:
        pre_l = "IN_PORT"
    lines.append(f"R_pre {pre_l} VIN_PRE 100R")
    if run_sw_closed:
        lines.append(f"R_run_sw {pre_l} VIN_PRE 0.05")
    lines.extend([
        "Cin1a VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin1b VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin1c VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin1d VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin_hf1 VIN_PRE VIN_AC 100nF Rser=10m Lser=1nH",
        "Cin_hf2 VIN_PRE VIN_AC 10nF Rser=10m Lser=0.8nH",
        "Rbias_ac VIN_AC 0 1Meg",
    ])
    if model_line:
        lines.extend([
            model_line,
            "V_s1_sens VIN_AC S1_N 0",
            "D_s1p S1_N 0 CLAMP_D",
            "D_s1n 0 S1_N CLAMP_D",
        ])
    else:
        lines.append("V_s1_sens VIN_AC S1_DUMMY 0")
        lines.append("R_s1_dum S1_DUMMY 0 1G")

    lines.extend([
        "R_relay VIN_AC VIN_INT 0.1",
        "C_relay VIN_INT 0 2pF",
        "R_bleed VIN_INT 0 10Meg",
        "V_bav_sens VIN_INT BAV_N 0",
        "X§D_prot 0 0 BAV_N BAV199",
        "* Equivalent dual JFE2140 gate load (2x 10R + Ciss + forward G-S diode to +0.59V source + -6V ESD clamp)",
        "V_jfe_sens VIN_INT JFE_IN 0",
        "R_g1 JFE_IN G1 10R",
        "R_g2 JFE_IN G2 10R",
        "C_g1 G1 0 13pF",
        "C_g2 G2 0 13pF",
        "V_src_eq N_SRC_EQ 0 0.59",
        "V_vcl_eq N_VCL_EQ 0 -6.0",
        ".model DJFE_EQ D(Is=5.34f N=1 Rs=8 Cjo=0.1p)",
        ".model DESD_EQ D(Is=1e-12 N=1 Rs=50 Cjo=0.1p)",
        "D_jfe_gs1 G1 N_SRC_EQ DJFE_EQ",
        "D_jfe_gs2 G2 N_SRC_EQ DJFE_EQ",
        "D_jfe_esd1 N_VCL_EQ G1 DESD_EQ",
        "D_jfe_esd2 N_VCL_EQ G2 DESD_EQ",
    ])
    if ic_lines:
        lines.extend(ic_lines)
    lines.extend([
        ".tran 0 10m 0 0.2u" + (" uic" if ic_lines else ""),
        ".save V(VIN_AC) V(VIN_INT) I(V_s1_sens) I(V_bav_sens) I(V_jfe_sens)",
        ".end",
    ])
    d, err, dt = run_ltspice(f"sg_{cname}_{sname}", "\n".join(lines) + "\n", is_complex=False, timeout_s=90)
    if d is None:
        return {"error": err}
    vac = d["v(vin_ac)"]
    vint = d["v(vin_int)"]
    is1 = [abs(x) for x in d["i(v_s1_sens)"]]
    ibav = [abs(x) for x in d["i(v_bav_sens)"]]
    ijfe = [abs(x) for x in d["i(v_jfe_sens)"]]
    return {
        "v_ac_pk": round(max(abs(x) for x in vac), 3),
        "v_int_pk": round(max(abs(x) for x in vint), 3),
        "i_s1_pk_a": round(max(is1), 4),
        "i_bav_pk_a": round(max(ibav), 4),
        "i_jfe_pk_a": round(max(ijfe), 4),
        "v_int_10m": round(vint[-1], 3),
    }


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try:
            p.unlink()
        except OSError:
            pass


def main():
    t0 = time.monotonic()
    summary = {"candidates": {}}
    try:
        for cname, mline, has_2r2 in CANDIDATES:
            print(f"\n================ {cname} ================", flush=True)
            crow = {"ac": {}, "zin": {}, "noise": {}, "surge": {}}

            # AC & |Zin| at Rs=0, 50, 1k
            for rs in (0.0, 50.0, 1000.0):
                ac_net = build_full_cir(
                    mline, has_2r2, rs=rs,
                    analysis_lines=".ac dec 80 1 100Meg",
                    v2_line="V2 VIN 0 AC 1",
                    save_nodes=["V(VIN)", "I(V2)", "V(OUT_10M)"],
                )
                d, err, dt = run_ltspice(f"ac_{cname}_{int(rs)}", ac_net, is_complex=True)
                if d is None:
                    crow["ac"][f"Rs_{int(rs)}"] = {"error": err}
                    print(f"  [FAIL] AC Rs={int(rs)}: {err[:160]}")
                    continue
                f = d["frequency"]
                m = ac_metrics(f, d["v(out_10m)"])
                crow["ac"][f"Rs_{int(rs)}"] = m
                print(f"  AC Rs={int(rs):4d}R: f_lo={m['f_lo_hz']}Hz  f_hi={m['f_hi_mhz']}MHz  10M={m['err_10m_db']:+.2f}dB  pk={m['pk_100k_30m_db']:+.2f}dB")
                if rs == 0.0:
                    # |Zin| = |V(VIN) / I(V2)|
                    for fv, lbl in ((10.0, "10Hz"), (1e3, "1kHz")):
                        v_val = interp_xy(f, d["v(vin)"], fv, log_x=True)
                        i_val = interp_xy(f, d["i(v2)"], fv, log_x=True)
                        crow["zin"][lbl] = round(v_val / max(i_val, 1e-30), 1)
                    print(f"  |Zin|: 10Hz={crow['zin']['10Hz']/1e3:.1f}kR  1kHz={crow['zin']['1kHz']/1e3:.1f}kR")

            # Noise at Rs=0 and Rs=50 on OUT_100K and OUT_10M
            for nd in ("OUT_100K", "OUT_10M"):
                for rs in (0.0, 50.0):
                    key = f"{nd}_Rs{int(rs)}"
                    n_net = build_full_cir(
                        mline, has_2r2, rs=rs,
                        analysis_lines=f".noise V({nd}) V2 dec 40 1 20Meg",
                        v2_line="V2 VIN 0 0",
                        save_nodes=["V(inoise)"],
                    )
                    d, err, dt = run_ltspice(f"n_{cname}_{key}", n_net, is_complex=False)
                    if d is None:
                        crow["noise"][key] = {"error": err}
                        continue
                    f = d["frequency"]
                    inv = d["v(inoise)"]
                    vals = {lbl: round(interp_xy(f, inv, fv, log_x=True) * 1e9, 3) for fv, lbl in zip(NFREQS, NFLBL)}
                    crow["noise"][key] = vals
                    print(f"  Noise {key:14s}: 1Hz={vals['1Hz']:.3f}  10Hz={vals['10Hz']:.3f}  100kHz={vals['100kHz']:.3f}  10MHz={vals['10MHz']:.3f} nV/rtHz")

            # Surge suite
            surges = [
                ("S1_Precharge_12V", "Vsrc IN_SRC 0 PULSE(0 12 1u 1u 1u 50m 100m)", False, None),
                ("S2_Run_PowerOff_12V", "Vsrc IN_SRC 0 PULSE(12 0 10u 1u 1u 50m 100m)", True, [".ic V(VIN_PRE)=12 V(VIN_AC)=0 V(VIN_INT)=0"]),
                ("S3_Run_HotPlug_24V", "Vsrc IN_SRC 0 PULSE(0 24 1u 1u 1u 50m 100m)", True, None),
                ("S4_Run_HotPlug_48V", "Vsrc IN_SRC 0 PULSE(0 48 1u 1u 1u 50m 100m)", True, None),
            ]
            for sname, vsrc, closed, ic in surges:
                sr = run_surge(cname, mline, has_2r2, sname, vsrc, closed, ic)
                crow["surge"][sname] = sr
                if "error" in sr:
                    print(f"  [FAIL] {sname}: {sr['error'][:120]}")
                else:
                    print(
                        f"  Surge {sname:20s}: V_ac={sr['v_ac_pk']:.2f}V  V_int={sr['v_int_pk']:.2f}V  "
                        f"I_S1={sr['i_s1_pk_a']:.3f}A  I_BAV={sr['i_bav_pk_a']:.3f}A  I_JFE={sr['i_jfe_pk_a']:.3f}A  V10m={sr['v_int_10m']:.3f}V"
                    )

            summary["candidates"][cname] = crow
    finally:
        SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
        SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        cleanup_tmp()
    print(f"\nALL DONE in {time.monotonic() - t0:.1f}s. Saved JSON to {SUMMARY_JSON}")


if __name__ == "__main__":
    main()
