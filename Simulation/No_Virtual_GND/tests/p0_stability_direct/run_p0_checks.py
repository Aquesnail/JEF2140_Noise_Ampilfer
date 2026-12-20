"""P0 remaining checks on v12 main deck (New_3Branch_100k_1M_10M.cir):
- S1: High I_DSS/gm (25mA) + 0C cold + C2 tol (-0.25pF) + C10=0.2pF + shallow MMBFJ309 (-1.0V)
- S2: Input open-circuit (Rs=inf) & open-coax (100pF) Tian stability + impulse ringdown
- S3: Secondary closed-loops (U1+U4 tail loop & U_BUF unity buffer with 0/5/15pF load)
- Direct: D0 unsafe bypass vs D1 bypass Cin only vs D2 PTC (4.7R) under 12V DC plug-in
"""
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
REPORT_MD = THIS_DIR / "P0_CHECKS_RESULTS.md"

TIMEOUT_S = 120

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

JFEX140_HIGM_SUBCKT = [
    ".SUBCKT JFEx140_HIGM D G S VCH VCL",
    ".model DJFEx140_HIGM D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_HIGM NJF (BETA=26.3m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_HIGM",
    "D_D1         G D   DJFEx140_HIGM",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_HIGM",
]

MMBFJ309_SHALLOW_MODEL = [
    ".model MMBFJ309_SHALLOW NJF(Beta=10.0m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-1.0",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
]


def load_v12_base():
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(rf".lib ..\..\..\models\{nm}")
        elif l.startswith(".loadbias "):
            out.append(rf".loadbias ..\..\{BIAS_FILE.name}")
        elif l.startswith(".meas AC ") or l.startswith(".ac ") or l.strip() == ".end":
            continue
        else:
            out.append(l)
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
    ])
    return out


def build_netlist(
    *,
    rs=0.0,
    open_input=None,  # None | "open" | "coax100p"
    v2_line="V2 VIN 0 AC 1",
    higm=False,
    shallow_j309=False,
    temp_c=27.0,
    c2_val=None,
    c10_val=None,
    tian_loop=None,  # None | ("U5", "V"|"I") | ("U1", "V"|"I") | ("UBUF", "V"|"I")
    tail_damp=False,
    c_buf_par=None,
    extra_lines=None,
    save_nodes=None,
    analysis_lines,
):
    out = []
    for l in load_v12_base():
        nl = l
        if nl.startswith("V2 VIN 0 "):
            if open_input is not None:
                nl = "R_open_vin VIN 0 100Meg"
            else:
                nl = v2_line
        elif rs > 0.0 and open_input is None and nl.startswith("R_lim_in VIN VIN_LIM "):
            nl = "R_lim_in VIN_SRC VIN_LIM 2.2R"
        elif c2_val is not None and nl.startswith("C2 VO1- OUT1 "):
            nl = f"C2 VO1- OUT1 {c2_val}"
        elif c2_val is not None and nl.startswith("C14 VO2- OUT2 "):
            nl = f"C14 VO2- OUT2 {c2_val}"
        elif higm and re.match(r"^X§U[2367]\s+", nl):
            nl = nl.replace("JFEx140", "JFEx140_HIGM")
        elif shallow_j309 and re.match(r"^JF[1234]\s+", nl):
            nl = nl.replace("MMBFJ309", "MMBFJ309_SHALLOW")
        elif tail_damp and nl.startswith("R8 N019 N018 "):
            nl = "R8 N019 N018 47R"

        if tian_loop:
            loop_name, _ = tian_loop
            if loop_name == "U5" and nl.startswith("X§U5 VO1+ VO1- 6V_FE -6V_FE OUT1 OPA161x"):
                nl = "X§U5 VO1+ VO1- 6V_FE -6V_FE U5_DRV OPA161x"
            elif loop_name == "U1" and nl.startswith("X§U1 N016 N017 6V_FE -6V_FE N018 OPA161x"):
                nl = "X§U1 N016 N017 6V_FE -6V_FE U1_DRV OPA161x"
            elif loop_name == "UBUF" and nl.startswith("X§U_BUF VSUM_BUF BUF_OUT 5V_POST -5V_POST BUF_OUT OPA161x"):
                nl = "X§U_BUF VSUM_BUF BUF_OUT 5V_POST -5V_POST UBUF_DRV OPA161x"
        out.append(nl)

    if open_input == "coax100p":
        out.append("C_open_coax VIN 0 100pF")
    if rs > 0.0 and open_input is None:
        out.append(f"Rs_ext VIN VIN_SRC {rs}")
    if c10_val is not None:
        out.extend([f"C10 VO1+ OUT1 {c10_val}", f"C16 VO2+ OUT2 {c10_val}"])
    if higm:
        out.extend(JFEX140_HIGM_SUBCKT)
    if shallow_j309:
        out.extend(MMBFJ309_SHALLOW_MODEL)
    if tail_damp:
        out.append("C_u1_comp N018 N017 100pF")
    if c_buf_par:
        out.append(f"C_buf_par BUF_OUT 0 {c_buf_par}")
    if temp_c != 27.0:
        out.append(f".temp {temp_c}")

    if tian_loop:
        loop_name, mode = tian_loop
        drv, rcv = {"U5": ("U5_DRV", "OUT1"), "U1": ("U1_DRV", "N018"), "UBUF": ("UBUF_DRV", "BUF_OUT")}[loop_name]
        if mode == "V":
            out.extend([f"Vi {drv} {rcv} AC 1", f"Ii 0 {rcv} 0"])
        else:
            out.extend([f"Vi {drv} {rcv} 0", f"Ii 0 {rcv} AC 1"])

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


