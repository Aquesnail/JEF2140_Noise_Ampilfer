"""C-plan sweep: SHG corner (v13) compensation variants WITHOUT touching repo files.

Reproduces the v13 SHG baseline (PM=37.11 @Rs=0, pkMid=+2.585, f_hi=17.530) then sweeps:
  S1: C2/C14 nominal {4.7, 5.6, 6.8}p (-0.25p tol)  -> fallback sizing check
  S2: C55/C56 {12,15,18,22}p with C2=3.65p          -> 2D Pareto shift
  S3: C_ff N014->VO1- {0.5,1,2,4,8}pF               -> phase-lead feedforward (REFUTED by results)
  S4: best combos from S2/S3 (+ C2 4.7p variant)
Metrics per variant: Tian U5 PM/GM/self-check + AC f_hi/err10M/pkMid/pkHF.
All decks are generated in this scratch dir with absolute .lib paths.

Deck-transform conventions aligned line-by-line with run_signoff_v13.py:
  - Rs>0: R_lim_in top end rewired VIN -> VIN_SRC (else Rs dangles, silently ineffective)
  - Tian: op-amp instance output pin renamed to *_DRV, Vi/Ii inserted in series
  - f_hi: FIRST downward -3dB crossing above 1kHz (not the last)
  - run_tian default rs=0 (signoff corner table PM column convention)
"""
import cmath
import math
import re
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
NVG = HERE.parent.parent          # Simulation/No_Virtual_GND (repo-relative, portable)
MODELS = NVG.parent / "models"
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
TIMEOUT_S = 240

SHG_SUBCKT = [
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

TIAN_LOOPS = {
    "U5":    ("X§U5 ",    "OUT1",        "U5_DRV"),
    "U1":    ("X§U1 ",    "N018",        "U1_DRV"),
    "U_BUF": ("X§U_BUF ", "BUF_OUT",     "UBUF_DRV"),
    "U_B1":  ("X§U_B1 ",  "B1_AMP",      "B1_DRV"),
    "U_B2a": ("X§U_B2a ", "B2a_OUT",     "B2a_DRV"),
    "U_B2b": ("X§U_B2b ", "B2b_OUT",     "B2b_DRV"),
    "U_B3":  ("X§U_B3 ",  "OUT_10M_AMP", "B3_DRV"),
}


def base_lines():
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".lib {MODELS / nm}")
        elif l.startswith(".loadbias "):
            out.append(f".loadbias {NVG / 'pm6_pm5_bias_named.txt'}")
        elif l.startswith((".meas ", ".ac ")) or l.strip() == ".end":
            continue
        else:
            out.append(l)
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg", "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg", "Cscope_1m OUT_1M 0 115pF",
    ])
    return out


