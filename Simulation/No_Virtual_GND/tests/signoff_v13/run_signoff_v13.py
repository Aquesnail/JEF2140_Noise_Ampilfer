"""Self-contained v13 full signoff regression directly consuming New_3Branch_100k_1M_10M.cir (v13).

Verifies all 5 P0 upgrades + 2 P1 polish upgrades (R_in_u1/u15=1K+10nF,
R_in_b1/b2/b2b=680R, R_in_b3=220R+BAV99, active in-loop Cf_B1/B2a/B2b,
symmetric 4-rail ±6V_FE & ±5V_POST damped ferrite-bead decoupling)
plus full v12 baseline regression, 7-loop Tian stability, M1 mismatch PSRR,
OOB switching ripple rejection, THD, overload protection, and unseeded startup/power-off.
"""
import cmath
import math
import os
import re
import subprocess
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
NVG = THIS_DIR.parent.parent
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
SRC_ASC = NVG / "New_3Branch_100k_1M_10M.asc"
BIAS_FILE = NVG / "pm6_pm5_bias_named.txt"
REPORT_MD = THIS_DIR / "SIGNOFF_V13_RESULTS.md"

TIMEOUT_S = 150
PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
NOISE_FREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]


def find_ltspice() -> str:
    candidates = [
        Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    raise FileNotFoundError("LTspice.exe not found in standard install paths")


LTSPICE = find_ltspice()

JFEX140_DS_SUBCKT = [
    ".SUBCKT JFEx140_DS D G S VCH VCL",
    ".model DJFEx140_DS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_DS NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_DS",
    "D_D1         G D   DJFEx140_DS",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_DS",
]

JFEX140_MIS_SUBCKT = [
    ".SUBCKT JFEx140_MIS D G S VCH VCL",
    ".model DJFEx140_MIS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_MIS NJF (BETA=14.525m BETATCE=-0.22 VTO=-973m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_MIS",
    "D_D1         G D   DJFEx140_MIS",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_MIS",
]

JFEX140_HIPINCH_SUBCKT = [
    ".SUBCKT JFEx140_HIP D G S VCH VCL",
    ".model DJFEx140_HIP D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_HIP NJF (BETA=8.0m BETATCE=-0.22 VTO=-1.5 VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_HIP",
    "D_D1         G D   DJFEx140_HIP",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_HIP",
]

JFEX140_SHG_SUBCKT = [
    ".SUBCKT JFEx140_SHG D G S VCH VCL",
    ".model DJFEx140_SHG D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_SHG NJF (BETA=55.6m BETATCE=-0.22 VTO=-600m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_SHG",
    "D_D1         G D   DJFEx140_SHG",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_SHG",
]

MMBFJ309_MIS_MODEL = [
    ".model MMBFJ309_MIS NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-1.875",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
]

MMBFJ309_HI_BATCH_MODELS = [
    ".model MMBFJ309_HI NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.5",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
    ".model MMBFJ309_HIMIS NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.3",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
]

TIAN_LOOPS = {
    "U5":    ("X§U5 ",    "OUT1",        "U5_DRV"),
    "U1":    ("X§U1 ",    "N018",        "U1_DRV"),
    "U_BUF": ("X§U_BUF ", "BUF_OUT",     "UBUF_DRV"),
    "U_B1":  ("X§U_B1 ",  "B1_AMP",      "B1_DRV"),
    "U_B2a": ("X§U_B2a ", "B2a_OUT",     "B2a_DRV"),
    "U_B2b": ("X§U_B2b ", "B2b_OUT",     "B2b_DRV"),
    "U_B3":  ("X§U_B3 ",  "OUT_10M_AMP", "B3_DRV"),
}


def load_v13_base():
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(rf".lib ..\..\..\models\{nm}")
        elif l.startswith(".loadbias "):
            out.append(rf".loadbias ..\..\{BIAS_FILE.name}")
        elif l.startswith((".meas ", ".ac ")) or l.strip() == ".end":
            continue
        else:
            out.append(l)
    # Real scope loads for OUT_100K & OUT_1M (Rload_10M 50R already in main deck)
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
    ])
    return out


