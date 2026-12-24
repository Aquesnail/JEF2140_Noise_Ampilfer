"""P2/P3 BOM-slim validation with HARD-STOP guards. Repo untouched.

P2: 1M branch Cg_B2a/Cg_B2b 470uF -> 2.2uF (keep 100nF parallel).
P3: 10M branch Cg_B3 470uF -> 100nF C0G (remove 470uF, keep/replace 100nF).
    OPA843 is decompensated (min stable gain 12); noise-gain transition zone
    16kHz..27MHz may dip below 12 -> MUST re-check U_B3 Tian + BAV99 clamp.

HARD STOP (any hit -> abort immediately, report, do NOT continue):
  - any loop Tian PM < 30 deg
  - U_B3 GM crossing with GM < 6 dB
  - |V_id(OPA843)| > 1.2 V (abs-max) in 3B/3C
  - .op rail/node collapse or sim non-convergence

Checks per variant (BASE / P2 / P3 / P2P3):
  A. .op sanity (5 rail nodes)
  B. 7-loop Tian (NOM 27C, Rs=0 signoff convention) -- guard on each
  C. AC 3 outputs (f_lo/f_hi/err10M/pkMid) -- P3 OUT_10M f_lo shifts (spec decision)
  D. 3B short-window +1V/2ms: I_b1/b2/buf/b2b/b3 + |V_id| -- guard
  E. 3C polarity flip (-1V 300ms -> +1V): same currents + |V_id| -- guard
  F. P2 recovery: OUT_1M t_100mV/t_10mV (P1 3A method, node OUT_1M thr 4.5)
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sweep_shg lives alongside
import sweep_shg as s

HERE = Path(__file__).resolve().parent
s.HERE = HERE

LOOPS = ["U5", "U1", "U_BUF", "U_B1", "U_B2a", "U_B2b", "U_B3"]
PM_FLOOR = 30.0
GM_FLOOR = 6.0
VID_MAX = 1.2


class HardStop(Exception):
    pass


def guard(msg):
    print(f"\n!!! HARD STOP: {msg} !!!\n", flush=True)
    raise HardStop(msg)


def build_p2p3(*, p2=False, p3=False, **kw):
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        if p2:
            if l.startswith("Cg_B2a B2a_CG 0 "):
                l = "Cg_B2a B2a_CG 0 2.2uF Rser=0.05 Lser=2nH"
            elif l.startswith("Cg_B2b B2b_CG 0 "):
                l = "Cg_B2b B2b_CG 0 2.2uF Rser=0.05 Lser=2nH"
        if p3:
            if l.startswith("Cg_B3 B3_CG 0 "):
                l = "Cg_B3 B3_CG 0 100nF Rser=0.02 Lser=1nH"
            elif l.startswith("Cg_B3c B3_CG 0 "):
                # remove the parallel 100nF (Cg_B3 itself now 100nF C0G)
                continue
        out.append(l)
    return "\n".join(out) + "\n"


def op_sanity(tag, **kw):
    d, _ = s.run(tag, build_p2p3(v2="V2 VIN 0 0", save=None, analysis=".op", **kw), mode="real")
    rails = {n: d[n][0] for n in ("v(6v_fe_filt)", "v(-6v_fe_filt)", "v(5v_post_filt)",
                                  "v(-5v_post_filt)", "v(6v_jfet)")}
    exp = {"v(6v_fe_filt)": 5.99, "v(-6v_fe_filt)": -5.99, "v(5v_post_filt)": 4.99,
           "v(-5v_post_filt)": -4.99, "v(6v_jfet)": 5.86}
    for n, v in rails.items():
        if abs(v - exp[n]) > 0.3:
            guard(f".op {tag}: {n}={v:.4f} deviates >0.3V from expected {exp[n]} (bias collapse)")
    print(f"OP {tag}: " + " ".join(f"{n}={v:.4f}" for n, v in rails.items()), flush=True)
    return {n: round(v, 5) for n, v in rails.items()}


def tian_pp(tag, loop, **kw):
    """Tian using build_p2p3 (s.tian calls s.build which lacks p2/p3 kwargs)."""
    import cmath
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv, dr = rcv.lower(), drv.lower()
    base_kw = dict(kw)
    base_kw.update(v2="V2 VIN 0 0", tian_loop=loop, rs=0.0)
    dv, _ = s.run(tag + "_tV", build_p2p3(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                          analysis=".ac dec 80 100 300Meg", **base_kw), mode="complex")
    di, _ = s.run(tag + "_tI", build_p2p3(tian="I", save=[f"V({rcv})", "I(Vi)"],
                                          analysis=".ac dec 80 100 300Meg", **base_kw), mode="complex")
    fs = dv["frequency"]
    mag_db, raw_ph = [], []
    for v1, i1, v2, i2 in zip(dv[f"v({rv})"], dv["i(vi)"], di[f"v({rv})"], di["i(vi)"]):
        sp = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -sp / (1.0 + sp) if abs(1.0 + sp) > 1e-30 else complex(1e30, 0)
        mag_db.append(20 * math.log10(max(abs(t), 1e-30)))
        raw_ph.append(math.degrees(cmath.phase(t)))
    ph = s.unwrap(raw_ph)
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


def tian_all(tag, **kw):
    res = {}
    for lp in LOOPS:
        t = tian_pp(f"{tag}_{lp}", loop=lp, **kw)
        pm = t["pm_deg"]
        gm = t["gm_db"]
        if pm is not None and pm < PM_FLOOR:
            guard(f"Tian {tag}/{lp}: PM={pm} < {PM_FLOOR} deg")
        if lp == "U_B3" and gm is not None and gm < GM_FLOOR:
            guard(f"Tian {tag}/U_B3: GM={gm} dB < {GM_FLOOR} dB (decompensated OPA843 unstable)")
        res[lp] = t
        print(f"TIAN {tag:6s} {lp:6s} PM={pm} UGF={t['ugf_mhz']} GM={gm} chk={t['selfchk_db']}", flush=True)
    return res


def ac3(tag, **kw):
    d, _ = s.run(tag, build_p2p3(save=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
                                 analysis=".ac dec 80 1 300Meg", rs=50.0, **kw))
    res = {}
    for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
        fs, ms = d["frequency"], d[f"v({nd.lower()})"]
        m1k = s.interp(fs, ms, 1e3)
        av = 20 * math.log10(m1k)
        thr = m1k / math.sqrt(2)
        f_lo = fs[0]
        for j in range(len(fs) - 1, 0, -1):
            if fs[j] <= 1e3 and ms[j] >= thr and ms[j - 1] < thr:
                t = (thr - ms[j]) / (ms[j - 1] - ms[j])
                f_lo = math.exp(math.log(fs[j]) + t * (math.log(fs[j - 1]) - math.log(fs[j])))
                break
        f_hi = fs[-1]
        for j in range(len(fs) - 1):
            if fs[j] >= 1e3 and ms[j] >= thr and ms[j + 1] < thr:
                t = (thr - ms[j]) / (ms[j + 1] - ms[j])
                f_hi = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
                break
        hi1 = max(m for f, m in zip(fs, ms) if 100e3 <= f <= 30e6)
        res[nd] = {"av1k": round(av, 3), "f_lo": round(f_lo, 2), "f_hi_mhz": round(f_hi / 1e6, 3),
                   "err10": round(20 * math.log10(s.interp(fs, ms, 10e6)) - av, 3),
                   "pkMid": round(20 * math.log10(hi1) - av, 3)}
    return res


def overload_3b(tag, **kw):
    d, _ = s.run(tag, build_p2p3(rs=50.0, v2="V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)",
                                 save=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)",
                                       "I(R_in_b3)", "V(B3_INP)", "V(B3_FB)"],
                                 analysis=".tran 0 10m 0 20u", **kw), mode="real")
    vid = max(abs(a - b) for a, b in zip(d["v(b3_inp)"], d["v(b3_fb)"]))
    if vid > VID_MAX:
        guard(f"3B {tag}: |V_id(OPA843)|={vid:.4f} V > abs-max {VID_MAX} V")
    r = {k: round(max(abs(x) for x in d[f"i(r_in_{k})"]) * 1e3, 2)
         for k in ("b1", "b2", "buf", "b2b", "b3")}
    r["Vid_v"] = round(vid, 4)
    print(f"3B {tag}: {r}", flush=True)
    return r


def flip_3c(tag, **kw):
    d, _ = s.run(tag, build_p2p3(rs=50.0, options_line=".options solver=alt method=gear trtol=7",
                                 v2="V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)",
                                 save=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)",
                                       "I(R_in_b3)", "V(B3_INP)", "V(B3_FB)"],
                                 analysis=".tran 0 315m 0 100u", **kw), mode="real")
    ts = d["time"]
    vid = max(abs(a - b) for t, a, b in zip(ts, d["v(b3_inp)"], d["v(b3_fb)"]) if t >= 0.299)
    if vid > VID_MAX:
        guard(f"3C {tag}: |V_id(OPA843)|={vid:.4f} V > abs-max {VID_MAX} V (flip)")
    def pk(k):
        return round(max(abs(x) for t, x in zip(ts, d[f"i(r_in_{k})"]) if t >= 0.299) * 1e3, 2)
    r = {k: pk(k) for k in ("b1", "b2", "buf", "b2b", "b3")}
    r["Vid_flip_v"] = round(vid, 4)
    print(f"3C {tag}: {r}", flush=True)
    return r


def recovery_1m(tag, **kw):
    d, _ = s.run(tag, build_p2p3(rs=50.0, v2="V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)",
                                 save=["V(OUT_1M)"], analysis=".tran 0 15 0 2m", **kw), mode="real")
    ts, vs = d["time"], d["v(out_1m)"]
    pre = [v for t, v in zip(ts, vs) if t <= 1.9e-3]
    base = sum(pre) / max(1, len(pre))
    t_end = 4.01e-3
    post = [(t, v - base) for t, v in zip(ts, vs) if t >= t_end]
    t100 = t10 = None
    for t, dv in reversed(post):
        if t100 is None and abs(dv) >= 0.1:
            t100 = t - t_end
        if t10 is None and abs(dv) >= 0.01:
            t10 = t - t_end
    def fmt(x):
        return ">15" if (x is not None and x > 14.9) else (0.0 if x is None else round(x, 3))
    r = {"t100": fmt(t100), "t10": fmt(t10)}
    print(f"REC1M {tag}: {r}", flush=True)
    return r


def main():
    variants = [("BASE", dict()), ("P2", dict(p2=True)),
                ("P3", dict(p3=True)), ("P2P3", dict(p2=True, p3=True))]
    lines = ["# P2/P3 BOM-slim validation (scratch, repo untouched, HARD-STOP guards)", "",
             "P2: Cg_B2a/b 470u->2.2uF. P3: Cg_B3 470u->100nF C0G (OPA843 decompensated, min gain 12).",
             "Guards: PM<30 / U_B3 GM<6dB / |V_id|>1.2V / .op collapse -> abort.", ""]
    try:
        print("== A. .op sanity ==", flush=True)
        lines += ["## A. .op rails", "", "| variant | +6FILT | -6FILT | +5FILT | -5FILT | 6V_JFET |",
                  "| :--- | ---: | ---: | ---: | ---: | ---: |"]
        for lbl, kw in variants:
            r = op_sanity(f"op_{lbl}", **kw)
            lines.append(f"| {lbl} | " + " | ".join(str(r[n]) for n in
                         ("v(6v_fe_filt)", "v(-6v_fe_filt)", "v(5v_post_filt)", "v(-5v_post_filt)", "v(6v_jfet)")) + " |")

        print("== B. 7-loop Tian (guard each) ==", flush=True)
        lines += ["", "## B. 7-loop Tian (NOM 27C, Rs=0)", "",
                  "| variant | loop | PM deg | UGF MHz | GM dB | selfchk dB |",
                  "| :--- | :--- | ---: | ---: | :---: | ---: |"]
        for lbl, kw in variants:
            r = tian_all(f"t_{lbl}", **kw)
            for lp, t in r.items():
                lines.append(f"| {lbl} | {lp} | {t['pm_deg']} | {t['ugf_mhz']} | "
                             f"{t['gm_db'] if t['gm_db'] is not None else 'nocross'} | {t['selfchk_db']:+.3f} |")

        print("== C. AC 3 outputs ==", flush=True)
        lines += ["", "## C. AC (Rs=50)", "",
                  "| variant | node | av1k dB | f_lo Hz | f_hi MHz | err@10M | pkMid |",
                  "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |"]
        for lbl, kw in variants:
            r = ac3(f"ac_{lbl}", **kw)
            for nd, v in r.items():
                print(f"AC {lbl:6s} {nd:9s} {v}", flush=True)
                lines.append(f"| {lbl} | {nd} | {v['av1k']} | {v['f_lo']} | {v['f_hi_mhz']} | {v['err10']:+.3f} | {v['pkMid']:+.3f} |")

        print("== D. 3B +1V/2ms (guard |V_id|) ==", flush=True)
        lines += ["", "## D. 3B short-window +1V/2ms", "",
                  "| variant | I_b1 | I_b2 | I_buf | I_b2b | I_b3 | |V_id| V |",
                  "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for lbl, kw in variants:
            r = overload_3b(f"b_{lbl}", **kw)
            lines.append(f"| {lbl} | {r['b1']} | {r['b2']} | {r['buf']} | {r['b2b']} | {r['b3']} | {r['Vid_v']} |")

        print("== E. 3C polarity flip (guard |V_id|) ==", flush=True)
        lines += ["", "## E. 3C Csum soaked polarity flip (-1V 300ms -> +1V)", "",
                  "| variant | I_b1 | I_b2 | I_buf | I_b2b | I_b3 | |V_id| V |",
                  "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for lbl, kw in variants:
            r = flip_3c(f"c_{lbl}", **kw)
            lines.append(f"| {lbl} | {r['b1']} | {r['b2']} | {r['buf']} | {r['b2b']} | {r['b3']} | {r['Vid_flip_v']} |")

        print("== F. P2 OUT_1M recovery ==", flush=True)
        lines += ["", "## F. OUT_1M +1V/2ms recovery (P1 3A method)", "",
                  "| variant | t_100mV s | t_10mV s |", "| :--- | ---: | ---: |"]
        for lbl, kw in [("BASE", dict()), ("P2", dict(p2=True)), ("P2P3", dict(p2=True, p3=True))]:
            r = recovery_1m(f"r_{lbl}", **kw)
            lines.append(f"| {lbl} | {r['t100']} | {r['t10']} |")

        lines += ["", "## VERDICT: all guards passed, no hard stop."]
    except HardStop as e:
        lines += ["", f"## !!! HARD STOP !!! {e}", "", "Task aborted per user instruction. Remaining checks NOT run."]
        out = HERE / "P2P3_RESULTS.md"
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\nABORTED. Partial results: {out}", flush=True)
        sys.exit(2)

    out = HERE / "P2P3_RESULTS.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nALL PASSED. wrote {out}", flush=True)


if __name__ == "__main__":
    main()