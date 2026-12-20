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
    r"C:\Users\16879\.gemini\antigravity\brain\bd26bcb7-bc3e-480f-a815-dad06c8c8bd6\scratch\audit_v12_summary.json"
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


def parse_raw_ascii(raw_p: Path, mode: str = "real"):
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
    is_cplx = mode == "mag"
    for _ in range(npts):
        if i >= len(lines):
            break
        tok0 = lines[i].strip().split()[1]
        data[names[0]].append(float(tok0.split(",")[0] if is_cplx else tok0))
        i += 1
        for v in range(1, nvars):
            tok = lines[i].strip().split()[0]
            if is_cplx:
                rv, iv = tok.split(",")
                data[names[v]].append(math.hypot(float(rv), float(iv)))
            else:
                data[names[v]].append(float(tok))
            i += 1
    return data


def run_ltspice(tag: str, netlist: str, mode: str = "real", timeout_s: int = 120):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    try:
        r = subprocess.run(
            [LTSPICE, "-b", "-ascii", str(cir)],
            cwd=str(THIS_DIR),
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return None, f"TIMEOUT after {timeout_s}s", time.monotonic() - t0
    dt = time.monotonic() - t0
    raw_p = cir.with_suffix(".raw")
    log_p = cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
        return None, f"rc={r.returncode} dt={dt:.2f}s err={log_txt[-450:]}", dt
    return parse_raw_ascii(raw_p, mode=mode), log_txt, dt


def interp_xy(xs, ys, xt, log_x=True):
    if xt <= xs[0]:
        return ys[0]
    if xt >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0)) if (log_x and x0 > 0 and x1 > 0) else (xt - x0) / max(x1 - x0, 1e-30)
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try:
            p.unlink()
        except OSError:
            pass