def build_netlist(
    *,
    use_bias=True,
    rs=0.0,
    v2_line="V2 VIN 0 AC 1",
    v3_line=None,
    v4_line=None,
    v5_line=None,
    v6_line=None,
    jfe_ds_kf=False,
    corner=None,
    temp_c=27.0,
    tian_loop=None,  # (loop_name, "V"|"I")
    options_line=None,
    extra_lines=None,
    save_nodes=None,
    analysis_lines,
):
    out = []
    for l in load_v13_base():
        if l.startswith(".loadbias ") and not use_bias:
            continue
        nl = l
        if options_line is not None and nl.lower().startswith(".options "):
            nl = options_line
        elif nl.startswith("V2 VIN 0 "):
            nl = v2_line
        elif nl.startswith("V3 6V_FE 0 ") and v3_line is not None:
            nl = v3_line
        elif nl.startswith("V4 -6V_FE 0 ") and v4_line is not None:
            nl = v4_line
        elif nl.startswith("V5 5V_POST 0 ") and v5_line is not None:
            nl = v5_line
        elif nl.startswith("V6 -5V_POST 0 ") and v6_line is not None:
            nl = v6_line
        elif rs > 0.0 and nl.startswith("R_lim_in VIN VIN_LIM "):
            nl = "R_lim_in VIN_SRC VIN_LIM 2.2R"

        if tian_loop:
            lname, _ = tian_loop
            prefix, rcv, drv = TIAN_LOOPS[lname]
            if nl.startswith(prefix):
                toks = nl.split()
                # output pin is always the 2nd-to-last token before subckt name
                if toks[-2] == rcv:
                    toks[-2] = drv
                    nl = " ".join(toks)

        if jfe_ds_kf and re.match(r"^X§U[2367]\s+", nl):
            nl = nl.replace("JFEx140", "JFEx140_DS")

        if corner == "M1":
            if re.match(r"^R6 ", nl):
                nl = re.sub(r"1\.3K\s*$", "1.3013K", nl)
            elif re.match(r"^R14 ", nl):
                nl = re.sub(r"1\.3K\s*$", "1.3013K", nl)
            elif re.match(r"^X§U[26]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_MIS")
            elif re.match(r"^JF[13]\s+", nl):
                nl = nl.replace("MMBFJ309", "MMBFJ309_MIS")
        elif corner == "M2":
            if re.match(r"^JF[13]\s+", nl):
                nl = nl.replace("MMBFJ309", "MMBFJ309_HIMIS")
            elif re.match(r"^JF[24]\s+", nl):
                nl = nl.replace("MMBFJ309", "MMBFJ309_HI")
            elif nl.startswith("R40 6V_JFET N010 "):
                nl = "R40 -6V_FE_FILT N010 10K"
            elif nl.startswith("R39 N010 0 "):
                nl = "R39 N010 0 1.1K"
            elif nl.startswith("R4 6V_JFET N024 "):
                nl = "R4 -6V_FE_FILT N024 10K"
            elif nl.startswith("R3 N024 0 "):
                nl = "R3 N024 0 1.1K"
        elif corner == "M3":
            if re.match(r"^X§U[2367]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_HIP")
            elif nl.startswith("R40 6V_JFET N010 "):
                nl = "R40 6V_JFET N010 6.8K"
            elif nl.startswith("R4 6V_JFET N024 "):
                nl = "R4 6V_JFET N024 6.8K"
        elif corner == "SHG":
            if re.match(r"^X§U[2367]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_SHG")
            elif nl.startswith("C2 VO1- OUT1 "):
                nl = "C2 VO1- OUT1 3.65pF"
            elif nl.startswith("C14 VO2- OUT2 "):
                nl = "C14 VO2- OUT2 3.65pF"
        out.append(nl)

    if rs > 0.0:
        out.append(f"Rs_ext VIN VIN_SRC {rs}")
    if tian_loop:
        lname, mode = tian_loop
        _, rcv, drv = TIAN_LOOPS[lname]
        if mode == "V":
            out.extend([f"Vi {drv} {rcv} AC 1", f"Ii 0 {rcv} 0"])
        else:
            out.extend([f"Vi {drv} {rcv} 0", f"Ii 0 {rcv} AC 1"])
    if jfe_ds_kf:
        out.extend(JFEX140_DS_SUBCKT)
    if corner == "M1":
        out.extend(["Cpar_vo1m VO1- 0 0.5pF", "Cpar_vo2m VO2- 0 0.5pF"])
        out.extend(JFEX140_MIS_SUBCKT)
        out.extend(MMBFJ309_MIS_MODEL)
    elif corner == "M2":
        out.extend(MMBFJ309_HI_BATCH_MODELS)
    elif corner == "M3":
        out.extend(JFEX140_HIPINCH_SUBCKT)
    elif corner == "SHG":
        out.extend(["C10 VO1+ OUT1 0.2pF", "C16 VO2+ OUT2 0.2pF"])
        out.extend(JFEX140_SHG_SUBCKT)
    if temp_c != 27.0:
        out.append(f".temp {temp_c}")
    if extra_lines:
        out.extend(extra_lines)
    if save_nodes:
        out.append(".save " + " ".join(save_nodes))
    out.extend(analysis_lines if isinstance(analysis_lines, list) else [analysis_lines])
    out.append(".end")
    return "\n".join(out) + "\n"


def parse_raw_ascii(raw_p: Path, mode="mag"):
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
    is_cplx = mode in ("mag", "complex")
    for _ in range(npts):
        if i >= len(lines):
            break
        tok0 = lines[i].strip().split()[1]
        data[names[0]].append(float(tok0.split(",")[0] if is_cplx else tok0))
        i += 1
        for v in range(1, nvars):
            tok = lines[i].strip().split()[0]
            if mode == "complex":
                rv, iv = tok.split(",")
                data[names[v]].append(complex(float(rv), float(iv)))
            elif mode == "mag":
                rv, iv = tok.split(",")
                data[names[v]].append(math.hypot(float(rv), float(iv)))
            else:
                data[names[v]].append(float(tok))
            i += 1
    return data


def run_ltspice(tag, netlist, mode="mag", want_log=False):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True, timeout=TIMEOUT_S)
    dt = time.monotonic() - t0
    raw_p, log_p = cir.with_suffix(".raw"), cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
        raise RuntimeError(f"{tag} failed: rc={r.returncode} err={log_txt[-300:]}")
    d = parse_raw_ascii(raw_p, mode=mode)
    return (d, log_txt, dt) if want_log else (d, dt)


def interp_xy(xs, ys, xt):
    if xt <= xs[0]: return ys[0]
    if xt >= xs[-1]: return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0)) if (x0 > 0 and x1 > 0) else (xt - x0) / max(x1 - x0, 1e-30)
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(freqs, mags):
    m1k = interp_xy(freqs, mags, 1e3)
    av1k = 20.0 * math.log10(max(m1k, 1e-30))
    m10m = interp_xy(freqs, mags, 10e6)
    err10m = 20.0 * math.log10(max(m10m, 1e-30)) - av1k
    hi1 = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 30e6]
    hi2 = [m for f, m in zip(freqs, mags) if 30e6 <= f <= 300e6]
    pk_mid = 20.0 * math.log10(max(max(hi1), 1e-30)) - av1k
    pk_hf = 20.0 * math.log10(max(max(hi2), 1e-30)) - av1k
    thr = m1k / math.sqrt(2.0)
    f_lo, f_hi = freqs[0], freqs[-1]
    for j in range(len(freqs) - 1, 0, -1):
        if freqs[j] <= 1e3 and mags[j] >= thr and mags[j - 1] < thr:
            t = (thr - mags[j]) / (mags[j - 1] - mags[j])
            f_lo = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j - 1]) - math.log(freqs[j])))
            break
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            break
    return {"av1k_db": round(av1k, 4), "f_lo_hz": round(f_lo, 2), "f_hi_mhz": round(f_hi / 1e6, 3),
            "err10m_db": round(err10m, 3), "pk_mid_db": round(pk_mid, 3), "pk_hf_db": round(pk_hf, 2)}


def unwrap_deg(ph):
    out = [ph[0]]
    for p in ph[1:]:
        d = p - out[-1]
        while d > 180.0: d -= 360.0
        while d < -180.0: d += 360.0
        out.append(out[-1] + d)
    return out


