import cmath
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
    r"C:\Users\16879\.gemini\antigravity\brain\bd26bcb7-bc3e-480f-a815-dad06c8c8bd6\scratch\comp_v11_2d_summary.json"
)

TIMEOUT_S = 120
PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
NOISE_FREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]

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

S1M_MODEL = ".model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)"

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


def build_netlist(
    *,
    c2_val="4.3pF",
    c55_val="10pF",
    c10_val=None,
    c5_val="3pF",
    rs=0.0,
    v2_line="V2 VIN 0 AC 1",
    v3_line=None,
    v4_line=None,
    v5_line=None,
    v6_line=None,
    jfe_ds_kf=False,
    corner=None,
    tian_mode=None,
    save_nodes=None,
    analysis_lines,
    extra_lines=None,
):
    out = []
    for l in load_v10_lines():
        s = l.strip()
        if s == ".end" or l.startswith(".ac "):
            continue
        if l.startswith("V2 VIN 0 "):
            out.append(v2_line)
            continue
        if l.startswith("V3 6V_FE 0 ") and v3_line is not None:
            out.append(v3_line)
            continue
        if l.startswith("V4 -6V_FE 0 ") and v4_line is not None:
            out.append(v4_line)
            continue
        if l.startswith("V5 5V_POST 0 ") and v5_line is not None:
            out.append(v5_line)
            continue
        if l.startswith("V6 -5V_POST 0 ") and v6_line is not None:
            out.append(v6_line)
            continue
        # Remove or replace C10/C16
        if re.match(r"^C10 VO1\+ OUT1 ", l):
            if c10_val is not None:
                out.append(f"C10 VO1+ OUT1 {c10_val}")
            continue
        if re.match(r"^C16 VO2\+ OUT2 ", l):
            if c10_val is not None:
                out.append(f"C16 VO2+ OUT2 {c10_val}")
            continue

        nl = l
        # Update C2/C14 and C55/C56
        if re.match(r"^C2 VO1- OUT1 ", nl):
            nl = f"C2 VO1- OUT1 {c2_val}"
        elif re.match(r"^C14 VO2- OUT2 ", nl):
            nl = f"C14 VO2- OUT2 {c2_val}"
        elif re.match(r"^C§1pF OUT1 N014 ", nl):
            nl = f"C55 OUT1 N014 {c55_val}"
        elif re.match(r"^C56 OUT2 N028 ", nl):
            nl = f"C56 OUT2 N028 {c55_val}"
        # Update C5/C6/C12/C13
        elif re.match(r"^C5 VO1- 0 ", nl):
            nl = f"C5 VO1- 0 {c5_val}"
        elif re.match(r"^C6 VO1\+ 0 ", nl):
            nl = f"C6 VO1+ 0 {c5_val}"
        elif re.match(r"^C12 VO2- 0 ", nl):
            nl = f"C12 VO2- 0 {c5_val}"
        elif re.match(r"^C13 VO2\+ 0 ", nl):
            nl = f"C13 VO2+ 0 {c5_val}"
        # Tian break on U5 output
        elif tian_mode and nl.startswith("X§U5 VO1+ VO1- 6V_FE -6V_FE OUT1 OPA161x"):
            nl = "X§U5 VO1+ VO1- 6V_FE -6V_FE U5_OUT OPA161x"

        # Two-stage input clamp: insert VIN_LIM before R_pre / R_run_sw
        if re.match(r"^(R_pre|R_run_sw)\s+VIN\s+", nl):
            nl = re.sub(r"\bVIN\b", "VIN_LIM", nl, count=1)

        # JFE2140 datasheet KF
        if jfe_ds_kf and re.match(r"^X§U[2367]\s+", nl):
            nl = nl.replace("JFEx140", "JFEx140_DS")

        # Corners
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
                nl = "R40 -6V_FE N010 10K"
            elif nl.startswith("R39 N010 0 "):
                nl = "R39 N010 0 1.1K"
            elif nl.startswith("R4 6V_JFET N024 "):
                nl = "R4 -6V_FE N024 10K"
            elif nl.startswith("R3 N024 0 "):
                nl = "R3 N024 0 1.1K"
        elif corner == "M3":
            if re.match(r"^X§U[2367]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_HIP")
            elif nl.startswith("R40 6V_JFET N010 "):
                nl = "R40 6V_JFET N010 6.8K"
            elif nl.startswith("R4 6V_JFET N024 "):
                nl = "R4 6V_JFET N024 6.8K"

        out.append(nl)

    # Series input resistor + optional source impedance
    if rs > 0.0:
        out.append(f"Rs_ext VIN VIN_SRC {rs}")
        out.append("R_lim_in VIN_SRC VIN_LIM 2.2R")
    else:
        out.append("R_lim_in VIN VIN_LIM 2.2R")

    # Stage-1 high-surge anti-parallel S1M diodes on VIN_AC
    out.append(S1M_MODEL)
    out.append("D_s1p VIN_AC 0 S1M")
    out.append("D_s1n 0 VIN_AC S1M")

    # Real loads on OUT_100K & OUT_1M (Rload_10M 50R is already in v10 deck)
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
    ])

    if tian_mode == "V":
        out.append("Vi U5_OUT OUT1 AC 1")
        out.append("Ii 0 OUT1 0")
    elif tian_mode == "I":
        out.append("Vi U5_OUT OUT1 0")
        out.append("Ii 0 OUT1 AC 1")

    if jfe_ds_kf:
        out.extend(JFEX140_DS_SUBCKT)
    if corner == "M1":
        out.append("Cpar_vo1m VO1- 0 0.5pF")
        out.append("Cpar_vo2m VO2- 0 0.5pF")
        out.extend(JFEX140_MIS_SUBCKT)
        out.extend(MMBFJ309_MIS_MODEL)
    elif corner == "M2":
        out.extend(MMBFJ309_HI_BATCH_MODELS)
    elif corner == "M3":
        out.extend(JFEX140_HIPINCH_SUBCKT)

    if extra_lines:
        out.extend(extra_lines)
    if save_nodes:
        out.append(".save " + " ".join(save_nodes))
    if isinstance(analysis_lines, str):
        out.append(analysis_lines)
    else:
        out.extend(analysis_lines)
    out.append(".end")
    return "\n".join(out) + "\n"