# ==============================================================================
# PART A: Standalone input clamp blind spots (#2) with 2x 2.2uF (4.51uF total)
# ==============================================================================
def run_surge_case(
    tag: str,
    *,
    v_amp: float,
    t_rise: str,
    run_sw_closed: bool,
    r_iso: float,
    powered_jfe: bool,
    s1m_model: str = ".model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)",
    l_s1: str = None,
    t_stop: str = "5m",
    t_step: str = "0.5u",
):
    r_relay_tot = 0.1 + r_iso
    s1_node = "S1_N"
    extra_s1 = []
    if l_s1:
        extra_s1.append(f"L_s1_pkg S1_N S1_D {l_s1}")
        s1_node = "S1_D"

    if powered_jfe:
        v_ch, v_cl, v_src_eq = "5.87", "-6.0", "0.59"
    else:
        # Unpowered LNA: rails and source at 0V!
        v_ch, v_cl, v_src_eq = "0", "0", "0"

    lines = [
        f"* Audit v12 Surge: {tag}",
        r".lib ..\..\..\models\BAV199.lib",
        r".lib ..\..\..\models\jfex140.lib",
        f"V_in IN_SRC 0 PULSE(0 {v_amp} 10u {t_rise} 1u 1 2)",
        "Rsrc IN_SRC IN_PORT 0.5",
        "R_lim_in IN_PORT IN_LIM 2.2R",
        "R_pre IN_LIM VIN_PRE 100R",
    ]
    if run_sw_closed:
        lines.append("R_run_sw IN_LIM VIN_PRE 0.05")
    lines.extend([
        "* 2x 2.2uF + 100nF + 10nF = 4.51uF",
        "Cin1a VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin1b VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin_hf1 VIN_PRE VIN_AC 100nF Rser=10m Lser=1nH",
        "Cin_hf2 VIN_PRE VIN_AC 10nF Rser=10m Lser=0.8nH",
        "Rbias_ac VIN_AC 0 1Meg",
        s1m_model,
        "V_s1_sens VIN_AC S1_N 0",
        *extra_s1,
        f"D_s1p {s1_node} 0 S1M",
        f"D_s1n 0 {s1_node} S1M",
        f"R_relay VIN_AC VIN_INT {r_relay_tot}",
        "C_relay VIN_INT 0 2pF",
        "R_bleed VIN_INT 0 10Meg",
        "V_bav_sens VIN_INT BAV_N 0",
        "X§D_prot 0 0 BAV_N BAV199",
        "* Actual dual JFE2140 gate load (U2 & U6) connected via R12=10R / R22=10R",
        "R12 VIN_INT G1 10R",
        "R22 VIN_INT G2 10R",
        f"V_ch VCH_N 0 {v_ch}",
        f"V_cl VCL_N 0 {v_cl}",
        f"V_seq N_SEQ 0 {v_src_eq}",
        "R_d1 VCH_N D1 1.3k",
        "R_d2 VCH_N D2 1.3k",
        "R_s1 N_SEQ S1 0.01",
        "R_s2 N_SEQ S2 0.01",
        "X§U2 D1 G1 S1 VCH_N VCL_N JFEx140",
        "X§U6 D2 G2 S2 VCH_N VCL_N JFEx140",
        f".tran 0 {t_stop} 0 {t_step}",
        ".save V(VIN_AC) V(VIN_INT) V(IN_PORT) V(IN_LIM) I(V_s1_sens) I(V_bav_sens) I(R12) I(R22) I(R_lim_in) I(V_ch) I(V_cl)",
        ".end",
    ])
    d, err, dt = run_ltspice(tag, "\n".join(lines) + "\n", mode="real", timeout_s=90)
    if d is None:
        return {"error": err}

    ts = d["time"]
    i_lim = d["i(r_lim_in)"]
    p_lim = [i * i * 2.2 for i in i_lim]
    e_lim_mj = 0.0
    for j in range(len(ts) - 1):
        e_lim_mj += 0.5 * (p_lim[j] + p_lim[j + 1]) * (ts[j + 1] - ts[j]) * 1e3

    return {
        "v_ac_pk": round(max(abs(x) for x in d["v(vin_ac)"]), 3),
        "v_int_pk": round(max(abs(x) for x in d["v(vin_int)"]), 3),
        "i_s1_pk_a": round(max(abs(x) for x in d["i(v_s1_sens)"]), 3),
        "i_bav_pk_a": round(max(abs(x) for x in d["i(v_bav_sens)"]), 3),
        "i_jfe_per_ch_ma": round(max(abs(x) for x in d["i(r12)"]) * 1e3, 2),
        "i_vch_pk_ma": round(max(abs(x) for x in d["i(v_ch)"]) * 1e3, 2),
        "i_vcl_pk_ma": round(max(abs(x) for x in d["i(v_cl)"]) * 1e3, 2),
        "r_lim_p_pk_w": round(max(p_lim), 2),
        "r_lim_e_mj": round(e_lim_mj, 3),
        "dt_s": round(dt, 2),
    }


def load_v11_2x_lines():
    """Load v11 main deck with 2x 2.2uF (removing Cin1c, Cin1d) and relative paths fixed."""
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(("Cin1c ", "Cin1d ")):
            continue
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(rf".lib ..\..\..\models\{nm}")
        elif l.startswith(".loadbias "):
            out.append(rf".loadbias ..\..\{BIAS_FILE.name}")
        elif l.startswith(".meas AC ") or l.startswith(".ac "):
            continue
        elif l.strip() == ".end":
            continue
        else:
            out.append(l)
    # Add real scope loads
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
    ])
    return out


