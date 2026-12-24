"""Full verification of the cross-input BAV99 clamp fix. Repo untouched.

Fix: add anti-parallel BAV99 ACROSS OPA843 IN+ (B3_INP) <-> IN- (B3_FB).
     This directly caps the differential voltage at ~1 diode Vf, independent of
     what either input's absolute potential does. Fixes BOTH:
       (a) shipped v13 baseline cold 3C abs-max violation (~>20C, 1.2702V @0C)
       (b) P3 (Cg_B3 470u->100n) which worsened it

Variants:
  BASE        shipped v13 (no clamp, Cg 470u)      -- hazard reference
  BASE_CLAMP  shipped + clamp (Cg 470u)            -- fix for baseline hazard
  P3_CLAMP    Cg 100n + clamp                      -- fix + BOM slim
Checks:
  A. 7-loop Tian (NOM 27C, Rs=0) for all 3 variants
  B. noise spectrum OUT_100K / OUT_1M / OUT_10M (Rs=0, .noise)
  C. AC 3 outputs (Rs=50) with PASSBAND reference (avoids the 1kHz-ref artifact)
  D. 3B +1V/2ms and 3C polarity flip, temps 27/10/0/-20 C: currents + |V_id|
  E. .op rails sanity
"""
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sweep_shg lives alongside
import sweep_shg as s

HERE = Path(__file__).resolve().parent
s.HERE = HERE

LOOPS = ["U5", "U1", "U_BUF", "U_B1", "U_B2a", "U_B2b", "U_B3"]
TEMPS = [27.0, 10.0, 0.0, -20.0]
NOISE_F = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]
VID_ABS = 1.2
I_LIMIT = 10.0  # mA, project convention for OPA1612 inputs


def build(*, clamp=False, p3=False, **kw):
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        if p3:
            if l.startswith("Cg_B3 B3_CG 0 "):
                l = "Cg_B3 B3_CG 0 100nF Rser=0.02 Lser=1nH"
            elif l.startswith("Cg_B3c B3_CG 0 "):
                continue
        out.append(l)
    if clamp:
        extra = ["D_clp B3_INP B3_FB BAV99", "D_cln B3_FB B3_INP BAV99"]
        idx = next((i for i, l in enumerate(out) if l.startswith(".options")), len(out))
        out = out[:idx] + extra + out[idx:]
    return "\n".join(out) + "\n"