def parse_raw_ascii(raw_p: Path, mode: str = "mag"):
    """mode: 'mag' (complex->abs), 'complex' (complex), 'real' (float)."""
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
        if is_cplx:
            re0, _ = tok0.split(",")
            data[names[0]].append(float(re0))
        else:
            data[names[0]].append(float(tok0))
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


def run_ltspice(tag: str, netlist: str, mode: str = "mag", timeout_s: int = TIMEOUT_S):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    r = subprocess.run(
        [LTSPICE, "-b", "-ascii", str(cir)],
        cwd=str(THIS_DIR),
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    dt = time.monotonic() - t0
    raw_p = cir.with_suffix(".raw")
    log_p = cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
        return None, f"rc={r.returncode} dt={dt:.2f}s err={log_txt[-350:]}", dt
    return parse_raw_ascii(raw_p, mode=mode), log_txt, dt


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try:
            p.unlink()
        except OSError:
            pass


def interp_xy(xs, ys, xt, log_x=True):
    if xt <= xs[0]:
        return ys[0]
    if xt >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            if log_x and x0 > 0 and x1 > 0:
                t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0))
            else:
                t = (xt - x0) / (x1 - x0) if x1 != x0 else 0.0
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(freqs, mags):
    m1k = interp_xy(freqs, mags, 1e3, log_x=True)
    av1k = 20.0 * math.log10(max(m1k, 1e-30))
    m10m = interp_xy(freqs, mags, 10e6, log_x=True)
    err10m = 20.0 * math.log10(max(m10m, 1e-30)) - av1k
    hi1 = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 30e6]
    hi2 = [m for f, m in zip(freqs, mags) if 30e6 <= f <= 300e6]
    pk_mid = (20.0 * math.log10(max(max(hi1), 1e-30)) - av1k) if hi1 else float("nan")
    pk_hf = (20.0 * math.log10(max(max(hi2), 1e-30)) - av1k) if hi2 else float("nan")
    thr = m1k / math.sqrt(2.0)
    f_hi = freqs[-1]
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            break
    return {
        "av1k_db": round(av1k, 4),
        "f_hi_mhz": round(f_hi / 1e6, 3),
        "err10m_db": round(err10m, 3),
        "pk_100k_30m_db": round(pk_mid, 3),
        "pk_30m_300m_db": round(pk_hf, 3),
    }


def unwrap_deg(phases_deg):
    if not phases_deg:
        return []
    out = [phases_deg[0]]
    for p in phases_deg[1:]:
        d = p - out[-1]
        while d > 180.0:
            d -= 360.0
        while d < -180.0:
            d += 360.0
        out.append(out[-1] + d)
    return out