def run_tian(tag, loop_name="U5", corner=None, temp_c=27.0, fstop="500Meg"):
    _, rcv, drv = TIAN_LOOPS[loop_name]
    dv, _ = run_ltspice(f"{tag}_tV", build_netlist(corner=corner, temp_c=temp_c, v2_line="V2 VIN 0 0", tian_loop=(loop_name, "V"),
                                                   save_nodes=[f"V({rcv})", f"V({drv})", "I(Vi)"], analysis_lines=f".ac dec 80 100 {fstop}"), mode="complex")
    di, _ = run_ltspice(f"{tag}_tI", build_netlist(corner=corner, temp_c=temp_c, v2_line="V2 VIN 0 0", tian_loop=(loop_name, "I"),
                                                   save_nodes=[f"V({rcv})", "I(Vi)"], analysis_lines=f".ac dec 80 100 {fstop}"), mode="complex")
    freqs = dv["frequency"]
    mag_db, raw_ph = [], []
    for v1, i1, v2, i2 in zip(dv[f"v({rcv.lower()})"], dv["i(vi)"], di[f"v({rcv.lower()})"], di["i(vi)"]):
        s = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -s / (1.0 + s) if abs(1.0 + s) > 1e-30 else complex(1e30, 0.0)
        mag_db.append(20.0 * math.log10(max(abs(t), 1e-30)))
        raw_ph.append(math.degrees(cmath.phase(t)))
    ph_unw = unwrap_deg(raw_ph)
    idx_1k = min(range(len(freqs)), key=lambda k: abs(freqs[k] - 1e3))
    while ph_unw[idx_1k] >= 180.0: ph_unw = [p - 360.0 for p in ph_unw]
    while ph_unw[idx_1k] < -180.0: ph_unw = [p + 360.0 for p in ph_unw]
    simple_1k = 20.0 * math.log10(max(abs(dv[f"v({drv.lower()})"][idx_1k] / dv[f"v({rcv.lower()})"][idx_1k]), 1e-30))
    ugf = pm = gm = None
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mag_db[j] >= 0.0 and mag_db[j + 1] < 0.0:
            tl = -mag_db[j] / (mag_db[j + 1] - mag_db[j])
            ugf = math.exp(math.log(freqs[j]) + tl * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            pm = 180.0 + ph_unw[j] + tl * (ph_unw[j + 1] - ph_unw[j])
            break
    for j in range(len(freqs) - 1):
        if freqs[j] >= 10e3 and ph_unw[j] >= -180.0 and ph_unw[j + 1] < -180.0:
            tl = (-180.0 - ph_unw[j]) / (ph_unw[j + 1] - ph_unw[j])
            gm = -(mag_db[j] + tl * (mag_db[j + 1] - mag_db[j]))
            break
    return {"t_1k_db": round(mag_db[idx_1k], 2), "diff_db": round(mag_db[idx_1k] - simple_1k, 3),
            "ugf_mhz": round(ugf / 1e6, 3) if ugf else None, "pm_deg": round(pm, 2) if pm is not None else None,
            "gm_db": round(gm, 2) if gm is not None else None}


def run_step():
    d, _ = run_ltspice("step", build_netlist(rs=50.0, v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)", save_nodes=["V(OUT_10M)"], analysis_lines=".tran 0 1.2u 0 1n"), mode="real")
    ts, vs = d["time"], d["v(out_10m)"]
    v0 = sum(v for t, v in zip(ts, vs) if t <= 90e-9) / max(1, sum(1 for t in ts if t <= 90e-9))
    vf_vals = [v for t, v in zip(ts, vs) if 0.90e-6 <= t <= 1.05e-6]
    vf = sum(vf_vals) / len(vf_vals)
    dv = vf - v0
    vpk = max((v - v0) * (1 if dv > 0 else -1) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)
    t10 = t90 = None
    for j in range(len(ts) - 1):
        if ts[j] < 95e-9: continue
        r0, r1 = (vs[j] - v0) / dv, (vs[j + 1] - v0) / dv
        if t10 is None and r0 <= 0.1 <= r1: t10 = ts[j] + (0.1 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
        if t90 is None and r0 <= 0.9 <= r1: t90 = ts[j] + (0.9 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j]); break
    return {"os_pct": round((vpk / abs(dv) - 1.0) * 100.0, 2), "tr_ns": round((t90 - t10) * 1e9, 2), "tail_mv": round(max(abs(v - vf) for v in vf_vals) * 1e3, 5)}


def check_asc_consistency():
    subprocess.run([LTSPICE, "-netlist", str(SRC_ASC)], cwd=str(NVG), capture_output=True, text=True, timeout=60, check=True)
    net_p = SRC_ASC.with_suffix(".net")
    try:
        def parse_m(log_p):
            res = {}
            for l in log_p.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"^(\w+):\s*mag\(V\([^)]+\)\)=\(([0-9.eE+-]+)dB", l.strip(), re.I)
                if m: res[m.group(1).lower()] = float(m.group(2))
            return res
        subprocess.run([LTSPICE, "-b", str(net_p)], cwd=str(NVG), capture_output=True, text=True, timeout=120, check=True)
        mn = parse_m(net_p.with_suffix(".log"))
        subprocess.run([LTSPICE, "-b", str(SRC_CIR)], cwd=str(NVG), capture_output=True, text=True, timeout=120, check=True)
        mc = parse_m(SRC_CIR.with_suffix(".log"))
        diffs = {k: abs(mn[k] - mc[kc]) for k, kc in (("gain_100k", "out_100k_1k"), ("gain_1m", "out_1m_1k"), ("gain_10m", "out_10m_1k"))}
        return {"net": mn, "cir_1k": {kc: mc[kc] for kc in ("out_100k_1k", "out_1m_1k", "out_10m_1k")}, "max_diff_db": max(diffs.values())}
    finally:
        for base in (net_p, SRC_CIR):
            for ext in (".net", ".raw", ".op.raw", ".log", ".db"):
                f = base.with_suffix(ext)
                if f.exists(): f.unlink()


def trapz_mean(ts, vs, t0, t1):
    sel = [(t, v) for t, v in zip(ts, vs) if t0 <= t <= t1]
    if len(sel) < 2: return float("nan")
    num = sum(0.5 * (sel[j][1] + sel[j + 1][1]) * (sel[j + 1][0] - sel[j][0]) for j in range(len(sel) - 1))
    return num / (sel[-1][0] - sel[0][0])


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try: p.unlink()
        except OSError: pass


def main():
    t0 = time.monotonic()

    # 0. .asc -> .net vs .cir consistency
    asc_chk = check_asc_consistency()
    print(f"ASC vs CIR max diff: {asc_chk['max_diff_db']:.3e} dB | {asc_chk['net']}", flush=True)

    # 1. AC + |Z_in|
    ac0_d, _ = run_ltspice("ac_rs0", build_netlist(rs=0.0, save_nodes=["V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "I(V2)"], analysis_lines=".ac dec 100 1 300Meg"))
    ac50_d, _ = run_ltspice("ac_rs50", build_netlist(rs=50.0, save_nodes=["V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"], analysis_lines=".ac dec 100 1 300Meg"))
    ac0 = {n: ac_metrics(ac0_d["frequency"], ac0_d[f"v({n.lower()})"]) for n in ("OUT1", "OUT_100K", "OUT_1M", "OUT_10M")}
    ac50 = {n: ac_metrics(ac50_d["frequency"], ac50_d[f"v({n.lower()})"]) for n in ("OUT1", "OUT_100K", "OUT_1M", "OUT_10M")}
    zin_10 = round(1.0 / max(interp_xy(ac0_d["frequency"], ac0_d["i(v2)"], 10.0), 1e-30) / 1e3, 2)
    print(f"AC Rs=0  100K:{ac0['OUT_100K']['f_hi_mhz']*1e3:.2f}kHz 1M:{ac0['OUT_1M']['f_hi_mhz']:.3f}MHz 10M:{ac0['OUT_10M']['f_hi_mhz']:.3f}MHz | Zin@10Hz={zin_10}k", flush=True)
    print(f"AC Rs=50 100K:{ac50['OUT_100K']['f_hi_mhz']*1e3:.2f}kHz 1M:{ac50['OUT_1M']['f_hi_mhz']:.3f}MHz 10M:{ac50['OUT_10M']['f_hi_mhz']:.3f}MHz (10M={ac50['OUT_10M']['err10m_db']:+.3f}dB)", flush=True)

    # 2. All 7 Closed-Loop Tian Checks + Step
    tian7 = {}
    for lname in ("U5", "U1", "U_BUF", "U_B1", "U_B2a", "U_B2b", "U_B3"):
        tian7[lname] = run_tian(f"t7_{lname}", loop_name=lname)
        print(f"Tian {lname:5s}: {tian7[lname]}", flush=True)
    step = run_step()
    print(f"Step 100uV: {step}", flush=True)

    # 3. Process Corners NOM / M1 / M2 / M3 + SHG (informational)
    corners = {}
    for cn, tc in (("NOM", 27.0), ("M1", 27.0), ("M2", 27.0), ("M3", 27.0), ("SHG", 0.0)):
        ca = None if cn == "NOM" else cn
        op_d, _ = run_ltspice(f"op_{cn}", build_netlist(corner=ca, temp_c=tc, v2_line="V2 VIN 0 0", analysis_lines=".op"), mode="real")
        g = lambda k: op_d[k.lower()][0]
        op = {"Vds_U2": round(g("v(n011)") - g("v(n015)"), 4), "Vds_JF1": round(g("v(vo1-)") - g("v(n011)"), 4),
              "U5_CM": round(4.0 - g("v(vo1-)"), 4), "U1_CM": round(g("v(n016)") + 4.0, 4)}
        cd, _ = run_ltspice(f"ac_{cn}", build_netlist(corner=ca, temp_c=tc, rs=50.0, save_nodes=["V(OUT_10M)"], analysis_lines=".ac dec 80 1 300Meg"))
        cac = ac_metrics(cd["frequency"], cd["v(out_10m)"])
        ct = tian7["U5"] if cn == "NOM" else run_tian(f"tc_{cn}", loop_name="U5", corner=ca, temp_c=tc, fstop="300Meg")
        corners[cn] = {"op": op, "ac": cac, "tian": ct, "temp_c": tc}
        print(f"Corner {cn:3s} ({int(tc)}C): op={op} | f_hi={cac['f_hi_mhz']} err10M={cac['err10m_db']} pkMid={cac['pk_mid_db']} | PM={ct['pm_deg']}", flush=True)

    # 4. Input-Referred Noise (model KF & TI DS KF=2.6e-18)
    noise = {}
    for kf_lbl, ds_kf in (("model", False), ("ds", True)):
        noise[kf_lbl] = {}
        for nd in ("OUT_100K", "OUT_10M"):
            dn, _ = run_ltspice(f"n_{kf_lbl}_{nd}", build_netlist(jfe_ds_kf=ds_kf, rs=0.0, analysis_lines=f".noise V({nd}) V2 dec 30 1 20Meg"), mode="real")
            noise[kf_lbl][nd] = {
                (f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")): round(interp_xy(dn["frequency"], dn["v(inoise)"], f) * 1e9, 3)
                for f in NOISE_FREQS
            }
    print(f"Noise: {noise}", flush=True)

    # 5. 4-Rail PSRR (NOM & M1 mismatch) + Ferrite-bead rail transfer peaking
    av100 = 10.0 ** (ac0["OUT_100K"]["av1k_db"] / 20.0)
    av10m = 10.0 ** (ac0["OUT_10M"]["av1k_db"] / 20.0)
    psrr = {}
    for mode_lbl, ca in (("NOM", None), ("M1", "M1")):
        psrr[mode_lbl] = {}
        for rname, kw in (("+6V_FE", {"v3_line": "V3 6V_FE 0 6V AC 1"}), ("-6V_FE", {"v4_line": "V4 -6V_FE 0 -6V AC 1"}),
                          ("+5V_POST", {"v5_line": "V5 5V_POST 0 5V AC 1"}), ("-5V_POST", {"v6_line": "V6 -5V_POST 0 -5V AC 1"})):
            dp, _ = run_ltspice(f"p_{mode_lbl}_{rname.replace('+','p').replace('-','m')}", build_netlist(corner=ca, v2_line="V2 VIN 0 0", save_nodes=["V(OUT_100K)", "V(OUT_10M)"], analysis_lines=".ac dec 40 10 20Meg", **kw))
            psrr[mode_lbl][rname] = {"OUT_100K": {}, "OUT_10M": {}}
            for f in PSRR_FREQS:
                lbl = f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")
                psrr[mode_lbl][rname]["OUT_100K"][lbl] = round(20.0 * math.log10(av100 / max(interp_xy(dp["frequency"], dp["v(out_100k)"], f), 1e-30)), 1)
                psrr[mode_lbl][rname]["OUT_10M"][lbl] = round(20.0 * math.log10(av10m / max(interp_xy(dp["frequency"], dp["v(out_10m)"], f), 1e-30)), 1)
    # Rail transfer peaking (10 Hz - 100 MHz) — all 4 filtered rails
    fb_xfer = {}
    for lbl, kw, node in (("pos_6V", {"v3_line": "V3 6V_FE 0 6V AC 1"}, "6v_fe_filt"),
                          ("neg_6V", {"v4_line": "V4 -6V_FE 0 -6V AC 1"}, "-6v_fe_filt"),
                          ("pos_5V", {"v5_line": "V5 5V_POST 0 5V AC 1"}, "5v_post_filt"),
                          ("neg_5V", {"v6_line": "V6 -5V_POST 0 -5V AC 1"}, "-5v_post_filt")):
        dr, _ = run_ltspice(f"fb_{lbl}", build_netlist(v2_line="V2 VIN 0 0", save_nodes=[f"V({node.upper()})"], analysis_lines=".ac dec 100 10 100Meg", **kw))
        fs, ms = dr["frequency"], dr[f"v({node})"]
        pk_db = 20.0 * math.log10(max(ms))
        fb_xfer[lbl] = {"max_db": round(pk_db, 4), "at_100k": round(20.0 * math.log10(interp_xy(fs, ms, 100e3)), 1),
                        "at_1m": round(20.0 * math.log10(interp_xy(fs, ms, 1e6)), 1), "at_10m": round(20.0 * math.log10(interp_xy(fs, ms, 10e6)), 1)}
    print(f"FB xfer: {fb_xfer}", flush=True)
    print(f"PSRR NOM +6V_FE OUT_10M: {psrr['NOM']['+6V_FE']['OUT_10M']}", flush=True)
    print(f"PSRR NOM -6V_FE OUT_10M: {psrr['NOM']['-6V_FE']['OUT_10M']}", flush=True)
    print(f"PSRR M1  +6V_FE OUT_10M: {psrr['M1']['+6V_FE']['OUT_10M']}", flush=True)
    print(f"PSRR M1  -6V_FE OUT_10M: {psrr['M1']['-6V_FE']['OUT_10M']}", flush=True)

    # 6. Out-of-Band Switching Ripple Rejection (delayed start + exact integer-cycle trapz mean)
    oob = {}
    for lbl, fsw, amp, tstop, tstep, t_b0, t_b1, t_w0, t_w1, nodes in (
        ("B1_2mV_500kHz", "500k", "2m", "120u", "0.05u", 10e-6, 19e-6, 80e-6, 120e-6, ["V(B1_AMP)", "V(OUT_100K)"]),
        ("B1_5mV_1MHz",   "1Meg", "5m", "100u", "0.02u", 10e-6, 19e-6, 60e-6, 100e-6, ["V(B1_AMP)", "V(OUT_100K)"]),
        ("B2_5mV_5MHz",   "5Meg", "5m", "30u",  "0.01u", 2e-6,  9e-6,  20e-6, 30e-6,  ["V(B2a_OUT)", "V(B2b_OUT)", "V(OUT_1M)"]),
    ):
        do, _ = run_ltspice(f"oob_{lbl}", build_netlist(v2_line=f"V2 VIN 0 SINE(0 {amp} {fsw} {t_b1 + 1e-6:.2e})",
                                                        save_nodes=nodes, analysis_lines=f".tran 0 {tstop} 0 {tstep}"), mode="real")
        ts = do["time"]
        if lbl.startswith("B1_"):
            b1w = [v for t, v in zip(ts, do["v(b1_amp)"]) if t_w0 <= t <= t_w1]
            o_base = trapz_mean(ts, do["v(out_100k)"], t_b0, t_b1)
            o_mean = trapz_mean(ts, do["v(out_100k)"], t_w0, t_w1)
            oob[lbl] = {"amp_min": round(min(b1w), 3), "amp_max": round(max(b1w), 3),
                        "dc_shift_mv": round((o_mean - o_base) * 1e3, 3)}
        else:
            b2aw = [v for t, v in zip(ts, do["v(b2a_out)"]) if t_w0 <= t <= t_w1]
            b2bw = [v for t, v in zip(ts, do["v(b2b_out)"]) if t_w0 <= t <= t_w1]
            o_base = trapz_mean(ts, do["v(out_1m)"], t_b0, t_b1)
            o_mean = trapz_mean(ts, do["v(out_1m)"], t_w0, t_w1)
            oob[lbl] = {"b2a_min": round(min(b2aw), 3), "b2a_max": round(max(b2aw), 3),
                        "b2b_min": round(min(b2bw), 3), "b2b_max": round(max(b2bw), 3),
                        "dc_shift_mv": round((o_mean - o_base) * 1e3, 3)}
        print(f"OOB {lbl}: {oob[lbl]}", flush=True)

    # 7. Large-Signal, THD & Overload Protection
    dfs, log_fs, _ = run_ltspice("fs_3m5", build_netlist(rs=50.0, v2_line="V2 VIN 0 SINE(0 3.5m 10k)",
                                                         save_nodes=["V(OUT_10M)"], extra_lines=[".four 10k V(OUT_10M)"],
                                                         analysis_lines=".tran 0 500u 0 0.2u"), mode="real", want_log=True)
    o10_fs = [v for t, v in zip(dfs["time"], dfs["v(out_10m)"]) if t >= 200e-6]
    m_thd = re.search(r"Total Harmonic Distortion:\s*([0-9.eE+-]+)%", log_fs)
    fs_res = {"swing": [round(min(o10_fs), 4), round(max(o10_fs), 4)], "thd_pct": m_thd.group(1) if m_thd else "?"}
    print(f"FS 3.5mVpk: {fs_res}", flush=True)

    ol_res = {}
    for amp in ("10m", "100m", "1"):
        dol, _ = run_ltspice(f"ol_{amp}", build_netlist(
            rs=50.0, v2_line=f"V2 VIN 0 SINE(0 {amp} 10k)",
            save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)",
                        "V(B3_INP)", "V(B3_FB)", "V(VSUM)", "V(OUT_10M)",
                        "V(6V_FE_FILT)", "V(-6V_FE_FILT)", "V(5V_POST_FILT)", "V(-5V_POST_FILT)"],
            analysis_lines=".tran 0 300u 0 0.5u"
        ), mode="real")
        p_rail = dol["v(6v_fe_filt)"]; n_rail = dol["v(-6v_fe_filt)"]
        p5_rail = dol["v(5v_post_filt)"]; n5_rail = dol["v(-5v_post_filt)"]
        ol_res[amp] = {
            "I_b1_ma": round(max(abs(x) for x in dol["i(r_in_b1)"]) * 1e3, 2),
            "I_b2_ma": round(max(abs(x) for x in dol["i(r_in_b2)"]) * 1e3, 2),
            "I_buf_ma": round(max(abs(x) for x in dol["i(r_in_buf)"]) * 1e3, 2),
            "I_b2b_ma": round(max(abs(x) for x in dol["i(r_in_b2b)"]) * 1e3, 2),
            "I_b3_ma": round(max(abs(x) for x in dol["i(r_in_b3)"]) * 1e3, 2),
            "Vid_843_v": round(max(abs(a - b) for a, b in zip(dol["v(b3_inp)"], dol["v(b3_fb)"])), 4),
            "p6v_bnc_mv": round((max(p_rail) - min(p_rail)) * 1e3, 2),
            "n6v_bnc_mv": round((max(n_rail) - min(n_rail)) * 1e3, 2),
            "p5v_bnc_mv": round((max(p5_rail) - min(p5_rail)) * 1e3, 2),
            "n5v_bnc_mv": round((max(n5_rail) - min(n5_rail)) * 1e3, 2),
            "out10m": [round(min(dol["v(out_10m)"]), 3), round(max(dol["v(out_10m)"]), 3)],
        }
        print(f"OL {amp:4s}: {ol_res[amp]}", flush=True)

    # 7B. Soaked Csum Polarity-Flip (-1V x 300ms -> +1V)
    dfl, _ = run_ltspice("ol_flip", build_netlist(
        rs=50.0,
        v2_line="V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)",
        options_line=".options solver=alt method=gear trtol=7",
        save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)", "V(B3_INP)", "V(B3_FB)"],
        analysis_lines=".tran 0 315m 0 100u"
    ), mode="real")
    ts_f = dfl["time"]
    def _pk_f(k): return round(max(abs(x) for t, x in zip(ts_f, dfl[k]) if t >= 0.299) * 1e3, 2)
    flip_res = {
        "I_b1_ma": _pk_f("i(r_in_b1)"),
        "I_b2_ma": _pk_f("i(r_in_b2)"),
        "I_buf_ma": _pk_f("i(r_in_buf)"),
        "I_b2b_ma": _pk_f("i(r_in_b2b)"),
        "I_b3_ma": _pk_f("i(r_in_b3)"),
        "Vid_843_v": round(max(abs(a - b) for t, a, b in zip(ts_f, dfl["v(b3_inp)"], dfl["v(b3_fb)"]) if t >= 0.299), 4),
    }
    print(f"OL Flip: {flip_res}", flush=True)

    # 8. Unseeded Startup & Full Power-Off Suite (insert 0V sense at U1/U15 IN+ pins to capture total pin current incl. C_u1_inp/C_u15_inp)
    startup = {}
    for sn, v3, v4, v5, v6, ub, ts, tstep, v2l in (
        ("B1_simul",          "PWL(0 0 100u 0 5.1m 6)", "PWL(0 0 100u 0 5.1m -6)", "PWL(0 0 100u 0 5.1m 5)", "PWL(0 0 100u 0 5.1m -5)", False, "100m", "100u", "V2 VIN 0 0"),
        ("B2_FE_first",       "PWL(0 0 100u 0 5.1m 6)", "PWL(0 0 100u 0 5.1m -6)", "PWL(0 0 50.1m 0 55.1m 5)", "PWL(0 0 50.1m 0 55.1m -5)", False, "100m", "100u", "V2 VIN 0 0"),
        ("B4_post_drop",      "6", "-6", "PWL(0 5 1m 5 6m 0)", "PWL(0 -5 1m -5 6m 0)", True, "30m", "100u", "V2 VIN 0 PULSE(0 0.5 0.5m 10u 10u 50m 100m)"),
        ("B5_FE_sym_1ms",     "PWL(0 6 1m 6 2m 0)", "PWL(0 -6 1m -6 2m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
        ("B6_FE_sym_5ms",     "PWL(0 6 1m 6 6m 0)", "PWL(0 -6 1m -6 6m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
        ("B7_FE_neg_first_1ms", "6", "PWL(0 -6 1m -6 2m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
    ):
        nl_s = build_netlist(
            use_bias=ub, v2_line=v2l,
            v3_line=f"V3 6V_FE 0 {v3}", v4_line=f"V4 -6V_FE 0 {v4}",
            v5_line=f"V5 5V_POST 0 {v5}", v6_line=f"V6 -5V_POST 0 {v6}",
            extra_lines=["V_sens_u1 U1_INP U1_PINP 0", "V_sens_u15 U15_INP U15_PINP 0"],
            save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(V_sens_u1)", "I(V_sens_u15)"],
            analysis_lines=f".tran 0 {ts} 0 {tstep}"
        )
        nl_s = nl_s.replace("X§U1 U1_INP N017 ", "X§U1 U1_PINP N017 ", 1).replace("X§U15 U15_INP N031 ", "X§U15 U15_PINP N031 ", 1)
        ds, _ = run_ltspice(sn, nl_s, mode="real")
        startup[sn] = {
            "I_B1_ma": round(max(abs(x) for x in ds["i(r_in_b1)"]) * 1e3, 2),
            "I_B2_ma": round(max(abs(x) for x in ds["i(r_in_b2)"]) * 1e3, 2),
            "I_BUF_ma": round(max(abs(x) for x in ds["i(r_in_buf)"]) * 1e3, 2),
            "I_U1_ma": round(max(abs(x) for x in ds["i(v_sens_u1)"]) * 1e3, 2),
            "I_U15_ma": round(max(abs(x) for x in ds["i(v_sens_u15)"]) * 1e3, 2),
        }
        print(f"Startup/Off {sn:20s}: {startup[sn]}", flush=True)

    # Also grab DC drops across all 4 ferrite beads
    dop, _ = run_ltspice("dc_nom", build_netlist(use_bias=True, v2_line="V2 VIN 0 0", analysis_lines=".op"), mode="real")
    dc_p6 = dop["v(6v_fe_filt)"][0]
    dc_n6 = dop["v(-6v_fe_filt)"][0]
    dc_p5 = dop["v(5v_post_filt)"][0]
    dc_n5 = dop["v(-5v_post_filt)"][0]
    dc_jf = dop["v(6v_jfet)"][0]

    elapsed = round(time.monotonic() - t0, 1)

    # Write SIGNOFF_V13_RESULTS.md
    md = [
        "# `v13` 全量 Signoff 回归报告",
        "",
        f"> **脚本**：[run_signoff_v13.py](run_signoff_v13.py)（直接读取 `v13` 主网表 `New_3Branch_100k_1M_10M.cir`，无补丁脚本）",
        f"> **仿真耗时**：`{elapsed} s`（LTspice `solver=alt`，真实负载 `1 MΩ // 115 pF` & `50 Ω`）",
        f"> **`.asc → .net` vs `.cir` 最大差异**：**`{asc_chk['max_diff_db']:.3e} dB`**（`OUT_100K={asc_chk['net']['gain_100k']:.6f}` / `OUT_1M={asc_chk['net']['gain_1m']:.6f}` / `OUT_10M={asc_chk['net']['gain_10m']:.6f} dB`）",
        "",
        "## 一、AC 频响、`|Z_in|` 与阶跃",
        "",
        f"- **`|Z_in| @ 10 Hz`**：**`{zin_10:.2f} kΩ`**（`Rbias_ac = 220 kΩ`）",
        f"- **`OUT_100K`（`Rs=0 / 50 Ω`）**：`{ac0['OUT_100K']['av1k_db']:.4f} dB`，`[{ac0['OUT_100K']['f_lo_hz']:.2f} Hz, {ac0['OUT_100K']['f_hi_mhz']*1e3:.2f} kHz]`",
        f"- **`OUT_1M`（`Rs=0 / 50 Ω`）**：`{ac0['OUT_1M']['av1k_db']:.4f} dB`，`[{ac0['OUT_1M']['f_lo_hz']:.2f} Hz, {ac0['OUT_1M']['f_hi_mhz']:.3f} MHz]`",
        f"- **`OUT_10M`（`Rs=0 / 50 Ω`）**：`{ac0['OUT_10M']['av1k_db']:.4f} / {ac50['OUT_10M']['av1k_db']:.4f} dB`，`f_hi = {ac0['OUT_10M']['f_hi_mhz']:.3f} / {ac50['OUT_10M']['f_hi_mhz']:.3f} MHz`，`10 MHz = {ac0['OUT_10M']['err10m_db']:+.3f} / {ac50['OUT_10M']['err10m_db']:+.3f} dB`，`pkMid = {ac50['OUT_10M']['pk_mid_db']:+.3f} dB`，`pkHF = {ac50['OUT_10M']['pk_hf_db']:.2f} dB`",
        f"- **`100 µV` 阶跃（`Rs=50 Ω`）**：`OS = {step['os_pct']:.2f}%`，`t_r = {step['tr_ns']:.2f} ns`，`tail = {step['tail_mv']:.5f} mV`",
        f"- **四轨磁珠退耦压降**：`+6V_FE_FILT = {dc_p6:.5f} V`（降 `{(6.0-dc_p6)*1e3:.2f} mV`）、`-6V_FE_FILT = {dc_n6:.5f} V`（降 `{(dc_n6+6.0)*1e3:.2f} mV`）、`+5V_POST_FILT = {dc_p5:.5f} V`（降 `{(5.0-dc_p5)*1e3:.2f} mV`）、`-5V_POST_FILT = {dc_n5:.5f} V`（降 `{(dc_n5+5.0)*1e3:.2f} mV`）、`6V_JFET = {dc_jf:.5f} V`",
        "",
        "## 二、全部 7 路闭环 Tian 稳定性（`100 Hz – 500 MHz`）",
        "",
        "| 环路 | `T@1kHz` (dB) | 自检差 (dB) | `UGF` (MHz) | **`PM` (°)** | `GM` (dB) |",
        "| :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for lname, t in tian7.items():
        gm = "无穿越" if t["gm_db"] is None else f"{t['gm_db']:.2f}"
        md.append(f"| `{lname}` | {t['t_1k_db']:.2f} | {t['diff_db']:+.3f} | {t['ugf_mhz']:.3f} | **{t['pm_deg']:.2f}** | {gm} |")

    md.extend([
        "",
        "## 三、工艺角回归（`NOM / M1 / M2 / M3` + `SHG` 浅夹断高 `gm` 参考）",
        "",
        "| 工艺角 | 温度 | `Vds(U2)` | `Vds(JF1)` | `U5 CM` | `U1 CM` | `f_hi` (MHz) | `err@10M` (dB) | `pkMid` (dB) | **`PM` (°)** |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for cn in ("NOM", "M1", "M2", "M3", "SHG"):
        c = corners[cn]
        md.append(f"| `{cn}` | `{int(c['temp_c'])}°C` | {c['op']['Vds_U2']:.4f} | {c['op']['Vds_JF1']:.4f} | +{c['op']['U5_CM']:.4f} | +{c['op']['U1_CM']:.4f} | {c['ac']['f_hi_mhz']:.3f} | {c['ac']['err10m_db']:+.3f} | {c['ac']['pk_mid_db']:+.3f} | **{c['tian']['pm_deg']:.2f}** |")

    md.extend([
        "",
        "## 四、输入等效噪声（`Rs = 0 Ω`, `nV/√Hz`）",
        "",
        "| 模型 / 节点 | 1 Hz | 10 Hz | 100 Hz | 1 kHz | 100 kHz | 1 MHz | 10 MHz |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for kl, kn in (("model", "模型 `KF=0.04e-18`"), ("ds", "TI 手册 `KF=2.6e-18`")):
        for nd in ("OUT_100K", "OUT_10M"):
            v = noise[kl][nd]
            md.append(f"| {kn} / `{nd}` | {v['1Hz']:.3f} | {v['10Hz']:.3f} | {v['100Hz']:.3f} | {v['1kHz']:.3f} | {v['100kHz']:.3f} | {v['1MHz']:.3f} | {v['10MHz']:.3f} |")

    md.extend([
        "",
        "## 五、四轨独立 PSRR（`NOM` & `M1` 失配，dB）与磁珠传递函数",
        "",
        f"- **四轨磁珠传递函数（`10 Hz – 100 MHz`）**：`+6V_FE` 峰化 **`{fb_xfer['pos_6V']['max_db']:+.4f} dB`**（`100k/1M/10M = {fb_xfer['pos_6V']['at_100k']}/{fb_xfer['pos_6V']['at_1m']}/{fb_xfer['pos_6V']['at_10m']} dB`）；`-6V_FE` 峰化 **`{fb_xfer['neg_6V']['max_db']:+.4f} dB`**（`{fb_xfer['neg_6V']['at_100k']}/{fb_xfer['neg_6V']['at_1m']}/{fb_xfer['neg_6V']['at_10m']} dB`）；`+5V_POST` 峰化 **`{fb_xfer['pos_5V']['max_db']:+.4f} dB`**（`{fb_xfer['pos_5V']['at_100k']}/{fb_xfer['pos_5V']['at_1m']}/{fb_xfer['pos_5V']['at_10m']} dB`）；`-5V_POST` 峰化 **`{fb_xfer['neg_5V']['max_db']:+.4f} dB`**（`{fb_xfer['neg_5V']['at_100k']}/{fb_xfer['neg_5V']['at_1m']}/{fb_xfer['neg_5V']['at_10m']} dB`）。",
        "",
        "| 模式 / 电源轨 / 节点 | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 10 MHz |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for ml in ("NOM", "M1"):
        for rn in ("+6V_FE", "-6V_FE", "+5V_POST", "-5V_POST"):
            for nd in ("OUT_100K", "OUT_10M"):
                p = psrr[ml][rn][nd]
                md.append(f"| `{ml}` / `{rn}` / `{nd}` | {p['100Hz']:.1f} | {p['1kHz']:.1f} | {p['10kHz']:.1f} | {p['100kHz']:.1f} | {p['1MHz']:.1f} | {p['10MHz']:.1f} |")

    md.extend([
        "",
        "## 六、带外开关纹波抑制（延时起振 + 整数周期梯形积分均值）",
        "",
        f"- `OUT_100K` @ `2 mVpk, 500 kHz`：`B1_AMP ∈ [{oob['B1_2mV_500kHz']['amp_min']:+.3f}, {oob['B1_2mV_500kHz']['amp_max']:+.3f}] V`（零削波），`DC 漂移 = {oob['B1_2mV_500kHz']['dc_shift_mv']:+.3f} mV`",
        f"- `OUT_100K` @ `5 mVpk, 1 MHz`：`B1_AMP ∈ [{oob['B1_5mV_1MHz']['amp_min']:+.3f}, {oob['B1_5mV_1MHz']['amp_max']:+.3f}] V`（零削波），`DC 漂移 = {oob['B1_5mV_1MHz']['dc_shift_mv']:+.3f} mV`",
        f"- `OUT_1M` @ `5 mVpk, 5 MHz`：`B2a ∈ [{oob['B2_5mV_5MHz']['b2a_min']:+.3f}, {oob['B2_5mV_5MHz']['b2a_max']:+.3f}] V`，`B2b ∈ [{oob['B2_5mV_5MHz']['b2b_min']:+.3f}, {oob['B2_5mV_5MHz']['b2b_max']:+.3f}] V`（零削波），`DC 漂移 = {oob['B2_5mV_5MHz']['dc_shift_mv']:+.3f} mV`",
        "",
        "## 七、大信号、THD 与过载保护核验（`Rs = 50 Ω`, `10 kHz`）",
        "",
        f"- **`3.5 mVpk` 满量程**：`OUT_10M ∈ [{fs_res['swing'][0]:+.4f}, {fs_res['swing'][1]:+.4f}] V`，`.four 10k` **THD = `{fs_res['thd_pct']}%`**",
        "",
        "| 输入幅值 | `I(R_in_b1)` | `I(R_in_b2)` | `I(R_in_buf)` | **`I(R_in_b2b)`** | **`I(R_in_b3)`** | **`\\|V_id(OPA843)\\|`** | `±6V_FILT` 弹跳 | `±5V_FILT` 弹跳 | `OUT_10M` (V) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |",
    ])
    for amp in ("10m", "100m", "1"):
        o = ol_res[amp]
        md.append(f"| `{amp}Vpk` | {o['I_b1_ma']:.2f} mA | {o['I_b2_ma']:.2f} mA | {o['I_buf_ma']:.2f} mA | **{o['I_b2b_ma']:.2f} mA** | **{o['I_b3_ma']:.2f} mA** | **{o['Vid_843_v']:.4f} V** | `{o['p6v_bnc_mv']:.1f}/{o['n6v_bnc_mv']:.1f} mV` | `{o['p5v_bnc_mv']:.1f}/{o['n5v_bnc_mv']:.1f} mV` | `[{o['out10m'][0]:+.3f}, {o['out10m'][1]:+.3f}]` |")
    md.extend([
        "",
        f"- **极端 `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）**：`I(R_in_b1) =` **`{flip_res['I_b1_ma']:.2f} mA`**、`I(R_in_b2) =` **`{flip_res['I_b2_ma']:.2f} mA`**、`I(R_in_buf) = {flip_res['I_buf_ma']:.2f} mA`、`I(R_in_b2b) = {flip_res['I_b2b_ma']:.2f} mA`、`I(R_in_b3) = {flip_res['I_b3_ma']:.2f} mA`、`|V_id(OPA843)| = {flip_res['Vid_843_v']:.4f} V`（全部 `OPA1612` 输入电流 `< 10 mA`：{'✅ PASS' if max(flip_res['I_b1_ma'], flip_res['I_b2_ma'], flip_res['I_buf_ma'], flip_res['I_b2b_ma']) < 10.0 else '❌ FAIL'}）。",
    ])

    md.extend([
        "",
        "## 八、无 `.loadbias` 上电与全工况掉电灌流核验（上限 `±10 mA`）",
        "",
        "| 工况 | `I(R_in_b1)` | `I(R_in_b2)` | `I(R_in_buf)` | **`I(U1:IN+)`** | **`I(U15:IN+)`** | 结论 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | :---: |",
    ])
    for sn, s in startup.items():
        ok = "✅ PASS" if max(s.values()) < 10.0 else "❌ FAIL"
        md.append(f"| `{sn}` | {s['I_B1_ma']:.2f} mA | {s['I_B2_ma']:.2f} mA | {s['I_BUF_ma']:.2f} mA | **{s['I_U1_ma']:.2f} mA** | **{s['I_U15_ma']:.2f} mA** | {ok} |")

    REPORT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT_MD} in {elapsed} s")
    cleanup_tmp()


if __name__ == "__main__":
    main()