def build_full_netlist(
    *,
    use_bias: bool = True,
    r_iso: float = 0.0,
    r_in_post: float = 0.0,
    s1m_is: str = "90p",
    temp_c: float = 27.0,
    rbias_ac: str = "1Meg",
    r_leak_cin: str = None,
    v2_line: str = "V2 VIN 0 AC 1",
    v3_line: str = None,
    v4_line: str = None,
    v5_line: str = None,
    v6_line: str = None,
    extra_lines=None,
    save_nodes=None,
    analysis_lines,
    options_line: str = ".options solver=alt",
):
    out = []
    for l in load_v11_2x_lines():
        if l.startswith(".loadbias ") and not use_bias:
            continue
        if l.startswith(".options "):
            if options_line:
                out.append(options_line)
            continue
        nl = l
        if nl.startswith("V2 VIN 0 "):
            nl = v2_line
        elif nl.startswith("V3 6V_FE 0 ") and v3_line is not None:
            nl = v3_line
        elif nl.startswith("V4 -6V_FE 0 ") and v4_line is not None:
            nl = v4_line
        elif nl.startswith("V5 5V_POST 0 ") and v5_line is not None:
            nl = v5_line
        elif nl.startswith("V6 -5V_POST 0 ") and v6_line is not None:
            nl = v6_line
        elif nl.startswith(".model S1M "):
            nl = f".model S1M D(Is={s1m_is} Rs=40m N=1.4 Cjo=30p TT=5u)"
        elif nl.startswith("R_relay VIN_AC VIN_INT "):
            nl = f"R_relay VIN_AC VIN_INT {0.1 + r_iso}"
        elif nl.startswith("Rbias_ac VIN_AC 0 "):
            nl = f"Rbias_ac VIN_AC 0 {rbias_ac}"
        elif r_in_post > 0.0:
            if nl.startswith("X§U_B1 VSUM B1_FB "):
                nl = nl.replace("X§U_B1 VSUM ", "X§U_B1 VSUM_B1 ", 1)
            elif nl.startswith("X§U_B2a VSUM B2a_FB "):
                nl = nl.replace("X§U_B2a VSUM ", "X§U_B2a VSUM_B2 ", 1)
            elif nl.startswith("X§U_BUF VSUM BUF_OUT "):
                nl = nl.replace("X§U_BUF VSUM ", "X§U_BUF VSUM_BUF ", 1)
        out.append(nl)

    if r_in_post > 0.0:
        out.extend([
            f"R_in_b1 VSUM VSUM_B1 {r_in_post}",
            f"R_in_b2 VSUM VSUM_B2 {r_in_post}",
            f"R_in_buf VSUM VSUM_BUF {r_in_post}",
        ])

    if r_leak_cin:
        out.append(f"R_leak_cin VIN_PRE VIN_AC {r_leak_cin}")

    if temp_c != 27.0:
        out.append(f".temp {temp_c}")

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


def run_a3_leak_and_iso(tag: str, *, temp_c: float, s1m_is: str, r_iso: float):
    # |Z_in|
    nl_z = build_full_netlist(
        r_iso=r_iso, s1m_is=s1m_is, temp_c=temp_c,
        v2_line="V2 VIN 0 AC 1",
        save_nodes=["I(V2)"],
        analysis_lines=".ac dec 60 1 10Meg",
    )
    dz, errz, _ = run_ltspice(f"{tag}_zin", nl_z, mode="mag")
    zin_10 = float("nan")
    if dz:
        i10 = interp_xy(dz["frequency"], dz["i(v2)"], 10.0, log_x=True)
        zin_10 = 1.0 / max(i10, 1e-30)

    # AC
    nl_ac = build_full_netlist(
        r_iso=r_iso, s1m_is=s1m_is, temp_c=temp_c,
        v2_line="V2 VIN 0 AC 1",
        save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
        analysis_lines=".ac dec 60 0.5 100Meg",
    )
    da, erra, _ = run_ltspice(f"{tag}_ac", nl_ac, mode="mag")
    f_lo = f_hi = float("nan")
    if da:
        fs = da["frequency"]
        ms = da["v(out_10m)"]
        m1k = interp_xy(fs, ms, 1e3, log_x=True)
        thr = m1k / math.sqrt(2.0)
        for j in range(len(fs) - 1, 0, -1):
            if fs[j] <= 1e3 and ms[j] >= thr and ms[j - 1] < thr:
                t = (thr - ms[j]) / (ms[j - 1] - ms[j])
                f_lo = math.exp(math.log(fs[j]) + t * (math.log(fs[j - 1]) - math.log(fs[j])))
                break
        for j in range(len(fs) - 1):
            if fs[j] >= 1e3 and ms[j] >= thr and ms[j + 1] < thr:
                t = (thr - ms[j]) / (ms[j + 1] - ms[j])
                f_hi = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
                break

    # Noise OUT_100K
    nl_n = build_full_netlist(
        r_iso=r_iso, s1m_is=s1m_is, temp_c=temp_c,
        v2_line="V2 VIN 0 AC 1",
        analysis_lines=".noise V(OUT_100K) V2 dec 25 1 20Meg",
    )
    dn, errn, _ = run_ltspice(f"{tag}_noise", nl_n, mode="real")
    noise = {}
    if dn:
        fs = dn["frequency"]
        vn = dn["v(inoise)"]
        for f, lbl in zip((1.0, 10.0, 100.0, 1e3, 100e3, 10e6), ("1Hz", "10Hz", "100Hz", "1kHz", "100kHz", "10MHz")):
            noise[lbl] = round(interp_xy(fs, vn, f, log_x=True) * 1e9, 3)
    else:
        noise = {"error": errn}

    return {
        "zin_10hz_kohm": round(zin_10 / 1e3, 2) if not math.isnan(zin_10) else None,
        "f_lo_hz": round(f_lo, 3) if not math.isnan(f_lo) else None,
        "f_hi_mhz": round(f_hi / 1e6, 3) if not math.isnan(f_hi) else None,
        "noise_out_100k_nv": noise,
        "errs": [e for e in (errz, erra) if "rc=" in e],
    }