def run_tian(tag, *, c2_val, c55_val="10pF", c10_val=None, c5_val="3pF", corner=None):
    nl_v = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        c10_val=c10_val,
        c5_val=c5_val,
        corner=corner,
        v2_line="V2 VIN 0 0",
        tian_mode="V",
        save_nodes=["V(OUT1)", "V(U5_OUT)", "I(Vi)"],
        analysis_lines=".ac dec 80 100 300Meg",
    )
    nl_i = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        c10_val=c10_val,
        c5_val=c5_val,
        corner=corner,
        v2_line="V2 VIN 0 0",
        tian_mode="I",
        save_nodes=["V(OUT1)", "I(Vi)"],
        analysis_lines=".ac dec 80 100 300Meg",
    )
    dv, logv, dtv = run_ltspice(f"{tag}_tianV", nl_v, mode="complex")
    if dv is None:
        return {"error": f"tianV failed: {logv}"}
    di, logi, dti = run_ltspice(f"{tag}_tianI", nl_i, mode="complex")
    if di is None:
        return {"error": f"tianI failed: {logi}"}

    freqs = dv["frequency"]
    v1_arr = dv["v(out1)"]
    vy1_arr = dv["v(u5_out)"]
    i1_arr = dv["i(vi)"]
    v2_arr = di["v(out1)"]
    i2_arr = di["i(vi)"]

    t_vals = []
    mag_db = []
    raw_ph_deg = []
    for v1, i1, v2, i2 in zip(v1_arr, i1_arr, v2_arr, i2_arr):
        s = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -s / (1.0 + s) if abs(1.0 + s) > 1e-30 else complex(1e30, 0.0)
        t_vals.append(t)
        mag_db.append(20.0 * math.log10(max(abs(t), 1e-30)))
        raw_ph_deg.append(math.degrees(cmath.phase(t)))

    ph_unw = unwrap_deg(raw_ph_deg)
    # Shift unwrapped phase so 1 kHz sits in [-180, +180)
    idx_1k = min(range(len(freqs)), key=lambda k: abs(freqs[k] - 1e3))
    while ph_unw[idx_1k] >= 180.0:
        ph_unw = [p - 360.0 for p in ph_unw]
    while ph_unw[idx_1k] < -180.0:
        ph_unw = [p + 360.0 for p in ph_unw]

    # Sanity check at 1 kHz
    t_1k_db = mag_db[idx_1k]
    t_1k_ph = ph_unw[idx_1k]
    simple_1k_db = 20.0 * math.log10(max(abs(vy1_arr[idx_1k] / v1_arr[idx_1k]), 1e-30))
    sanity_diff_db = t_1k_db - simple_1k_db

    # Find UGF (0 dB downward crossing above 1 kHz)
    ugf = None
    pm = None
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mag_db[j] >= 0.0 and mag_db[j + 1] < 0.0:
            t_lin = (0.0 - mag_db[j]) / (mag_db[j + 1] - mag_db[j])
            ugf = math.exp(math.log(freqs[j]) + t_lin * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            ph_at_ugf = ph_unw[j] + t_lin * (ph_unw[j + 1] - ph_unw[j])
            pm = 180.0 + ph_at_ugf
            break

    # Find f_180 (phase crossing -180 deg downward above 10 kHz)
    f_180 = None
    gm = None
    for j in range(len(freqs) - 1):
        if freqs[j] >= 10e3 and ph_unw[j] >= -180.0 and ph_unw[j + 1] < -180.0:
            t_lin = (-180.0 - ph_unw[j]) / (ph_unw[j + 1] - ph_unw[j])
            f_180 = math.exp(math.log(freqs[j]) + t_lin * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            mag_at_180 = mag_db[j] + t_lin * (mag_db[j + 1] - mag_db[j])
            gm = -mag_at_180
            break

    return {
        "t_1k_db": round(t_1k_db, 2),
        "simple_1k_db": round(simple_1k_db, 2),
        "sanity_diff_db": round(sanity_diff_db, 3),
        "t_1k_ph_deg": round(t_1k_ph, 2),
        "ugf_mhz": round(ugf / 1e6, 3) if ugf else None,
        "pm_deg": round(pm, 2) if pm is not None else None,
        "f_180_mhz": round(f_180 / 1e6, 3) if f_180 else None,
        "gm_db": round(gm, 2) if gm is not None else None,
        "min_pm_deg_gt0db": round(
            min((180.0 + p for m, p in zip(mag_db, ph_unw) if m >= 0.0), default=float("nan")), 2
        ),
        "dt_s": round(dtv + dti, 2),
    }


def step_metrics(ts, vs):
    v0 = sum(v for t, v in zip(ts, vs) if t <= 90e-9) / max(1, sum(1 for t in ts if t <= 90e-9))
    vf_vals = [v for t, v in zip(ts, vs) if 0.90e-6 <= t <= 1.05e-6]
    vf = sum(vf_vals) / len(vf_vals)
    dv = vf - v0
    if abs(dv) < 1e-12:
        return {"v0_mv": 0.0, "vf_mv": 0.0, "os_pct": 0.0, "tr_ns": 0.0, "tail_mv": 0.0}
    sgn = 1.0 if dv > 0 else -1.0
    v_peak = max(sgn * (v - v0) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)
    os_pct = (v_peak / abs(dv) - 1.0) * 100.0
    t10 = t90 = None
    for j in range(len(ts) - 1):
        if ts[j] < 95e-9:
            continue
        r0 = (vs[j] - v0) / dv
        r1 = (vs[j + 1] - v0) / dv
        if t10 is None and r0 <= 0.1 <= r1:
            t10 = ts[j] + (0.1 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
        if t90 is None and r0 <= 0.9 <= r1:
            t90 = ts[j] + (0.9 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
            break
    tr_ns = (t90 - t10) * 1e9 if (t10 is not None and t90 is not None) else float("nan")
    tail_mv = max(abs(v - vf) for v in vf_vals) * 1e3
    return {
        "v0_mv": round(v0 * 1e3, 4),
        "vf_mv": round(vf * 1e3, 4),
        "os_pct": round(os_pct, 2),
        "tr_ns": round(tr_ns, 2),
        "tail_mv": round(tail_mv, 5),
    }


def run_step(tag, *, c2_val, c55_val="10pF", c10_val=None, c5_val="3pF"):
    nl = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        c10_val=c10_val,
        c5_val=c5_val,
        rs=50.0,
        v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)",
        save_nodes=["V(OUT1)", "V(OUT_10M)"],
        analysis_lines=".tran 0 1.2u 0 1n",
    )
    d, log, dt = run_ltspice(f"{tag}_step", nl, mode="real")
    if d is None:
        return {"error": log}
    return {
        "OUT1": step_metrics(d["time"], d["v(out1)"]),
        "OUT_10M": step_metrics(d["time"], d["v(out_10m)"]),
        "dt_s": round(dt, 2),
    }


def run_ac(tag, *, c2_val, c55_val="10pF", c10_val=None, c5_val="3pF", rs=0.0, corner=None):
    nl = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        c10_val=c10_val,
        c5_val=c5_val,
        rs=rs,
        corner=corner,
        save_nodes=["V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
        analysis_lines=".ac dec 100 1 300Meg",
    )
    d, log, dt = run_ltspice(f"{tag}_ac", nl, mode="mag")
    if d is None:
        return {"error": log}
    freqs = d["frequency"]
    return {
        "OUT1": ac_metrics(freqs, d["v(out1)"]),
        "OUT_10M": ac_metrics(freqs, d["v(out_10m)"]),
        "OUT_100K_av1k_db": ac_metrics(freqs, d["v(out_100k)"])["av1k_db"],
        "OUT_100K_f_hi_khz": round(ac_metrics(freqs, d["v(out_100k)"])["f_hi_mhz"] * 1e3, 2),
        "OUT_1M_av1k_db": ac_metrics(freqs, d["v(out_1m)"])["av1k_db"],
        "OUT_1M_f_hi_mhz": ac_metrics(freqs, d["v(out_1m)"])["f_hi_mhz"],
        "dt_s": round(dt, 2),
    }


def run_corner_op(tag, *, c2_val, c55_val="10pF", corner):
    nl = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        corner=corner,
        v2_line="V2 VIN 0 0",
        analysis_lines=".op",
    )
    d, log, dt = run_ltspice(f"{tag}_op", nl, mode="real")
    if d is None:
        return {"error": log}
    g = lambda k: d[k.lower()][0] if k.lower() in d else float("nan")
    return {
        "6V_JFET": round(g("v(6v_jfet)"), 4),
        "VO1-": round(g("v(vo1-)"), 4),
        "N016": round(g("v(n016)"), 4),
        "N010_VG": round(g("v(n010)"), 4),
        "N011_S_JF1": round(g("v(n011)"), 4),
        "N015_S_U2": round(g("v(n015)"), 4),
        "OUT1_mv": round(g("v(out1)") * 1e3, 2),
        "U5_CM_margin": round(4.0 - g("v(vo1-)"), 4),
        "U1_CM_margin": round(g("v(n016)") - (-4.0), 4),
        "Vds_U2": round(g("v(n011)") - g("v(n015)"), 4),
        "Vds_JF1": round(g("v(vo1-)") - g("v(n011)"), 4),
        "I_R6_mA": round((g("v(6v_jfet)") - g("v(vo1-)")) / 1.3, 3),
        "dt_s": round(dt, 2),
    }


def run_noise(tag, *, c2_val, c55_val="10pF", jfe_ds_kf=False):
    res = {}
    for node in ("OUT_100K", "OUT_10M"):
        nl = build_netlist(
            c2_val=c2_val,
            c55_val=c55_val,
            jfe_ds_kf=jfe_ds_kf,
            rs=0.0,
            v2_line="V2 VIN 0 AC 1",
            analysis_lines=f".noise V({node}) V2 dec 30 1 20Meg",
        )
        d, log, dt = run_ltspice(f"{tag}_noise_{node}", nl, mode="real")
        if d is None:
            res[node] = {"error": log}
            continue
        fs = d["frequency"]
        vn = d["v(inoise)"]
        res[node] = {
            f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz"): round(
                interp_xy(fs, vn, f, log_x=True) * 1e9, 3
            )
            for f in NOISE_FREQS
        }
    return res


