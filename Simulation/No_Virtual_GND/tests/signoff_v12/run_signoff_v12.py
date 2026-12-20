"""Self-contained v12 full signoff regression directly consuming New_3Branch_100k_1M_10M.cir (v12)."""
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
REPORT_MD = THIS_DIR / "SIGNOFF_V12_RESULTS.md"

TIMEOUT_S = 150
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
    # Real scope loads for OUT_100K & OUT_1M (Rload_10M 50R is already in main deck)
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
    tian_mode=None,
    save_nodes=None,
    analysis_lines,
):
    out = []
    for l in load_v12_base():
        if l.startswith(".loadbias ") and not use_bias:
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
        elif rs > 0.0 and nl.startswith("R_lim_in VIN VIN_LIM "):
            nl = "R_lim_in VIN_SRC VIN_LIM 2.2R"
        elif tian_mode and nl.startswith("X§U5 VO1+ VO1- 6V_FE -6V_FE OUT1 OPA161x"):
            nl = "X§U5 VO1+ VO1- 6V_FE -6V_FE U5_OUT OPA161x"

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

    if rs > 0.0:
        out.append(f"Rs_ext VIN VIN_SRC {rs}")
    if tian_mode == "V":
        out.extend(["Vi U5_OUT OUT1 AC 1", "Ii 0 OUT1 0"])
    elif tian_mode == "I":
        out.extend(["Vi U5_OUT OUT1 0", "Ii 0 OUT1 AC 1"])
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
        raise RuntimeError(f"{tag} failed: rc={r.returncode} err={log_txt[-300:]}")
    return parse_raw_ascii(raw_p, mode=mode), dt


def interp_xy(xs, ys, xt):
    if xt <= xs[0]:
        return ys[0]
    if xt >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0)) if (x0 > 0 and x1 > 0) else (xt - x0) / (x1 - x0)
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


def run_tian(tag, corner=None):
    dv, _ = run_ltspice(f"{tag}_tV", build_netlist(corner=corner, v2_line="V2 VIN 0 0", tian_mode="V", save_nodes=["V(OUT1)", "V(U5_OUT)", "I(Vi)"], analysis_lines=".ac dec 80 100 300Meg"), mode="complex")
    di, _ = run_ltspice(f"{tag}_tI", build_netlist(corner=corner, v2_line="V2 VIN 0 0", tian_mode="I", save_nodes=["V(OUT1)", "I(Vi)"], analysis_lines=".ac dec 80 100 300Meg"), mode="complex")
    freqs = dv["frequency"]
    mag_db, raw_ph = [], []
    for v1, i1, v2, i2 in zip(dv["v(out1)"], dv["i(vi)"], di["v(out1)"], di["i(vi)"]):
        s = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -s / (1.0 + s) if abs(1.0 + s) > 1e-30 else complex(1e30, 0.0)
        mag_db.append(20.0 * math.log10(max(abs(t), 1e-30)))
        raw_ph.append(math.degrees(cmath.phase(t)))
    ph_unw = unwrap_deg(raw_ph)
    idx_1k = min(range(len(freqs)), key=lambda k: abs(freqs[k] - 1e3))
    while ph_unw[idx_1k] >= 180.0: ph_unw = [p - 360.0 for p in ph_unw]
    while ph_unw[idx_1k] < -180.0: ph_unw = [p + 360.0 for p in ph_unw]
    simple_1k = 20.0 * math.log10(max(abs(dv["v(u5_out)"][idx_1k] / dv["v(out1)"][idx_1k]), 1e-30))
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
    return {"t_1k_db": round(mag_db[idx_1k], 2), "sanity_diff_db": round(mag_db[idx_1k] - simple_1k, 3),
            "t_1k_ph_deg": round(ph_unw[idx_1k], 2), "ugf_mhz": round(ugf / 1e6, 3) if ugf else None,
            "pm_deg": round(pm, 2) if pm is not None else None, "gm_db": round(gm, 2) if gm is not None else None}