def run_a4_cin_leak(tag: str, *, vin_dc: float, r_leak: str, rbias: str):
    nl = build_full_netlist(
        v2_line=f"V2 VIN 0 {vin_dc}",
        rbias_ac=rbias,
        r_leak_cin=r_leak,
        analysis_lines=".op",
    )
    d, err, _ = run_ltspice(tag, nl, mode="real")
    if d is None:
        return {"error": err}
    return {
        "v_vin_ac_mv": round(d["v(vin_ac)"][0] * 1e3, 3),
        "v_vin_int_mv": round(d["v(vin_int)"][0] * 1e3, 3),
        "v_out1_v": round(d["v(out1)"][0], 4),
        "v_out2_v": round(d["v(out2)"][0], 4),
        "v_vsum_mv": round(d["v(vsum)"][0] * 1e3, 3),
    }


# ==============================================================================
# PART B: Unseeded power-up ramp (#3) — NO .loadbias, NO .nodeset
# ==============================================================================
def run_powerup_case(
    tag: str,
    *,
    v3_pwl: str,
    v4_pwl: str,
    v5_pwl: str,
    v6_pwl: str,
    r_in_post: float = 0.001,
    t_stop: str = "400m",
    t_step: str = "200u",
    options_line: str = ".options solver=alt",
):
    r_use = r_in_post if r_in_post > 0 else 0.001
    save = [
        "V(6V_JFET)", "V(VO1-)", "V(N016)", "V(N010)", "V(OUT1)", "V(VSUM)",
        "V(OUT_100K)", "V(OUT_10M)", "I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)",
        "V(5V_POST)", "V(-5V_POST)", "V(6V_FE)", "V(-6V_FE)",
    ]
    nl = build_full_netlist(
        use_bias=False,
        r_in_post=r_use,
        v2_line="V2 VIN 0 0",
        v3_line=f"V3 6V_FE 0 {v3_pwl}",
        v4_line=f"V4 -6V_FE 0 {v4_pwl}",
        v5_line=f"V5 5V_POST 0 {v5_pwl}",
        v6_line=f"V6 -5V_POST 0 {v6_pwl}",
        options_line=options_line,
        save_nodes=save,
        analysis_lines=f".tran 0 {t_stop} 0 {t_step}",
    )
    d, err, dt = run_ltspice(tag, nl, mode="real", timeout_s=150)
    if d is None:
        return {"error": err, "dt_s": round(dt, 2)}

    ts = d["time"]
    n016 = d["v(n016)"]
    vo1m = d["v(vo1-)"]
    out1 = d["v(out1)"]
    vsum = d["v(vsum)"]
    fe_on = d["v(6v_fe)"]
    ib1 = [abs(x) for x in d["i(r_in_b1)"]]
    ib2 = [abs(x) for x in d["i(r_in_b2)"]]
    ibuf = [abs(x) for x in d["i(r_in_buf)"]]

    # Measure U1 CM violation window (after +6V_FE crosses 5.5V) and U5 CM violation (> +4.0V)
    u1_viol_ms = 0.0
    u5_viol_ms = 0.0
    for j in range(len(ts) - 1):
        dt_ms = (ts[j + 1] - ts[j]) * 1e3
        if fe_on[j] >= 5.5 and n016[j] < -4.0:
            u1_viol_ms += dt_ms
        if vo1m[j] > 4.0:
            u5_viol_ms += dt_ms

    return {
        "dt_s": round(dt, 2),
        "final": {
            "6V_JFET": round(d["v(6v_jfet)"][-1], 4),
            "VO1-": round(vo1m[-1], 4),
            "N016": round(n016[-1], 4),
            "N010_VG": round(d["v(n010)"][-1], 4),
            "OUT1_mv": round(out1[-1] * 1e3, 3),
            "VSUM_mv": round(vsum[-1] * 1e3, 3),
            "OUT_100K_v": round(d["v(out_100k)"][-1], 4),
            "OUT_10M_mv": round(d["v(out_10m)"][-1] * 1e3, 3),
        },
        "peaks": {
            "VO1-_max_v": round(max(vo1m), 3),
            "N016_min_v": round(min(n016), 3),
            "OUT1_max_v": round(max(out1), 3),
            "OUT1_min_v": round(min(out1), 3),
            "VSUM_max_v": round(max(vsum), 3),
            "VSUM_min_v": round(min(vsum), 3),
            "I_B1_pk_ma": round(max(ib1) * 1e3, 3),
            "I_B2_pk_ma": round(max(ib2) * 1e3, 3),
            "I_BUF_pk_ma": round(max(ibuf) * 1e3, 3),
            "I_sum_pk_ma": round(max(a + b + c for a, b, c in zip(ib1, ib2, ibuf)) * 1e3, 3),
        },
        "u1_cm_viol_ms": round(u1_viol_ms, 2),
        "u5_cm_viol_ms": round(u5_viol_ms, 2),
    }