def run_psrr(tag, *, c2_val, c55_val="10pF"):
    # Reference passband gains
    ac0 = run_ac(f"{tag}_psrr_ref", c2_val=c2_val, c55_val=c55_val, rs=0.0)
    av_100k = 10.0 ** (ac0["OUT_100K_av1k_db"] / 20.0)
    av_10m = 10.0 ** (ac0["OUT_10M"]["av1k_db"] / 20.0)
    rails = {
        "+6V_FE": {"v3_line": "V3 6V_FE 0 6V AC 1"},
        "-6V_FE": {"v4_line": "V4 -6V_FE 0 -6V AC 1"},
        "+5V_POST": {"v5_line": "V5 5V_POST 0 5V AC 1"},
        "-5V_POST": {"v6_line": "V6 -5V_POST 0 -5V AC 1"},
    }
    res = {}
    for name, kw in rails.items():
        nl = build_netlist(
            c2_val=c2_val,
            c55_val=c55_val,
            v2_line="V2 VIN 0 0",
            save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
            analysis_lines=".ac dec 40 10 20Meg",
            **kw,
        )
        d, log, dt = run_ltspice(f"{tag}_psrr_{name.replace('+','p').replace('-','m')}", nl, mode="mag")
        if d is None:
            res[name] = {"error": log}
            continue
        fs = d["frequency"]
        row = {"OUT_100K": {}, "OUT_10M": {}}
        for f in PSRR_FREQS:
            lbl = f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")
            m100 = interp_xy(fs, d["v(out_100k)"], f, log_x=True)
            m10m = interp_xy(fs, d["v(out_10m)"], f, log_x=True)
            row["OUT_100K"][lbl] = round(20.0 * math.log10(max(av_100k / max(m100, 1e-30), 1e-30)), 1)
            row["OUT_10M"][lbl] = round(20.0 * math.log10(max(av_10m / max(m10m, 1e-30), 1e-30)), 1)
        res[name] = row
    return res