def tian(tag, loop, **kw):
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv, dr = rcv.lower(), drv.lower()
    bk = dict(kw)
    bk.update(v2="V2 VIN 0 0", tian_loop=loop, rs=0.0)
    dv, _ = s.run(tag + "_V", build(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                    analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    di, _ = s.run(tag + "_I", build(tian="I", save=[f"V({rcv})", "I(Vi)"],
                                    analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    fs = dv["frequency"]
    md, rp = [], []
    for v1, i1, v2, i2 in zip(dv[f"v({rv})"], dv["i(vi)"], di[f"v({rv})"], di["i(vi)"]):
        sp = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -sp / (1.0 + sp) if abs(1.0 + sp) > 1e-30 else complex(1e30, 0)
        md.append(20 * math.log10(max(abs(t), 1e-30)))
        rp.append(math.degrees(cmath.phase(t)))
    ph = s.unwrap(rp)
    k1 = min(range(len(fs)), key=lambda k: abs(fs[k] - 1e3))
    while ph[k1] >= 180:
        ph = [p - 360 for p in ph]
    while ph[k1] < -180:
        ph = [p + 360 for p in ph]
    simple = 20 * math.log10(max(abs(dv[f"v({dr})"][k1] / dv[f"v({rv})"][k1]), 1e-30))
    pm = gm = ugf = None
    for j in range(len(fs) - 1):
        if fs[j] >= 1e3 and md[j] >= 0 > md[j + 1]:
            t = -md[j] / (md[j + 1] - md[j])
            ugf = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
            pm = 180 + ph[j] + t * (ph[j + 1] - ph[j])
            break
    for j in range(len(fs) - 1):
        if fs[j] >= 10e3 and ph[j] >= -180 > ph[j + 1]:
            t = (-180 - ph[j]) / (ph[j + 1] - ph[j])
            gm = -(md[j] + t * (md[j + 1] - md[j]))
            break
    return {"pm": round(pm, 2) if pm is not None else None,
            "gm": round(gm, 2) if gm is not None else None,
            "ugf": round(ugf / 1e6, 3) if ugf else None,
            "chk": round(md[k1] - simple, 3)}


def noise(tag, nd, **kw):
    d, _ = s.run(tag, build(rs=0.0, save=None, analysis=f".noise V({nd}) V2 dec 30 1 20Meg", **kw),
                 mode="real")
    fs = d["frequency"]
    return {f: round(s.interp(fs, d["v(inoise)"], f) * 1e9, 3) for f in NOISE_F}


def ac3(tag, **kw):
    d, _ = s.run(tag, build(save=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
                            analysis=".ac dec 100 1 300Meg", rs=50.0, **kw))
    fs = d["frequency"]
    res = {}
    for nd, ref_f in (("OUT_100K", 1e3), ("OUT_1M", 1e3), ("OUT_10M", 1e6)):
        db = [20 * math.log10(max(x, 1e-30)) for x in d[f"v({nd.lower()})"]]
        ref = s.interp(fs, db, ref_f)
        thr = ref - 3.0
        flo = fs[0]
        for j in range(len(fs) - 1):
            if db[j] < thr <= db[j + 1]:
                t = (thr - db[j]) / (db[j + 1] - db[j])
                flo = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
                break
        fhi = fs[-1]
        for j in range(len(fs) - 1):
            if fs[j] >= ref_f and db[j] >= thr and db[j + 1] < thr:
                t = (thr - db[j]) / (db[j + 1] - db[j])
                fhi = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
                break
        pk = max(v for f, v in zip(fs, db) if 100e3 <= f <= 30e6) - ref
        res[nd] = {"ref_f": ref_f, "ref_db": round(ref, 3), "f_lo": round(flo, 2),
                   "f_hi_mhz": round(fhi / 1e6, 3), "pkMid": round(pk, 4),
                   "err10M": round(s.interp(fs, db, 10e6) - ref, 3)}
    return res


def stress(tag, kind, temp_c, **kw):
    if kind == "3B":
        v2 = "V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)"
        an = ".tran 0 10m 0 5u"
        t0 = None
    else:
        v2 = "V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)"
        an = ".tran 0 315m 0 100u"
        t0 = 0.299
    nl = build(temp_c=temp_c, rs=50.0, v2=v2,
               save=["V(B3_INP)", "V(B3_FB)", "I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)",
                     "I(R_in_b2b)", "I(R_in_b3)"], analysis=an, **kw)
    if kind == "3C":
        nl = nl.replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
    d, _ = s.run(tag, nl, mode="real")
    ts = d["time"]
    sel = (lambda t: t >= t0) if t0 is not None else (lambda t: True)
    vid = max(abs(a - b) for t, a, b in zip(ts, d["v(b3_inp)"], d["v(b3_fb)"]) if sel(t))
    cur = {k: round(max(abs(x) for t, x in zip(ts, d[f"i(r_in_{k})"]) if sel(t)) * 1e3, 2)
           for k in ("b1", "b2", "buf", "b2b", "b3")}
    return {"vid": round(vid, 4), "margin_mv": round((VID_ABS - vid) * 1e3, 1), **cur}


def op_rails(tag, **kw):
    d, _ = s.run(tag, build(v2="V2 VIN 0 0", save=None, analysis=".op", **kw), mode="real")
    return {n: round(d[n][0], 5) for n in ("v(6v_fe_filt)", "v(-6v_fe_filt)",
                                           "v(5v_post_filt)", "v(-5v_post_filt)", "v(6v_jfet)")}


VARIANTS = [("BASE", dict()), ("BASE_CLAMP", dict(clamp=True)), ("P3_CLAMP", dict(clamp=True, p3=True))]


def main():
    L = ["# Cross-input BAV99 clamp — full verification (scratch, repo untouched)", "",
         "Fix: anti-parallel BAV99 across OPA843 IN+ (B3_INP) <-> IN- (B3_FB).",
         "Caps differential at ~1 Vf regardless of either input's absolute potential.", ""]

    print("== E. .op rails ==", flush=True)
    L += ["## E. .op rails", "", "| variant | +6FILT | -6FILT | +5FILT | -5FILT | 6V_JFET |",
          "| :--- | ---: | ---: | ---: | ---: | ---: |"]
    for lbl, kw in VARIANTS:
        r = op_rails(f"op_{lbl}", **kw)
        print(f"OP {lbl:11s} {r}", flush=True)
        L.append(f"| {lbl} | " + " | ".join(str(v) for v in r.values()) + " |")

    print("== A. 7-loop Tian ==", flush=True)
    L += ["", "## A. 7-loop Tian (NOM 27C, Rs=0)", "",
          "| loop | BASE PM | BASE_CLAMP PM | P3_CLAMP PM | BASE UGF | CLAMP UGF | P3C UGF | P3C chk |",
          "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    tian_res = {}
    for lbl, kw in VARIANTS:
        tian_res[lbl] = {}
        for lp in LOOPS:
            t = tian(f"t_{lbl}_{lp}", lp, **kw)
            tian_res[lbl][lp] = t
            print(f"TIAN {lbl:11s} {lp:6s} PM={t['pm']} UGF={t['ugf']} GM={t['gm']} chk={t['chk']}", flush=True)
    for lp in LOOPS:
        b, c, p = (tian_res[v][lp] for v in ("BASE", "BASE_CLAMP", "P3_CLAMP"))
        L.append(f"| {lp} | {b['pm']} | {c['pm']} | {p['pm']} | {b['ugf']} | {c['ugf']} | {p['ugf']} | {p['chk']:+.3f} |")

    print("== B. noise ==", flush=True)
    L += ["", "## B. Input-referred noise (nV/rtHz, Rs=0, KF=0.04e-18 shipped)", "",
          "| variant | node | " + " | ".join(f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz") for f in NOISE_F) + " |",
          "| :--- | :--- | " + " | ".join(["---:"] * len(NOISE_F)) + " |"]
    for lbl, kw in VARIANTS:
        for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
            v = noise(f"n_{lbl}_{nd}", nd, **kw)
            print(f"NOISE {lbl:11s} {nd:9s} {v}", flush=True)
            L.append(f"| {lbl} | {nd} | " + " | ".join(f"{v[f]:.3f}" for f in NOISE_F) + " |")

    print("== C. AC 3 outputs (passband ref) ==", flush=True)
    L += ["", "## C. AC (Rs=50) — OUT_10M uses 1MHz passband ref (1kHz ref is invalid when f_lo moves)", "",
          "| variant | node | ref freq | ref dB | f_lo Hz | f_hi MHz | pkMid dB | err@10M dB |",
          "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for lbl, kw in VARIANTS:
        r = ac3(f"ac_{lbl}", **kw)
        for nd, v in r.items():
            print(f"AC {lbl:11s} {nd:9s} {v}", flush=True)
            L.append(f"| {lbl} | {nd} | {v['ref_f']:.0f} | {v['ref_db']} | {v['f_lo']} | {v['f_hi_mhz']} | {v['pkMid']:+.4f} | {v['err10M']:+.3f} |")

    print("== D. stress 3B/3C x temps ==", flush=True)
    L += ["", "## D. Overload stress: 3B (+1V/2ms) and 3C (polarity flip) x temperature", "",
          "| variant | test | temp C | \\|V_id\\| V | margin mV | I_b1 | I_b2 | I_buf | I_b2b | I_b3 | verdict |",
          "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |"]
    fails = []
    for lbl, kw in VARIANTS:
        for kind in ("3B", "3C"):
            for tc in TEMPS:
                r = stress(f"s_{lbl}_{kind}_{int(tc)}", kind, tc, **kw)
                vd = "PASS"
                if r["vid"] >= VID_ABS:
                    vd = "**ABS-MAX FAIL**"
                    fails.append((lbl, kind, tc, r["vid"]))
                elif r["margin_mv"] < 100:
                    vd = "margin<100mV"
                if max(r["b1"], r["b2"], r["buf"], r["b2b"]) > I_LIMIT:
                    vd += " / I>10mA"
                print(f"STRESS {lbl:11s} {kind} @{tc:5.0f}C Vid={r['vid']:.4f} mg={r['margin_mv']:+7.1f} "
                      f"Ib1={r['b1']} Ib2={r['b2']} Ib2b={r['b2b']} Ib3={r['b3']} {vd}", flush=True)
                L.append(f"| {lbl} | {kind} | {tc:.0f} | {r['vid']} | {r['margin_mv']:+.1f} | "
                         f"{r['b1']} | {r['b2']} | {r['buf']} | {r['b2b']} | {r['b3']} | {vd} |")

    L += ["", "## Summary", "",
          f"Abs-max violations found: {len(fails)}"]
    for f in fails:
        L.append(f"- {f[0]} {f[1]} @{f[2]:.0f}C: |V_id|={f[3]}V")

    out = HERE / "CLAMP_FULL_VERIFY.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"\nwrote {out}", flush=True)


if __name__ == "__main__":
    main()