def run_b5_rin_post_check(tag: str, r_in_post: float):
    nl_ac = build_full_netlist(
        r_in_post=r_in_post,
        v2_line="V2 VIN 0 AC 1",
        save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
        analysis_lines=".ac dec 80 1 100Meg",
    )
    da, _, _ = run_ltspice(f"{tag}_ac", nl_ac, mode="mag")
    f_hi = err10m = float("nan")
    if da:
        fs, ms = da["frequency"], da["v(out_10m)"]
        m1k = interp_xy(fs, ms, 1e3, log_x=True)
        m10m = interp_xy(fs, ms, 10e6, log_x=True)
        err10m = 20.0 * math.log10(max(m10m, 1e-30) / max(m1k, 1e-30))
        thr = m1k / math.sqrt(2.0)
        for j in range(len(fs) - 1):
            if fs[j] >= 1e3 and ms[j] >= thr and ms[j + 1] < thr:
                t = (thr - ms[j]) / (ms[j + 1] - ms[j])
                f_hi = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
                break
    res = {"OUT_10M_f_hi_mhz": round(f_hi / 1e6, 3), "OUT_10M_err10m_db": round(err10m, 3)}
    for node in ("OUT_100K", "OUT_10M"):
        nl_n = build_full_netlist(
            r_in_post=r_in_post,
            v2_line="V2 VIN 0 AC 1",
            analysis_lines=f".noise V({node}) V2 dec 25 1 20Meg",
        )
        dn, _, _ = run_ltspice(f"{tag}_n_{node}", nl_n, mode="real")
        if dn:
            fs, vn = dn["frequency"], dn["v(inoise)"]
            res[f"noise_{node}_100k_nv"] = round(interp_xy(fs, vn, 100e3, log_x=True) * 1e9, 4)
            res[f"noise_{node}_10m_nv"] = round(interp_xy(fs, vn, 10e6, log_x=True) * 1e9, 4)
    return res