def run_large_signal(tag, *, c2_val, c55_val="10pF"):
    nl_sw = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        rs=50.0,
        v2_line="V2 VIN 0 SINE(0 3.5m 10k)",
        save_nodes=["V(OUT1)", "V(OUT_10M)", "V(VSUM)"],
        analysis_lines=".tran 0 300u 0 0.5u",
    )
    dsw, logsw, _ = run_ltspice(f"{tag}_swing", nl_sw, mode="real")
    swing = {}
    if dsw is None:
        swing = {"error": logsw}
    else:
        ts = dsw["time"]
        o10m = [v for t, v in zip(ts, dsw["v(out_10m)"]) if t >= 100e-6]
        o1 = [v for t, v in zip(ts, dsw["v(out1)"]) if t >= 100e-6]
        swing = {
            "OUT1_min_V": round(min(o1), 4),
            "OUT1_max_V": round(max(o1), 4),
            "OUT_10M_min_V": round(min(o10m), 4),
            "OUT_10M_max_V": round(max(o10m), 4),
        }

    nl_ol = build_netlist(
        c2_val=c2_val,
        c55_val=c55_val,
        rs=50.0,
        v2_line="V2 VIN 0 SINE(0 1 10k)",
        save_nodes=["V(OUT1)", "V(VSUM)", "V(OUT_10M)"],
        analysis_lines=".tran 0 250u 0 0.5u",
    )
    dol, logol, _ = run_ltspice(f"{tag}_ol1v", nl_ol, mode="real")
    ol = {}
    if dol is None:
        ol = {"error": logol}
    else:
        ol = {
            "VSUM_min_V": round(min(dol["v(vsum)"]), 3),
            "VSUM_max_V": round(max(dol["v(vsum)"]), 3),
            "OUT1_min_V": round(min(dol["v(out1)"]), 3),
            "OUT1_max_V": round(max(dol["v(out1)"]), 3),
            "OUT_10M_min_V": round(min(dol["v(out_10m)"]), 3),
            "OUT_10M_max_V": round(max(dol["v(out_10m)"]), 3),
        }
    return {"Swing_3p5mVpk": swing, "OL_1Vpk": ol}