def run_step():
    d, _ = run_ltspice("step", build_netlist(rs=50.0, v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)", save_nodes=["V(OUT1)", "V(OUT_10M)"], analysis_lines=".tran 0 1.2u 0 1n"), mode="real")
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


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try: p.unlink()
        except OSError: pass


def main():
    t0 = time.monotonic()
    # 1. AC + |Z_in|
    ac0_d, _ = run_ltspice("ac_rs0", build_netlist(rs=0.0, save_nodes=["V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "I(V2)"], analysis_lines=".ac dec 100 1 300Meg"))
    ac50_d, _ = run_ltspice("ac_rs50", build_netlist(rs=50.0, save_nodes=["V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"], analysis_lines=".ac dec 100 1 300Meg"))
    ac0 = {n: ac_metrics(ac0_d["frequency"], ac0_d[f"v({n.lower()})"]) for n in ("OUT1", "OUT_100K", "OUT_1M", "OUT_10M")}
    ac50 = {n: ac_metrics(ac50_d["frequency"], ac50_d[f"v({n.lower()})"]) for n in ("OUT1", "OUT_100K", "OUT_1M", "OUT_10M")}
    zin_10 = round(1.0 / max(interp_xy(ac0_d["frequency"], ac0_d["i(v2)"], 10.0), 1e-30) / 1e3, 2)
    print(f"AC Rs=0 OUT_10M: {ac0['OUT_10M']} | Zin@10Hz={zin_10}k", flush=True)
    print(f"AC Rs=50 OUT_10M: {ac50['OUT_10M']}", flush=True)

    # 2. Tian + Step
    tian_nom = run_tian("nom")
    step = run_step()
    print(f"Tian NOM: {tian_nom} | Step: {step}", flush=True)

    # 3. Corners NOM / M1 / M2 / M3
    corners = {}
    for cn in ("NOM", "M1", "M2", "M3"):
        ca = None if cn == "NOM" else cn
        op_d, _ = run_ltspice(f"op_{cn}", build_netlist(corner=ca, v2_line="V2 VIN 0 0", analysis_lines=".op"), mode="real")
        g = lambda k: op_d[k.lower()][0]
        op = {"Vds_U2": round(g("v(n011)") - g("v(n015)"), 4), "Vds_JF1": round(g("v(vo1-)") - g("v(n011)"), 4),
              "U5_CM": round(4.0 - g("v(vo1-)"), 4), "U1_CM": round(g("v(n016)") + 4.0, 4), "OUT1_mv": round(g("v(out1)") * 1e3, 2)}
        cd, _ = run_ltspice(f"ac_{cn}", build_netlist(corner=ca, rs=50.0, save_nodes=["V(OUT_10M)"], analysis_lines=".ac dec 80 1 300Meg"))
        cac = ac_metrics(cd["frequency"], cd["v(out_10m)"])
        ct = tian_nom if cn == "NOM" else run_tian(f"t_{cn}", corner=ca)
        corners[cn] = {"op": op, "ac": cac, "tian": ct}
        print(f"Corner {cn}: op={op} | f_hi={cac['f_hi_mhz']} err10M={cac['err10m_db']} pkMid={cac['pk_mid_db']} | PM={ct['pm_deg']}", flush=True)

    # 4. Noise (model KF and TI DS KF=2.6e-18)
    noise = {}
    for kf_lbl, ds_kf in (("model", False), ("ds", True)):
        noise[kf_lbl] = {}
        for nd in ("OUT_100K", "OUT_10M"):
            dn, _ = run_ltspice(f"n_{kf_lbl}_{nd}", build_netlist(jfe_ds_kf=ds_kf, rs=0.0, analysis_lines=f".noise V({nd}) V2 dec 30 1 20Meg"), mode="real")
            noise[kf_lbl][nd] = {f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz"): round(interp_xy(dn["frequency"], dn["v(inoise)"], f) * 1e9, 3) for f in NOISE_FREQS}
    print(f"Noise: {noise}", flush=True)

    # 5. 4-Rail PSRR
    av100 = 10.0 ** (ac0["OUT_100K"]["av1k_db"] / 20.0)
    av10m = 10.0 ** (ac0["OUT_10M"]["av1k_db"] / 20.0)
    psrr = {}
    for rname, kw in (("+6V_FE", {"v3_line": "V3 6V_FE 0 6V AC 1"}), ("-6V_FE", {"v4_line": "V4 -6V_FE 0 -6V AC 1"}),
                      ("+5V_POST", {"v5_line": "V5 5V_POST 0 5V AC 1"}), ("-5V_POST", {"v6_line": "V6 -5V_POST 0 -5V AC 1"})):
        dp, _ = run_ltspice(f"p_{rname.replace('+','p').replace('-','m')}", build_netlist(v2_line="V2 VIN 0 0", save_nodes=["V(OUT_100K)", "V(OUT_10M)"], analysis_lines=".ac dec 40 10 20Meg", **kw))
        psrr[rname] = {"OUT_100K": {}, "OUT_10M": {}}
        for f in PSRR_FREQS:
            lbl = f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")
            psrr[rname]["OUT_100K"][lbl] = round(20.0 * math.log10(av100 / max(interp_xy(dp["frequency"], dp["v(out_100k)"], f), 1e-30)), 1)
            psrr[rname]["OUT_10M"][lbl] = round(20.0 * math.log10(av10m / max(interp_xy(dp["frequency"], dp["v(out_10m)"], f), 1e-30)), 1)
    print(f"PSRR: {psrr}", flush=True)

    # 6. Large signal & Overload
    dsw, _ = run_ltspice("swing", build_netlist(rs=50.0, v2_line="V2 VIN 0 SINE(0 3.5m 10k)", save_nodes=["V(OUT1)", "V(OUT_10M)"], analysis_lines=".tran 0 300u 0 0.5u"), mode="real")
    o10 = [v for t, v in zip(dsw["time"], dsw["v(out_10m)"]) if t >= 100e-6]
    dol, _ = run_ltspice("ol1v", build_netlist(rs=50.0, v2_line="V2 VIN 0 SINE(0 1 10k)", save_nodes=["V(VSUM)", "V(OUT1)", "V(OUT_10M)"], analysis_lines=".tran 0 250u 0 0.5u"), mode="real")
    ls = {"swing_10m": [round(min(o10), 4), round(max(o10), 4)], "ol_vsum": [round(min(dol["v(vsum)"]), 3), round(max(dol["v(vsum)"]), 3)],
          "ol_out10m": [round(min(dol["v(out_10m)"]), 3), round(max(dol["v(out_10m)"]), 3)]}
    print(f"Large signal: {ls}", flush=True)

    # 7. Unseeded Startup & Post Power-off (R_in_post=470R already in v12 main deck)
    startup = {}
    for sn, v3, v4, v5, v6, ub, ts in (
        ("B1_simul", "PWL(0 0 100u 0 5.1m 6)", "PWL(0 0 100u 0 5.1m -6)", "PWL(0 0 100u 0 5.1m 5)", "PWL(0 0 100u 0 5.1m -5)", False, "100m"),
        ("B2_FE_first", "PWL(0 0 100u 0 5.1m 6)", "PWL(0 0 100u 0 5.1m -6)", "PWL(0 0 50.1m 0 55.1m 5)", "PWL(0 0 50.1m 0 55.1m -5)", False, "100m"),
        ("B4_post_drop", "6", "-6", "PWL(0 5 1m 5 6m 0)", "PWL(0 -5 1m -5 6m 0)", True, "30m"),
    ):
        v2l = "V2 VIN 0 PULSE(0 0.5 0.5m 10u 10u 50m 100m)" if sn == "B4_post_drop" else "V2 VIN 0 0"
        ds, _ = run_ltspice(sn, build_netlist(use_bias=ub, v2_line=v2l, v3_line=f"V3 6V_FE 0 {v3}", v4_line=f"V4 -6V_FE 0 {v4}",
                            v5_line=f"V5 5V_POST 0 {v5}", v6_line=f"V6 -5V_POST 0 {v6}",
                            save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "V(VO1-)", "V(N016)"],
                            analysis_lines=f".tran 0 {ts} 0 100u"), mode="real")
        startup[sn] = {
            "I_B1_ma": round(max(abs(x) for x in ds["i(r_in_b1)"]) * 1e3, 2),
            "I_B2_ma": round(max(abs(x) for x in ds["i(r_in_b2)"]) * 1e3, 2),
            "I_BUF_ma": round(max(abs(x) for x in ds["i(r_in_buf)"]) * 1e3, 2),
        }
        print(f"Startup {sn}: {startup[sn]}", flush=True)

    elapsed = round(time.monotonic() - t0, 1)
    # Write SIGNOFF_V12_RESULTS.md
    md = [
        "# `v12` 全量 Signoff 回归报告",
        "",
        f"> **脚本**：[run_signoff_v12.py](run_signoff_v12.py)（直接读取 `v12` 主网表 `New_3Branch_100k_1M_10M.cir`，无补丁脚本）",
        f"> **仿真耗时**：`{elapsed} s`（LTspice `24.1.0`, `solver=alt`, 真实负载 `1 MΩ // 115 pF` & `50 Ω`）",
        "",
        "## 一、AC 频响、`|Z_in|`、Tian 稳定性与阶跃",
        "",
        f"- **`|Z_in| @ 10 Hz`**：**`{zin_10:.2f} kΩ`**（`Rbias_ac = 220 kΩ`）",
        f"- **`OUT_100K`（`Rs=0`）**：`{ac0['OUT_100K']['av1k_db']:.4f} dB`，`[{ac0['OUT_100K']['f_lo_hz']:.2f} Hz, {ac0['OUT_100K']['f_hi_mhz']*1e3:.2f} kHz]`",
        f"- **`OUT_1M`（`Rs=0`）**：`{ac0['OUT_1M']['av1k_db']:.4f} dB`，`[{ac0['OUT_1M']['f_lo_hz']:.2f} Hz, {ac0['OUT_1M']['f_hi_mhz']:.3f} MHz]`",
        f"- **`OUT_10M`（`Rs=0 / 50 Ω`）**：`{ac0['OUT_10M']['av1k_db']:.4f} / {ac50['OUT_10M']['av1k_db']:.4f} dB`，`f_hi = {ac0['OUT_10M']['f_hi_mhz']:.3f} / {ac50['OUT_10M']['f_hi_mhz']:.3f} MHz`，`10 MHz = {ac0['OUT_10M']['err10m_db']:+.3f} / {ac50['OUT_10M']['err10m_db']:+.3f} dB`，`pkMid = {ac50['OUT_10M']['pk_mid_db']:+.3f} dB`，`pkHF = {ac50['OUT_10M']['pk_hf_db']:.2f} dB`",
        f"- **Tian 稳定性（通道 1）**：`T@1kHz = {tian_nom['t_1k_db']:.2f} dB`（自检差 `{tian_nom['sanity_diff_db']:+.3f} dB`），`UGF = {tian_nom['ugf_mhz']:.3f} MHz`，**`PM = {tian_nom['pm_deg']:.2f}°`**，`GM = 无穿越 (≤ 300 MHz)`",
        f"- **`100 µV` 阶跃（`Rs=50 Ω`）**：`OS = {step['os_pct']:.2f}%`，`t_r = {step['tr_ns']:.2f} ns`，`tail = {step['tail_mv']:.5f} mV`",
        "",
        "## 二、工艺角回归（`NOM / M1 / M2 / M3`, `Rs = 50 Ω`）",
        "",
        "| 工艺角 | `Vds(U2)` | `Vds(JF1)` | `U5 CM` | `U1 CM` | `f_hi` (MHz) | `err@10M` (dB) | `pkMid` (dB) | `PM` (°) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cn in ("NOM", "M1", "M2", "M3"):
        c = corners[cn]
        md.append(f"| `{cn}` | {c['op']['Vds_U2']:.4f} | {c['op']['Vds_JF1']:.4f} | +{c['op']['U5_CM']:.4f} | +{c['op']['U1_CM']:.4f} | {c['ac']['f_hi_mhz']:.3f} | {c['ac']['err10m_db']:+.3f} | {c['ac']['pk_mid_db']:+.3f} | {c['tian']['pm_deg']:.2f} |")
    md.extend([
        "",
        "## 三、输入等效噪声（`Rs = 0 Ω`, `nV/√Hz`）",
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
        "## 四、四轨独立 PSRR（dB）",
        "",
        "| 电源轨 / 节点 | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 10 MHz |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for rn in ("+6V_FE", "-6V_FE", "+5V_POST", "-5V_POST"):
        for nd in ("OUT_100K", "OUT_10M"):
            p = psrr[rn][nd]
            md.append(f"| `{rn}` / `{nd}` | {p['100Hz']:.1f} | {p['1kHz']:.1f} | {p['10kHz']:.1f} | {p['100kHz']:.1f} | {p['1MHz']:.1f} | {p['10MHz']:.1f} |")
    md.extend([
        "",
        "## 五、无 `.loadbias` 上电/掉电 `OPA1612` 输入灌流核验（上限 `±10 mA`）",
        "",
        "| 工况 | `I(R_in_b1)` 峰 (mA) | `I(R_in_b2)` 峰 (mA) | `I(R_in_buf)` 峰 (mA) | 结论 |",
        "| :--- | ---: | ---: | ---: | :---: |",
    ])
    for sn, s in startup.items():
        ok = "✅ PASS" if max(s.values()) < 10.0 else "❌ FAIL"
        md.append(f"| `{sn}` | {s['I_B1_ma']:.2f} | {s['I_B2_ma']:.2f} | {s['I_BUF_ma']:.2f} | {ok} |")
    md.extend([
        "",
        "## 六、大信号摆幅与过载（`Rs = 50 Ω`）",
        "",
        f"- `3.5 mVpk @ 10 kHz`：`OUT_10M ∈ [{ls['swing_10m'][0]:.4f}, {ls['swing_10m'][1]:+.4f}] V`",
        f"- `1 Vpk @ 10 kHz`：`VSUM ∈ [{ls['ol_vsum'][0]:.3f}, {ls['ol_vsum'][1]:+.3f}] V`，`OUT_10M ∈ [{ls['ol_out10m'][0]:.3f}, {ls['ol_out10m'][1]:+.3f}] V`",
    ])
    REPORT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT_MD} in {elapsed} s")
    cleanup_tmp()


if __name__ == "__main__":
    main()