def main():
    t0 = time.monotonic()
    summary = {"part_a": {}, "part_b": {}}

    # ==================== PART A1: Unpowered LNA Surge ====================
    print("=== PART A1: UNPOWERED LNA SURGE (2x 2.2uF, real JFEx140, VCH=VCL=S=0V) ===", flush=True)
    a1 = {}
    for v_amp in (12.0, 24.0):
        for mode_lbl, closed in (("PRE", False), ("RUN", True)):
            for r_iso in (0.0, 2.2, 4.7):
                k = f"Unpwr_{int(v_amp)}V_{mode_lbl}_Riso{str(r_iso).replace('.','p')}"
                res = run_surge_case(k, v_amp=v_amp, t_rise="100n", run_sw_closed=closed, r_iso=r_iso, powered_jfe=False)
                a1[k] = res
                print(f"  {k:28s}: {res}", flush=True)
    summary["part_a"]["A1_unpowered_surge"] = a1

    # ==================== PART A2: S1M Vfr Lag & ESL ====================
    print("\n=== PART A2: S1M FORWARD-RECOVERY (Vfr) & ESL STRESS (RUN, 10ns rise) ===", flush=True)
    a2 = {}
    s1m_fast = ".model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)"
    s1m_vfr = ".model S1M D(Is=90p Rs=0.35 N=1.4 Cjo=30p TT=5u)"
    for v_amp in (12.0, 24.0):
        for pwr_lbl, pwr in (("PWR", True), ("UNPWR", False)):
            for vfr_lbl, mdl, ls1 in (("ESL5n", s1m_fast, "5nH"), ("VFR_Rs035_L10n", s1m_vfr, "10nH")):
                for r_iso in (0.0, 2.2, 4.7):
                    k = f"A2_{int(v_amp)}V_{pwr_lbl}_{vfr_lbl}_Riso{str(r_iso).replace('.','p')}"
                    res = run_surge_case(
                        k, v_amp=v_amp, t_rise="10n", run_sw_closed=True, r_iso=r_iso,
                        powered_jfe=pwr, s1m_model=mdl, l_s1=ls1, t_stop="1m", t_step="0.05u",
                    )
                    a2[k] = res
                    print(f"  {k:40s}: Vac={res.get('v_ac_pk')} Vint={res.get('v_int_pk')} Is1={res.get('i_s1_pk_a')} Ibav={res.get('i_bav_pk_a')} Ijfe={res.get('i_jfe_per_ch_ma')}mA", flush=True)
    summary["part_a"]["A2_s1m_vfr_esl"] = a2

    # ==================== PART A3: S1M Temp/Lot Leakage & R_iso Penalty ====================
    print("\n=== PART A3: S1M TEMP (27/55C) & LOT SPREAD (Is=90p/5n) + R_iso PENALTY ===", flush=True)
    a3 = {}
    for temp_c, is_val, lbl in (
        (27.0, "90p", "27C_90pA_Riso0"),
        (55.0, "90p", "55C_90pA_Riso0"),
        (27.0, "5n",  "27C_5nA_Riso0"),
        (55.0, "5n",  "55C_5nA_Riso0"),
    ):
        res = run_a3_leak_and_iso(lbl, temp_c=temp_c, s1m_is=is_val, r_iso=0.0)
        a3[lbl] = res
        print(f"  {lbl:18s}: Zin10={res['zin_10hz_kohm']}k flo={res['f_lo_hz']}Hz fhi={res['f_hi_mhz']}MHz noise={res['noise_out_100k_nv']}", flush=True)
    for r_iso in (2.2, 4.7):
        lbl = f"27C_90pA_Riso{str(r_iso).replace('.','p')}"
        res = run_a3_leak_and_iso(lbl, temp_c=27.0, s1m_is="90p", r_iso=r_iso)
        a3[lbl] = res
        print(f"  {lbl:18s}: Zin10={res['zin_10hz_kohm']}k flo={res['f_lo_hz']}Hz fhi={res['f_hi_mhz']}MHz noise={res['noise_out_100k_nv']}", flush=True)
    summary["part_a"]["A3_s1m_leak_and_riso"] = a3

    # ==================== PART A4: CL23B Real Leakage ====================
    print("\n=== PART A4: FARATRONIC CL23B (2x 2.2uF) REAL INSULATION LEAKAGE ===", flush=True)
    a4 = {}
    for vin_dc in (12.0, 24.0):
        for r_leak, t_lbl in (("227.3Meg", "20C_min"), ("56.8Meg", "55C_div4")):
            for rbias in ("1Meg", "470k", "220k"):
                k = f"{int(vin_dc)}V_{t_lbl}_Rbias{rbias}"
                res = run_a4_cin_leak(f"A4_{k}", vin_dc=vin_dc, r_leak=r_leak, rbias=rbias)
                a4[k] = res
                print(f"  {k:26s}: {res}", flush=True)
    summary["part_a"]["A4_cl23b_leak"] = a4

    # ==================== PART B: Unseeded Power-Up Ramp (#3) ====================
    print("\n=== PART B1: SIMULTANEOUS RAMP (NO .loadbias, 0->±6V/±5V) ===", flush=True)
    b1 = run_powerup_case(
        "B1_simul",
        v3_pwl="PWL(0 0 100u 0 5.1m 6)",
        v4_pwl="PWL(0 0 100u 0 5.1m -6)",
        v5_pwl="PWL(0 0 100u 0 5.1m 5)",
        v6_pwl="PWL(0 0 100u 0 5.1m -5)",
        r_in_post=0.001,
    )
    if "error" in b1:
        print(f"  B1 alt failed ({b1['error'][:120]}), retrying with gear/trtol=7...", flush=True)
        b1 = run_powerup_case(
            "B1_simul_gear",
            v3_pwl="PWL(0 0 100u 0 5.1m 6)",
            v4_pwl="PWL(0 0 100u 0 5.1m -6)",
            v5_pwl="PWL(0 0 100u 0 5.1m 5)",
            v6_pwl="PWL(0 0 100u 0 5.1m -5)",
            r_in_post=0.001,
            options_line=".options solver=alt method=gear trtol=7",
        )
    print(f"  B1_simul: {b1}", flush=True)
    summary["part_b"]["B1_simultaneous"] = b1

    print("\n=== PART B2: ASYMMETRIC SEQUENCING (±6V_FE first, ±5V_POST delayed 50ms) ===", flush=True)
    b2 = {}
    for rin in (0.001, 220.0, 470.0):
        k = f"B2_FEfirst_Rin{str(rin).replace('.','p')}"
        res = run_powerup_case(
            k,
            v3_pwl="PWL(0 0 100u 0 5.1m 6)",
            v4_pwl="PWL(0 0 100u 0 5.1m -6)",
            v5_pwl="PWL(0 0 50.1m 0 55.1m 5)",
            v6_pwl="PWL(0 0 50.1m 0 55.1m -5)",
            r_in_post=rin,
        )
        if "error" in res:
            print(f"  {k} alt failed, retrying gear/trtol=7...", flush=True)
            res = run_powerup_case(
                f"{k}_gear",
                v3_pwl="PWL(0 0 100u 0 5.1m 6)",
                v4_pwl="PWL(0 0 100u 0 5.1m -6)",
                v5_pwl="PWL(0 0 50.1m 0 55.1m 5)",
                v6_pwl="PWL(0 0 50.1m 0 55.1m -5)",
                r_in_post=rin,
                options_line=".options solver=alt method=gear trtol=7",
            )
        b2[k] = res
        print(f"  {k:26s}: {res}", flush=True)
    summary["part_b"]["B2_fe_first_post_delayed"] = b2

    print("\n=== PART B3: ASYMMETRIC FE POLARITY SEQUENCING (Rin_post=220R) ===", flush=True)
    b3 = {}
    b3a = run_powerup_case(
        "B3a_posFE_first",
        v3_pwl="PWL(0 0 100u 0 5.1m 6)",
        v4_pwl="PWL(0 0 30.1m 0 35.1m -6)",
        v5_pwl="PWL(0 0 100u 0 5.1m 5)",
        v6_pwl="PWL(0 0 100u 0 5.1m -5)",
        r_in_post=220.0,
    )
    print(f"  B3a_posFE_first: {b3a}", flush=True)
    b3["B3a_posFE_first"] = b3a

    b3b = run_powerup_case(
        "B3b_negFE_first",
        v3_pwl="PWL(0 0 30.1m 0 35.1m 6)",
        v4_pwl="PWL(0 0 100u 0 5.1m -6)",
        v5_pwl="PWL(0 0 100u 0 5.1m 5)",
        v6_pwl="PWL(0 0 100u 0 5.1m -5)",
        r_in_post=220.0,
    )
    print(f"  B3b_negFE_first: {b3b}", flush=True)
    b3["B3b_negFE_first"] = b3b
    summary["part_b"]["B3_fe_polarity_seq"] = b3

    print("\n=== PART B4: POWER-OFF SEQUENCE (±5V_POST collapses while ±6V_FE stays ON + VIN 1V step) ===", flush=True)
    b4 = {}
    for rin in (0.001, 220.0, 470.0):
        k = f"B4_postoff_Rin{str(rin).replace('.','p')}"
        # Start at nominal bias via .loadbias, collapse post rails 5V->0V at 1ms..6ms while injecting 0.5V input pulse so OUT1 rails hard
        save = ["V(OUT1)", "V(VSUM)", "V(5V_POST)", "I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)"]
        nl = build_full_netlist(
            use_bias=True,
            r_in_post=rin,
            v2_line="V2 VIN 0 PULSE(0 0.5 0.5m 10u 10u 50m 100m)",
            v3_line="V3 6V_FE 0 6",
            v4_line="V4 -6V_FE 0 -6",
            v5_line="V5 5V_POST 0 PWL(0 5 1m 5 6m 0)",
            v6_line="V6 -5V_POST 0 PWL(0 -5 1m -5 6m 0)",
            save_nodes=save,
            analysis_lines=".tran 0 30m 0 20u",
        )
        d, err, dt = run_ltspice(k, nl, mode="real", timeout_s=90)
        if d is None:
            res = {"error": err}
        else:
            ib1 = [abs(x) for x in d["i(r_in_b1)"]]
            ib2 = [abs(x) for x in d["i(r_in_b2)"]]
            ibuf = [abs(x) for x in d["i(r_in_buf)"]]
            res = {
                "OUT1_pk_v": round(max(abs(x) for x in d["v(out1)"]), 3),
                "VSUM_pk_v": round(max(abs(x) for x in d["v(vsum)"]), 3),
                "I_B1_pk_ma": round(max(ib1) * 1e3, 3),
                "I_B2_pk_ma": round(max(ib2) * 1e3, 3),
                "I_BUF_pk_ma": round(max(ibuf) * 1e3, 3),
                "I_sum_pk_ma": round(max(a + b + c for a, b, c in zip(ib1, ib2, ibuf)) * 1e3, 3),
                "dt_s": round(dt, 2),
            }
        b4[k] = res
        print(f"  {k:26s}: {res}", flush=True)
    summary["part_b"]["B4_post_poweroff"] = b4

    print("\n=== PART B5: AC & NOISE IMPACT OF R_in_post ===", flush=True)
    b5 = {}
    for rin in (0.001, 220.0, 470.0):
        k = f"Rin_{str(rin).replace('.','p')}"
        res = run_b5_rin_post_check(f"B5_{k}", rin)
        b5[k] = res
        print(f"  {k:12s}: {res}", flush=True)
    summary["part_b"]["B5_rin_post_ac_noise"] = b5

    summary["elapsed_s"] = round(time.monotonic() - t0, 2)
    SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved summary to {SUMMARY_JSON} in {summary['elapsed_s']} s")
    cleanup_tmp()


if __name__ == "__main__":
    main()