def build(*, shg=True, temp_c=0.0, rs=50.0, c2=None, c55=None, cff=None, c10=None,
          tian=None, tian_loop="U5", v2="V2 VIN 0 AC 1", save=None, analysis,
          v3_line=None, v4_line=None, v5_line=None, v6_line=None):
    out = []
    for l in base_lines():
        nl = l
        if nl.startswith("V2 VIN 0 "):
            nl = v2
        elif nl.startswith("V3 6V_FE 0 ") and v3_line is not None:
            nl = v3_line
        elif nl.startswith("V4 -6V_FE 0 ") and v4_line is not None:
            nl = v4_line
        elif nl.startswith("V5 5V_POST 0 ") and v5_line is not None:
            nl = v5_line
        elif nl.startswith("V6 -5V_POST 0 ") and v6_line is not None:
            nl = v6_line
        if shg:
            if re.match(r"^X§U[2367]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_SHG")
            elif nl.startswith("C2 VO1- OUT1 "):
                nl = "C2 VO1- OUT1 3.65pF"
            elif nl.startswith("C14 VO2- OUT2 "):
                nl = "C14 VO2- OUT2 3.65pF"
        if c2 is not None:
            if nl.startswith("C2 VO1- OUT1 "):
                nl = f"C2 VO1- OUT1 {c2}"
            elif nl.startswith("C14 VO2- OUT2 "):
                nl = f"C14 VO2- OUT2 {c2}"
        if c55 is not None:
            if nl.startswith("C55 OUT1 N014 "):
                nl = f"C55 OUT1 N014 {c55}"
            elif nl.startswith("C56 OUT2 N028 "):
                nl = f"C56 OUT2 N028 {c55}"
        if rs > 0 and nl.startswith("R_lim_in VIN VIN_LIM "):
            nl = "R_lim_in VIN_SRC VIN_LIM 2.2R"
        if tian:
            prefix, rcv, drv = TIAN_LOOPS[tian_loop]
            if nl.startswith(prefix):
                toks = nl.split()
                if toks[-2] == rcv:
                    toks[-2] = drv
                    nl = " ".join(toks)
        out.append(nl)
    if shg:
        out.extend(["C10 VO1+ OUT1 0.2pF", "C16 VO2+ OUT2 0.2pF"])
        out.extend(SHG_SUBCKT)
    elif c10:
        out.extend([f"C10 VO1+ OUT1 {c10}", f"C16 VO2+ OUT2 {c10}"])
    if temp_c != 27.0:
        out.append(f".temp {temp_c}")
    if rs > 0:
        out.append(f"Rs_ext VIN VIN_SRC {rs}")
    if cff:
        out.extend([f"Cff1 N014 VO1- {cff}", f"Cff2 N028 VO2- {cff}"])
    if tian:
        mode = tian
        _, rcv, drv = TIAN_LOOPS[tian_loop]
        if mode == "V":
            out.extend([f"Vi {drv} {rcv} AC 1", f"Ii 0 {rcv} 0"])
        else:
            out.extend([f"Vi {drv} {rcv} 0", f"Ii 0 {rcv} AC 1"])
    if save:
        out.append(".save " + " ".join(save))
    out.extend(analysis if isinstance(analysis, list) else [analysis])
    out.append(".end")
    return "\n".join(out) + "\n"


def parse_raw(raw_p, mode="mag"):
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


def run(tag, netlist, mode="mag"):
    cir = HERE / f"_sw_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(HERE),
                       capture_output=True, text=True, timeout=TIMEOUT_S)
    dt = time.monotonic() - t0
    raw_p, log_p = cir.with_suffix(".raw"), cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    bad = [w for w in ("Simulation Failed", "Fatal Error", "singular matrix",
                       "Time step too small", "No AC stimulus found") if w in log_txt]
    if r.returncode != 0 or not raw_p.exists() or bad:
        raise RuntimeError(f"{tag}: rc={r.returncode} bad={bad} log_tail={log_txt[-400:]}")
    warn = [l for l in log_txt.splitlines() if l.lower().startswith("warning")]
    if warn:
        print(f"  [{tag}] WARN: {warn}", flush=True)
    return parse_raw(raw_p, mode), dt


def interp(xs, ys, xt):
    if xt <= xs[0]:
        return ys[0]
    if xt >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        if xs[j] <= xt <= xs[j + 1]:
            t = (math.log(xt) - math.log(xs[j])) / (math.log(xs[j + 1]) - math.log(xs[j]))
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(d):
    fs, ms = d["frequency"], d["v(out_10m)"]
    m1k = interp(fs, ms, 1e3)
    av = 20 * math.log10(m1k)
    err10 = 20 * math.log10(interp(fs, ms, 10e6)) - av
    hi1 = max(m for f, m in zip(fs, ms) if 100e3 <= f <= 30e6)
    hi2 = max(m for f, m in zip(fs, ms) if 30e6 <= f <= 300e6)
    thr = m1k / math.sqrt(2)
    f_hi = fs[-1]
    for j in range(len(fs) - 1):
        if fs[j] >= 1e3 and ms[j] >= thr and ms[j + 1] < thr:
            t = (thr - ms[j]) / (ms[j + 1] - ms[j])
            f_hi = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
            break
    return {"av_db": round(av, 3), "f_hi_mhz": round(f_hi / 1e6, 3),
            "err10_db": round(err10, 3), "pk_mid_db": round(20 * math.log10(hi1) - av, 3),
            "pk_hf_db": round(20 * math.log10(hi2) - av, 2)}