def run_ltspice(tag, netlist, mode="mag"):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True, timeout=TIMEOUT_S)
    dt = time.monotonic() - t0
    raw_p, log_p = cir.with_suffix(".raw"), cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
        return None, f"rc={r.returncode} err={log_txt[-300:]}", dt
    return parse_raw_ascii(raw_p, mode=mode), None, dt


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
    f_hi = freqs[-1]
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            break
    return {"f_hi_mhz": round(f_hi / 1e6, 3), "err10m_db": round(err10m, 3), "pk_mid_db": round(pk_mid, 3), "pk_hf_db": round(pk_hf, 2)}


def unwrap_deg(ph):
    out = [ph[0]]
    for p in ph[1:]:
        d = p - out[-1]
        while d > 180.0: d -= 360.0
        while d < -180.0: d += 360.0
        out.append(out[-1] + d)
    return out


def run_tian(tag, loop_name="U5", **kw):
    drv, rcv = {"U5": ("U5_DRV", "OUT1"), "U1": ("U1_DRV", "N018"), "UBUF": ("UBUF_DRV", "BUF_OUT")}[loop_name]
    dv, ev, _ = run_ltspice(f"{tag}_tV", build_netlist(tian_loop=(loop_name, "V"), v2_line="V2 VIN 0 0", save_nodes=[f"V({rcv})", f"V({drv})", "I(Vi)"], analysis_lines=".ac dec 80 100 300Meg", **kw), mode="complex")
    if dv is None: return {"error": ev}
    di, ei, _ = run_ltspice(f"{tag}_tI", build_netlist(tian_loop=(loop_name, "I"), v2_line="V2 VIN 0 0", save_nodes=[f"V({rcv})", "I(Vi)"], analysis_lines=".ac dec 80 100 300Meg", **kw), mode="complex")
    if di is None: return {"error": ei}
    freqs = dv["frequency"]
    v1a, vy1a, i1a = dv[f"v({rcv.lower()})"], dv[f"v({drv.lower()})"], dv["i(vi)"]
    v2a, i2a = di[f"v({rcv.lower()})"], di["i(vi)"]
    mag_db, raw_ph = [], []
    for v1, i1, v2, i2 in zip(v1a, i1a, v2a, i2a):
        s = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -s / (1.0 + s) if abs(1.0 + s) > 1e-30 else complex(1e30, 0.0)
        mag_db.append(20.0 * math.log10(max(abs(t), 1e-30)))
        raw_ph.append(math.degrees(cmath.phase(t)))
    ph_unw = unwrap_deg(raw_ph)
    idx_1k = min(range(len(freqs)), key=lambda k: abs(freqs[k] - 1e3))
    while ph_unw[idx_1k] >= 180.0: ph_unw = [p - 360.0 for p in ph_unw]
    while ph_unw[idx_1k] < -180.0: ph_unw = [p + 360.0 for p in ph_unw]
    simple_1k = 20.0 * math.log10(max(abs(vy1a[idx_1k] / v1a[idx_1k]), 1e-30))
    ugf = pm = f_180 = gm = None
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mag_db[j] >= 0.0 and mag_db[j + 1] < 0.0:
            tl = -mag_db[j] / (mag_db[j + 1] - mag_db[j])
            ugf = math.exp(math.log(freqs[j]) + tl * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            pm = 180.0 + ph_unw[j] + tl * (ph_unw[j + 1] - ph_unw[j])
            break
    for j in range(len(freqs) - 1):
        if freqs[j] >= 10e3 and ph_unw[j] >= -180.0 and ph_unw[j + 1] < -180.0:
            tl = (-180.0 - ph_unw[j]) / (ph_unw[j + 1] - ph_unw[j])
            f_180 = math.exp(math.log(freqs[j]) + tl * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            gm = -(mag_db[j] + tl * (mag_db[j + 1] - mag_db[j]))
            break
    return {
        "t_1k_db": round(mag_db[idx_1k], 2),
        "diff_db": round(mag_db[idx_1k] - simple_1k, 3),
        "ph_1k": round(ph_unw[idx_1k], 1),
        "ugf_mhz": round(ugf / 1e6, 3) if ugf else None,
        "pm_deg": round(pm, 2) if pm is not None else None,
        "f180_mhz": round(f_180 / 1e6, 3) if f_180 else None,
        "gm_db": round(gm, 2) if gm is not None else None,
    }


def run_step(tag, **kw):
    d, err, _ = run_ltspice(f"{tag}_st", build_netlist(rs=50.0, v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)", save_nodes=["V(OUT_10M)"], analysis_lines=".tran 0 1.2u 0 1n", **kw), mode="real")
    if d is None: return {"error": err}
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
    return {"os_pct": round((vpk / abs(dv) - 1.0) * 100.0, 2), "tr_ns": round((t90 - t10) * 1e9, 2)}


def run_direct_fault(tag, mode, powered):
    v_ch, v_cl, v_seq = ("5.87", "-6.0", "0.59") if powered else ("0", "0", "0")
    lines = [
        f"* Direct fault: {tag}",
        r".lib ..\..\..\models\BAV199.lib",
        r".lib ..\..\..\models\jfex140.lib",
        "V_in IN_SRC 0 PULSE(0 12 10u 100n 1u 1 2)",
        "Rsrc IN_SRC IN_PORT 0.5",
        ".model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)",
    ]
    if mode == "D0_Unsafe_Bypass":
        lines.extend([
            "R_direct_sw IN_PORT VIN_INT 0.1",
            "R_lim_in IN_PORT IN_LIM 2.2R",
            "R_s1_dum IN_LIM 0 1G",
            "V_s1_sens IN_LIM S1_DUM 0",
            "R_s1_d2 S1_DUM 0 1G",
        ])
    elif mode == "D1_Bypass_Cin_Only":
        lines.extend([
            "R_lim_in IN_PORT IN_LIM 2.2R",
            "R_direct_sw IN_LIM VIN_AC 0.1",
            "Rbias_ac VIN_AC 0 220K",
            "V_s1_sens VIN_AC S1_N 0",
            "D_s1p S1_N 0 S1M",
            "D_s1n 0 S1_N S1M",
            "R_relay VIN_AC VIN_RLY 0.1",
            "R_iso_in VIN_RLY VIN_INT 4.7R",
        ])
    elif mode == "D2_Direct_PTC_4R7":
        lines.extend([
            "R_lim_in IN_PORT IN_LIM 2.2R",
            "R_direct_sw IN_LIM VIN_AC 4.7R",
            "Rbias_ac VIN_AC 0 220K",
            "V_s1_sens VIN_AC S1_N 0",
            "D_s1p S1_N 0 S1M",
            "D_s1n 0 S1_N S1M",
            "R_relay VIN_AC VIN_RLY 0.1",
            "R_iso_in VIN_RLY VIN_INT 4.7R",
        ])
    lines.extend([
        "V_bav_sens VIN_INT BAV_N 0",
        "X§D_prot 0 0 BAV_N BAV199",
        "R12 VIN_INT G1 10R",
        "R22 VIN_INT G2 10R",
        f"V_ch VCH_N 0 {v_ch}",
        f"V_cl VCL_N 0 {v_cl}",
        f"V_seq N_SEQ 0 {v_seq}",
        "R_d1 VCH_N D1 1.3k",
        "R_d2 VCH_N D2 1.3k",
        "R_s1 N_SEQ S1 0.01",
        "R_s2 N_SEQ S2 0.01",
        "X§U2 D1 G1 S1 VCH_N VCL_N JFEx140",
        "X§U6 D2 G2 S2 VCH_N VCL_N JFEx140",
        ".tran 0 5m 0 0.5u",
        ".save V(VIN_INT) I(V_s1_sens) I(V_bav_sens) I(R12) I(R_lim_in)",
        ".end",
    ])
    d, err, _ = run_ltspice(tag, "\n".join(lines) + "\n", mode="real")
    if d is None: return {"error": err}
    i_lim_end = abs(d["i(r_lim_in)"][-1])
    i_s1_end = abs(d["i(v_s1_sens)"][-1])
    v_s1_end = abs(d["v(vin_int)"][-1])  # approx
    return {
        "v_int_pk": round(max(abs(x) for x in d["v(vin_int)"]), 3),
        "i_s1_pk_a": round(max(abs(x) for x in d["i(v_s1_sens)"]), 3),
        "i_bav_pk_a": round(max(abs(x) for x in d["i(v_bav_sens)"]), 3),
        "i_jfe_ma": round(max(abs(x) for x in d["i(r12)"]) * 1e3, 2),
        "p_lim_steady_w": round(i_lim_end * i_lim_end * 2.2, 2),
        "i_s1_steady_a": round(i_s1_end, 3),
    }


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try: p.unlink()
        except OSError: pass


def main():
    t0 = time.monotonic()
    s1_res = {}
    print("=== S1: HIGH gm / 0C / TOLERANCE / SHALLOW J309 ===", flush=True)
    s1_cases = [
        ("NOM_3p9pF",         {}),
        ("H1_HiBeta_25mA",    {"higm": True}),
        ("H2_HiBeta_0C",      {"higm": True, "temp_c": 0.0}),
        ("H3_Worst_C2_3p9",   {"higm": True, "temp_c": 0.0, "c2_val": "3.65pF", "c10_val": "0.2pF"}),
        ("H3_Worst_C2_4p3",   {"higm": True, "temp_c": 0.0, "c2_val": "4.05pF", "c10_val": "0.2pF"}),
        ("H3_Worst_C2_4p7",   {"higm": True, "temp_c": 0.0, "c2_val": "4.45pF", "c10_val": "0.2pF"}),
        ("H4_J309_Shallow",   {"shallow_j309": True}),
    ]
    for nm, kw in s1_cases:
        op_d, op_e, _ = run_ltspice(f"s1op_{nm}", build_netlist(v2_line="V2 VIN 0 0", analysis_lines=".op", **kw), mode="real")
        if op_d:
            g = lambda k: op_d[k.lower()][0]
            op = {"Vds_U2": round(g("v(n011)") - g("v(n015)"), 4), "Vds_JF1": round(g("v(vo1-)") - g("v(n011)"), 4), "U5_CM": round(4.0 - g("v(vo1-)"), 4)}
        else:
            op = {"error": op_e}
        ac_d, ac_e, _ = run_ltspice(f"s1ac_{nm}", build_netlist(rs=50.0, save_nodes=["V(OUT_10M)"], analysis_lines=".ac dec 80 1 300Meg", **kw))
        ac = ac_metrics(ac_d["frequency"], ac_d["v(out_10m)"]) if ac_d else {"error": ac_e}
        ti = run_tian(f"s1_{nm}", "U5", **kw)
        st = run_step(f"s1_{nm}", **kw)
        s1_res[nm] = {"op": op, "ac": ac, "tian": ti, "step": st}
        print(f"  {nm:18s}: op={op} | f_hi={ac.get('f_hi_mhz')}MHz err10M={ac.get('err10m_db')} pkMid={ac.get('pk_mid_db')} | PM={ti.get('pm_deg')}° GM={ti.get('gm_db')} | OS={st.get('os_pct')}%", flush=True)

    print("\n=== S2: OPEN-CIRCUIT (Rs=inf) & OPEN-COAX (100pF) ===", flush=True)
    s2_res = {}
    for nm in ("open", "coax100p"):
        ti = run_tian(f"s2_{nm}", "U5", open_input=nm)
        kd, ke, _ = run_ltspice(f"s2kick_{nm}", build_netlist(open_input=nm, extra_lines=["I_kick 0 VIN_INT PULSE(0 10u 100n 2n 2n 10n 10u)"], save_nodes=["V(OUT1)", "V(OUT2)", "V(OUT_10M)"], analysis_lines=".tran 0 5u 0 1n"), mode="real")
        if kd:
            ts, vo10 = kd["time"], kd["v(out_10m)"]
            v_fin = sum(v for t, v in zip(ts, vo10) if t >= 4.0e-6) / max(1, sum(1 for t in ts if t >= 4.0e-6))
            pk = max(abs(v - v_fin) for v in vo10) * 1e3
            tail = max(abs(v - v_fin) for t, v in zip(ts, vo10) if t >= 4.0e-6) * 1e3
            kick = {"pk_mv": round(pk, 2), "tail_4_5u_mv": round(tail, 4)}
        else:
            kick = {"error": ke}
        s2_res[nm] = {"tian": ti, "kick": kick}
        print(f"  {nm:10s}: Tian={ti} | kick={kick}", flush=True)

    print("\n=== S3: SECONDARY LOOPS (U1+U4 TAIL & U_BUF) ===", flush=True)
    s3_res = {}
    s3_res["U1_orig"] = run_tian("s3_U1_orig", "U1")
    print(f"  U1_orig (R8=10R)          : {s3_res['U1_orig']}", flush=True)
    s3_res["U1_damp"] = run_tian("s3_U1_damp", "U1", tail_damp=True)
    print(f"  U1_damp (R8=47R, C=100pF) : {s3_res['U1_damp']}", flush=True)
    for cp in (None, "5pF", "15pF"):
        lbl = f"UBUF_C{cp or '0pF'}"
        s3_res[lbl] = run_tian(f"s3_{lbl}", "UBUF", c_buf_par=cp)
        print(f"  {lbl:26s}: {s3_res[lbl]}", flush=True)

    print("\n=== PART 2: DIRECT MODE 12V DC FAULT ===", flush=True)
    dir_res = {}
    for mode in ("D0_Unsafe_Bypass", "D1_Bypass_Cin_Only", "D2_Direct_PTC_4R7"):
        for pwr_lbl, pwr in (("PWR", True), ("UNPWR", False)):
            k = f"{mode}_{pwr_lbl}"
            dir_res[k] = run_direct_fault(k, mode, pwr)
            print(f"  {k:26s}: {dir_res[k]}", flush=True)

    elapsed = round(time.monotonic() - t0, 1)
    # Write report
    md = [
        "# P0 剩余两项核查报告（稳定性盲区 + `Direct` 直通保护）",
        "",
        f"> **脚本**：[run_p0_checks.py](run_p0_checks.py)（直接读取 `v12` 主网表 `New_3Branch_100k_1M_10M.cir`，耗时 `{elapsed} s`）",
        "",
        "## 一、S1：`JFE2140` 高 `I_DSS/gm (25 mA)` + `0 °C` 低温 + 容差叠加 + 浅夹断 `MMBFJ309 (-1.0 V)`",
        "",
        "| 工况 | `Vds(U2)` | `Vds(JF1)` | `U5 CM` | `f_hi` (MHz) | `err@10M` (dB) | `pkMid` (dB) | `pkHF` (dB) | `UGF` (MHz) | **`PM` (°)** | `GM` | `OS` (%) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: |",
    ]
    for nm, r in s1_res.items():
        op, ac, ti, st = r["op"], r["ac"], r["tian"], r["step"]
        gm = "无穿越" if ti.get("gm_db") is None else f"{ti['gm_db']:.2f}"
        md.append(f"| `{nm}` | {op.get('Vds_U2')} | {op.get('Vds_JF1')} | +{op.get('U5_CM')} | {ac.get('f_hi_mhz')} | {ac.get('err10m_db')} | {ac.get('pk_mid_db')} | {ac.get('pk_hf_db')} | {ti.get('ugf_mhz')} | **{ti.get('pm_deg')}** | {gm} | {st.get('os_pct')} |")

    md.extend([
        "",
        "## 二、S2：输入端开路（拔线 `Rs = ∞`）与 `1 m` 开路同轴（`100 pF`）稳定性",
        "",
        "| 工况 | `UGF` (MHz) | `PM` (°) | `GM` | `10 µA` 脉冲踢振峰值 (mV) | `4–5 µs` 尾巴 (mV) |",
        "| :--- | ---: | ---: | :--- | ---: | ---: |",
    ])
    for nm, r in s2_res.items():
        ti, k = r["tian"], r["kick"]
        gm = "无穿越" if ti.get("gm_db") is None else f"{ti['gm_db']:.2f}"
        md.append(f"| `{nm}` | {ti.get('ugf_mhz')} | {ti.get('pm_deg')} | {gm} | {k.get('pk_mv')} | {k.get('tail_4_5u_mv')} |")

    md.extend([
        "",
        "## 三、S3：其余闭环 Tian 稳定性（尾电流环 `U1+U4` & 缓冲 `U_BUF`）",
        "",
        "| 环路 / 工况 | `T@1kHz` (dB) | 自检差 (dB) | `UGF` (MHz) | **`PM` (°)** | `GM` (dB) |",
        "| :--- | ---: | ---: | ---: | ---: | :--- |",
    ])
    for nm, ti in s3_res.items():
        gm = "无穿越" if ti.get("gm_db") is None else f"{ti['gm_db']:.2f}"
        md.append(f"| `{nm}` | {ti.get('t_1k_db')} | {ti.get('diff_db')} | {ti.get('ugf_mhz')} | **{ti.get('pm_deg')}** | {gm} |")

    md.extend([
        "",
        "## 四、`Direct` 直通模式误接 `12 V` DC 故障核查",
        "",
        "| 接法 / 状态 | `V_int` 峰 (V) | `I_S1` 峰 (A) | `I_BAV` 峰 (A) | `I_JFE`/管 (mA) | 持续 `P(R_lim_in)` (W) | 持续 `I_S1` (A) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for k, r in dir_res.items():
        md.append(f"| `{k}` | {r.get('v_int_pk')} | {r.get('i_s1_pk_a')} | {r.get('i_bav_pk_a')} | {r.get('i_jfe_ma')} | {r.get('p_lim_steady_w')} | {r.get('i_s1_steady_a')} |")

    REPORT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT_MD} in {elapsed} s")
    cleanup_tmp()


if __name__ == "__main__":
    main()