def main():
    t_start = time.monotonic()
    summary = {"v10_ref": None, "grid2d": {}, "stress": {}, "chosen": None, "selection_tier": None, "signoff": {}}

    # Reference baseline (v10_ref: C2=6pF, C55=10pF, C10=2pF, with C2_2R2_S1M_BAV199)
    print("=== V10 REF (C2=6pF, C55=10pF, C10=2pF) ===", flush=True)
    ref_ac0 = run_ac("ref_rs0", c2_val="6pF", c55_val="10pF", c10_val="2pF", rs=0.0)
    ref_ac50 = run_ac("ref_rs50", c2_val="6pF", c55_val="10pF", c10_val="2pF", rs=50.0)
    ref_tian = run_tian("ref", c2_val="6pF", c55_val="10pF", c10_val="2pF")
    ref_step = run_step("ref", c2_val="6pF", c55_val="10pF", c10_val="2pF")
    summary["v10_ref"] = {"c2": "6pF", "c55": "10pF", "c10": "2pF", "ac_rs0": ref_ac0, "ac_rs50": ref_ac50, "tian": ref_tian, "step": ref_step}
    ro10 = ref_ac50["OUT_10M"]
    print(
        f"  v10_ref: f_hi={ro10['f_hi_mhz']}MHz err10M={ro10['err10m_db']}dB pkMid={ro10['pk_100k_30m_db']}dB "
        f"pkHF={ro10['pk_30m_300m_db']}dB | UGF={ref_tian['ugf_mhz']}MHz PM={ref_tian['pm_deg']}° GM={ref_tian['gm_db']}dB | "
        f"OS={ref_step['OUT_10M']['os_pct']}% tr={ref_step['OUT_10M']['tr_ns']}ns",
        flush=True,
    )

    # 2D Grid: C2=C14 in {2.7, 3.0, 3.3, 3.6, 3.9 pF} x C55=C56 in {10, 12, 15, 18 pF} (C10/C16 removed)
    c2_list = ["2.7pF", "3.0pF", "3.3pF", "3.6pF", "3.9pF"]
    c55_list = ["10pF", "12pF", "15pF", "18pF"]
    print("\n=== 2D CO-TUNING GRID: (C2/C14 x C55/C56), C10/C16 REMOVED ===", flush=True)
    for c2 in c2_list:
        for c55 in c55_list:
            key = f"C2_{c2}_C55_{c55}".replace(".", "p")
            ac50 = run_ac(f"g_{key}", c2_val=c2, c55_val=c55, rs=50.0)
            tian = run_tian(f"g_{key}", c2_val=c2, c55_val=c55)
            step = run_step(f"g_{key}", c2_val=c2, c55_val=c55)
            summary["grid2d"][f"{c2}__{c55}"] = {"c2": c2, "c55": c55, "ac_rs50": ac50, "tian": tian, "step": step}
            o10 = ac50.get("OUT_10M", {})
            print(
                f"  C2={c2:5s} C55={c55:4s}: f_hi={o10.get('f_hi_mhz')}MHz err10M={o10.get('err10m_db')}dB "
                f"pkMid={o10.get('pk_100k_30m_db')}dB pkHF={o10.get('pk_30m_300m_db')}dB | "
                f"UGF={tian.get('ugf_mhz')}MHz PM={tian.get('pm_deg')}° GM={tian.get('gm_db')}dB | "
                f"OS={step.get('OUT_10M',{}).get('os_pct')}% tr={step.get('OUT_10M',{}).get('tr_ns')}ns",
                flush=True,
            )

    # Identify top 3 Pareto candidates for stress matrix
    def nom_strict_ok(rec):
        o10 = rec["ac_rs50"]["OUT_10M"]
        t = rec["tian"]
        st = rec["step"]["OUT_10M"]
        gm_ok = (t.get("gm_db") is None) or (t["gm_db"] >= 12.0)
        return (
            o10["f_hi_mhz"] >= 12.0
            and -1.0 <= o10["err10m_db"] <= 0.3
            and o10["pk_100k_30m_db"] <= 0.3
            and o10["pk_30m_300m_db"] <= -15.0
            and t.get("pm_deg") is not None and t["pm_deg"] >= 50.0
            and gm_ok
            and st["os_pct"] <= 10.0
        )

    def nom_fallback_ok(rec):
        o10 = rec["ac_rs50"]["OUT_10M"]
        t = rec["tian"]
        st = rec["step"]["OUT_10M"]
        gm_ok = (t.get("gm_db") is None) or (t["gm_db"] >= 10.0)
        return (
            o10["f_hi_mhz"] >= 11.5
            and o10["pk_100k_30m_db"] <= 0.2
            and o10["pk_30m_300m_db"] <= -15.0
            and t.get("pm_deg") is not None and t["pm_deg"] >= 49.0
            and gm_ok
            and st["os_pct"] <= 8.0
        )

    strict_pool = [k for k, v in summary["grid2d"].items() if nom_strict_ok(v)]
    fallback_pool = [k for k, v in summary["grid2d"].items() if nom_fallback_ok(v)]
    print(f"\nStrict nominal pool ({len(strict_pool)}): {strict_pool}", flush=True)
    print(f"Fallback nominal pool ({len(fallback_pool)}): {fallback_pool}", flush=True)

    def pareto_score(k):
        v = summary["grid2d"][k]
        o10 = v["ac_rs50"]["OUT_10M"]
        pm = v["tian"].get("pm_deg") or 0.0
        os_p = v["step"]["OUT_10M"]["os_pct"]
        # Favor high PM, f_hi >= 12, small |err10M|
        return (pm, o10["f_hi_mhz"] >= 12.0, -abs(o10["err10m_db"]), -os_p)

    # Pick up to 4 candidates to stress-test (prioritizing strict pool, then fallback pool, then top overall with f_hi >= 11.5)
    stress_pool = []
    for k in sorted(strict_pool, key=pareto_score, reverse=True):
        if k not in stress_pool and len(stress_pool) < 4:
            stress_pool.append(k)
    if len(stress_pool) < 3:
        for k in sorted(fallback_pool, key=pareto_score, reverse=True):
            if k not in stress_pool and len(stress_pool) < 3:
                stress_pool.append(k)
    if len(stress_pool) < 3:
        other = sorted(
            [k for k, v in summary["grid2d"].items() if v["ac_rs50"]["OUT_10M"]["f_hi_mhz"] >= 11.5],
            key=pareto_score,
            reverse=True,
        )
        for k in other:
            if k not in stress_pool and len(stress_pool) < 3:
                stress_pool.append(k)

    print(f"\n=== STRESS MATRIX ON TOP CANDIDATES: {stress_pool} ===", flush=True)
    stress_cases = [
        ("C10_0p2pF", "0.2pF", "3pF"),
        ("C10_0p5pF", "0.5pF", "3pF"),
        ("C5_1pF", None, "1pF"),
        ("C5_5pF", None, "5pF"),
        ("C10_0p2_C5_1pF", "0.2pF", "1pF"),
    ]
    for k in stress_pool:
        c2, c55 = k.split("__")
        tagk = k.replace("__", "_").replace(".", "p")
        summary["stress"][k] = {}
        for cname, c10, c5 in stress_cases:
            ac50 = run_ac(f"st_{tagk}_{cname}", c2_val=c2, c55_val=c55, c10_val=c10, c5_val=c5, rs=50.0)
            tian = run_tian(f"st_{tagk}_{cname}", c2_val=c2, c55_val=c55, c10_val=c10, c5_val=c5)
            summary["stress"][k][cname] = {"ac_rs50": ac50, "tian": tian}
            o10 = ac50.get("OUT_10M", {})
            print(
                f"  {k:14s} {cname:14s}: f_hi={o10.get('f_hi_mhz')}MHz err10M={o10.get('err10m_db')}dB "
                f"pkMid={o10.get('pk_100k_30m_db')}dB pkHF={o10.get('pk_30m_300m_db')}dB | "
                f"UGF={tian.get('ugf_mhz')}MHz PM={tian.get('pm_deg')}° GM={tian.get('gm_db')}dB",
                flush=True,
            )

    def stress_ok(k):
        st = summary["stress"][k]
        for ck in ("C10_0p2pF", "C5_1pF", "C5_5pF", "C10_0p2_C5_1pF"):
            o10 = st[ck]["ac_rs50"]["OUT_10M"]
            t = st[ck]["tian"]
            if t.get("pm_deg") is None or t["pm_deg"] < 46.0:
                return False
            if o10["pk_100k_30m_db"] > 0.8 or o10["pk_30m_300m_db"] > -15.0:
                return False
        o10_05 = st["C10_0p5pF"]["ac_rs50"]["OUT_10M"]
        t_05 = st["C10_0p5pF"]["tian"]
        if t_05.get("pm_deg") is None or t_05["pm_deg"] < 42.0 or o10_05["pk_100k_30m_db"] > 1.5:
            return False
        return True

    def min_pm_excl_0p5(k):
        pms = [summary["grid2d"][k]["tian"].get("pm_deg") or 0.0]
        for ck in ("C10_0p2pF", "C5_1pF", "C5_5pF", "C10_0p2_C5_1pF"):
            pms.append(summary["stress"][k][ck]["tian"].get("pm_deg") or 0.0)
        return min(pms)

    tier1 = [k for k in stress_pool if k in strict_pool and stress_ok(k)]
    tier2 = [k for k in stress_pool if k in fallback_pool and stress_ok(k)]
    tier3 = [k for k in stress_pool if k in fallback_pool]
    if tier1:
        tier1.sort(key=lambda k: (min_pm_excl_0p5(k), -0.8 <= summary["grid2d"][k]["ac_rs50"]["OUT_10M"]["err10m_db"] <= 0.2), reverse=True)
        chosen_key = tier1[0]
        tier = "STRICT_PASS"
    elif tier2:
        tier2.sort(key=lambda k: min_pm_excl_0p5(k), reverse=True)
        chosen_key = tier2[0]
        tier = "FALLBACK_STRESS_PASS"
    elif tier3:
        tier3.sort(key=lambda k: min_pm_excl_0p5(k), reverse=True)
        chosen_key = tier3[0]
        tier = "FALLBACK_NOM_PASS"
    else:
        chosen_key = stress_pool[0]
        tier = "BEST_EFFORT"

    chosen_c2, chosen_c55 = chosen_key.split("__")
    summary["chosen"] = {"c2": chosen_c2, "c55": chosen_c55, "key": chosen_key}
    summary["selection_tier"] = tier
    print(f"\n>>> CHOSEN WINNER ({tier}): C2/C14={chosen_c2}, C55/C56={chosen_c55}, minPM(excl 0.5pF)={min_pm_excl_0p5(chosen_key):.2f}°", flush=True)

    # Full Sign-off Regression on Chosen Winner
    print(f"\n=== FULL SIGNOFF ON C2/C14={chosen_c2}, C55/C56={chosen_c55} ===", flush=True)
    ac_rs0 = run_ac("so_rs0", c2_val=chosen_c2, c55_val=chosen_c55, rs=0.0)
    ac_rs50 = run_ac("so_rs50", c2_val=chosen_c2, c55_val=chosen_c55, rs=50.0)
    step_so = run_step("so_step", c2_val=chosen_c2, c55_val=chosen_c55)
    corners = {}
    for cn in ("NOM", "M1", "M2", "M3"):
        c_arg = None if cn == "NOM" else cn
        op = run_corner_op(f"so_{cn}", c2_val=chosen_c2, c55_val=chosen_c55, corner=c_arg)
        ac = run_ac(f"so_{cn}", c2_val=chosen_c2, c55_val=chosen_c55, rs=50.0, corner=c_arg)
        ti = run_tian(f"so_{cn}", c2_val=chosen_c2, c55_val=chosen_c55, corner=c_arg)
        corners[cn] = {"op": op, "ac_rs50": ac, "tian": ti}
        o10 = ac.get("OUT_10M", {})
        print(
            f"  Corner {cn}: Vds_U2={op.get('Vds_U2')}V Vds_JF1={op.get('Vds_JF1')}V "
            f"U5_CM={op.get('U5_CM_margin')}V U1_CM={op.get('U1_CM_margin')}V | "
            f"OUT_10M f_hi={o10.get('f_hi_mhz')}MHz err10M={o10.get('err10m_db')}dB "
            f"pkMid={o10.get('pk_100k_30m_db')}dB pkHF={o10.get('pk_30m_300m_db')}dB | "
            f"PM={ti.get('pm_deg')}° GM={ti.get('gm_db')}dB",
            flush=True,
        )

    noise_model = run_noise("so_kf_model", c2_val=chosen_c2, c55_val=chosen_c55, jfe_ds_kf=False)
    noise_ds = run_noise("so_kf_ds", c2_val=chosen_c2, c55_val=chosen_c55, jfe_ds_kf=True)
    psrr = run_psrr("so", c2_val=chosen_c2, c55_val=chosen_c55)
    ls = run_large_signal("so", c2_val=chosen_c2, c55_val=chosen_c55)

    summary["signoff"] = {
        "ac_rs0": ac_rs0,
        "ac_rs50": ac_rs50,
        "step": step_so,
        "corners": corners,
        "noise_model_kf": noise_model,
        "noise_ds_kf": noise_ds,
        "psrr": psrr,
        "large_signal": ls,
    }
    summary["elapsed_s"] = round(time.monotonic() - t_start, 2)

    SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nAC Rs=0: {ac_rs0}")
    print(f"AC Rs=50: {ac_rs50}")
    print(f"Step: {step_so}")
    print(f"Noise (model KF=0.04e-18): {noise_model}")
    print(f"Noise (DS KF=2.6e-18):     {noise_ds}")
    print(f"PSRR: {psrr}")
    print(f"Large signal: {ls}")
    print(f"Saved summary to {SUMMARY_JSON} in {summary['elapsed_s']} s")

    cleanup_tmp()


if __name__ == "__main__":
    main()