def unwrap(ph):
    out = [ph[0]]
    for p in ph[1:]:
        d = p - out[-1]
        while d > 180:
            d -= 360
        while d < -180:
            d += 360
        out.append(out[-1] + d)
    return out


def tian(tag, loop="U5", **kw):
    kw = dict(kw)
    kw["v2"] = "V2 VIN 0 0"
    kw["tian_loop"] = loop
    _, rcv, drv = TIAN_LOOPS[loop]
    rv, dr = rcv.lower(), drv.lower()
    dv, _ = run(tag + "_tV", build(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                   analysis=".ac dec 80 100 300Meg", **kw), mode="complex")
    di, _ = run(tag + "_tI", build(tian="I", save=[f"V({rcv})", "I(Vi)"],
                                   analysis=".ac dec 80 100 300Meg", **kw), mode="complex")
    fs = dv["frequency"]
    mag_db, raw_ph = [], []
    for v1, i1, v2, i2 in zip(dv[f"v({rv})"], dv["i(vi)"], di[f"v({rv})"], di["i(vi)"]):
        s = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -s / (1.0 + s) if abs(1.0 + s) > 1e-30 else complex(1e30, 0)
        mag_db.append(20 * math.log10(max(abs(t), 1e-30)))
        raw_ph.append(math.degrees(cmath.phase(t)))
    ph = unwrap(raw_ph)
    k1 = min(range(len(fs)), key=lambda k: abs(fs[k] - 1e3))
    while ph[k1] >= 180:
        ph = [p - 360 for p in ph]
    while ph[k1] < -180:
        ph = [p + 360 for p in ph]
    simple = 20 * math.log10(max(abs(dv[f"v({dr})"][k1] / dv[f"v({rv})"][k1]), 1e-30))
    ugf = pm = gm = None
    for j in range(len(fs) - 1):
        if fs[j] >= 1e3 and mag_db[j] >= 0 > mag_db[j + 1]:
            t = -mag_db[j] / (mag_db[j + 1] - mag_db[j])
            ugf = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
            pm = 180 + ph[j] + t * (ph[j + 1] - ph[j])
            break
    for j in range(len(fs) - 1):
        if fs[j] >= 10e3 and ph[j] >= -180 > ph[j + 1]:
            t = (-180 - ph[j]) / (ph[j + 1] - ph[j])
            gm = -(mag_db[j] + t * (mag_db[j + 1] - mag_db[j]))
            break
    return {"t1k_db": round(mag_db[k1], 2), "selfchk_db": round(mag_db[k1] - simple, 3),
            "ugf_mhz": round(ugf / 1e6, 3) if ugf else None,
            "pm_deg": round(pm, 2) if pm is not None else None,
            "gm_db": round(gm, 2) if gm is not None else None}


def variant(tag, **kw):
    ac_d, dt1 = run(tag + "_ac", build(save=["V(OUT_10M)"], analysis=".ac dec 80 1 300Meg", **kw))
    a = ac_metrics(ac_d)
    t = tian(tag, **kw)
    row = {"tag": tag, **{k: v for k, v in kw.items() if k in ("c2", "c55", "cff")}, **a, **t}
    print(f"{tag:24s} f_hi={a['f_hi_mhz']:7.3f} err10={a['err10_db']:+7.3f} "
          f"pkMid={a['pk_mid_db']:+7.3f} UGF={t['ugf_mhz'] or -1:7.3f} "
          f"PM={t['pm_deg'] if t['pm_deg'] is not None else 'None':>7} "
          f"GM={t['gm_db'] if t['gm_db'] is not None else 'nocross':>8} "
          f"chk={t['selfchk_db']:+.3f}", flush=True)
    return row


def main():
    rows = []
    print("== baseline reproduction (expect PM=37.11@Rs0 / 36.01@Rs50, pkMid=+2.585, f_hi=17.530) ==", flush=True)
    rows.append(variant("SHG_base"))
    print("== S1: C2 fallback sizing ==", flush=True)
    for c2 in ("4.45pF", "5.35pF", "6.55pF"):
        rows.append(variant(f"S1_C2_{c2}", c2=c2))
    print("== S2: C55 sweep @ C2=3.65p ==", flush=True)
    for c55 in ("12pF", "15pF", "18pF", "22pF"):
        rows.append(variant(f"S2_C55_{c55}", c55=c55))
    print("== S3: Cff N014->VO1- @ C2=3.65p C55=10p ==", flush=True)
    for cff in ("0.5pF", "1pF", "2pF", "4pF", "8pF"):
        rows.append(variant(f"S3_Cff_{cff}", cff=cff))

    cand = [r for r in rows if r["tag"].startswith(("S2", "S3")) and r["pm_deg"] is not None]
    ok_bw = [r for r in cand if r["f_hi_mhz"] >= 11.5]
    best_pm = max(ok_bw, key=lambda r: r["pm_deg"]) if ok_bw else max(cand, key=lambda r: r["pm_deg"])
    best_pk = min(cand, key=lambda r: r["pk_mid_db"])
    print("== S4: combos ==", flush=True)
    combos = []
    if best_pm["tag"].startswith("S2"):
        combos.append({"c55": best_pm["c55"], "c2": "4.45pF"})
        if best_pk["tag"].startswith("S3"):
            combos.append({"c55": best_pm["c55"], "cff": best_pk["cff"]})
    else:
        combos.append({"cff": best_pm["cff"], "c2": "4.45pF"})
        if best_pk["tag"].startswith("S2"):
            combos.append({"cff": best_pm["cff"], "c55": best_pk["c55"]})
    seen = set()
    for cb in combos:
        key = tuple(sorted(cb.items()))
        if key in seen:
            continue
        seen.add(key)
        lbl = "_".join(f"{k}{v}" for k, v in cb.items())
        rows.append(variant(f"S4_{lbl}", **cb))

    out = HERE / "RESULTS.md"
    hdr = "| variant | C2 | C55 | Cff | f_hi (MHz) | err@10M (dB) | pkMid (dB) | pkHF (dB) | UGF (MHz) | PM (deg) | GM (dB) | selfchk (dB) |"
    sep = "| :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: |"
    lines = ["# SHG corner C-plan sweep (scratch, repo untouched)", "",
             "Corner: v13 SHG (BETA=55.6m VTO=-600m, 0C, C10/C16=0.2pF), Rs=50, scope loads 1M//115pF.",
             "Baseline target: PM=37.11@Rs0 (signoff convention) / 36.01@Rs50, pkMid=+2.585, f_hi=17.530.", "", hdr, sep]
    for r in rows:
        lines.append(f"| {r['tag']} | {r.get('c2', '3.65p')} | {r.get('c55', '10p')} | {r.get('cff', '-')} | "
                     f"{r['f_hi_mhz']} | {r['err10_db']:+.3f} | {r['pk_mid_db']:+.3f} | {r['pk_hf_db']:+.2f} | "
                     f"{r['ugf_mhz']} | {r['pm_deg']} | {r['gm_db'] if r['gm_db'] is not None else 'nocross'} | {r['selfchk_db']:+.3f} |")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}", flush=True)


if __name__ == "__main__":
    main()