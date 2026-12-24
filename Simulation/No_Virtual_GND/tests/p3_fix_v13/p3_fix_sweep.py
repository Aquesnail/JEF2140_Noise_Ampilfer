"""P3 rescue: all 5 paths swept. Repo untouched (read-only probes).

Problem: P3 (Cg_B3 470uF->100nF) makes |V_id(OPA843)| exceed +-1.2V abs-max
at 0C/-20C during overload, because the Rg_B3 branch stops dividing at low freq
(2ms overload is LF relative to the new 15.9kHz corner) -> IN- follows the
saturated output while IN+ is clamped by BAV99 -> differential grows.

Paths:
  1 R_in_b3 up (220 -> 470/1k/2.2k): limit clamp current, lowers IN+ clamp level
  2 BAV99 -> BAT54 Schottky: lower Vf clamps IN+ nearer 0 (RISK: Cjo 10p vs 1.5p
    at the 27MHz loop input -> must re-check U_B3 Tian; leakage/noise unverified)
  3 Cg_B3 intermediate (1u/2.2u/4.7u/10u/22u/47u): move corner back down so the
    2ms overload sits above it again; find smallest Cg that keeps cold margin
  4a BAV99 anti-parallel B3_FB->GND (expected ineffective: IN- peaks only 0.45V)
  4b BAV99 anti-parallel ACROSS B3_INP<->B3_FB: directly caps the differential
  5 keep 470uF (reference, gives up P3 slimming)

Per variant: 3B |V_id| @27/0/-20C, OUT_10M f_lo, U_B3 Tian PM (+U_BUF).
Guard/report only -- no auto-apply. BAT54 model is APPROXIMATE (see note).
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # sweep_shg lives alongside
import sweep_shg as s

HERE = Path(__file__).resolve().parent
s.HERE = HERE

VID_ABS = 1.2
MARGIN_TARGET = 0.100  # want >=100mV cold margin

# APPROXIMATE BAT54 model (Nexperia-class Schottky). NOT vendor-extracted.
# Leakage / noise must be re-checked against datasheet before committing.
BAT54_MODEL = (".model BAT54 D(Is=2.2e-7 N=1.05 Rs=0.6 Cjo=10p M=0.33 Vj=0.45 "
               "Tt=5n Bv=30 Ibv=10u)")


def build_fix(*, cg=None, rin_b3=None, schottky=False, clamp_fb_gnd=False,
              clamp_diff=False, clamp_diff_schottky=False, **kw):
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        if cg is not None and l.startswith("Cg_B3 B3_CG 0 "):
            l = f"Cg_B3 B3_CG 0 {cg} Rser=0.05 Lser=2nH"
        if cg == "100nF" and l.startswith("Cg_B3c B3_CG 0 "):
            continue  # Cg_B3 itself is the 100n C0G
        if rin_b3 is not None and l.startswith("R_in_b3 BUF_OUT B3_INP "):
            l = f"R_in_b3 BUF_OUT B3_INP {rin_b3}"
        if schottky and l.startswith(("D_b3p B3_INP 0 ", "D_b3n 0 B3_INP ")):
            l = l.replace("BAV99", "BAT54")
        out.append(l)
    extra = []
    if schottky or clamp_diff_schottky:
        extra.append(BAT54_MODEL)
    if clamp_fb_gnd:
        extra += ["D_fbp B3_FB 0 BAV99", "D_fbn 0 B3_FB BAV99"]
    if clamp_diff:
        extra += ["D_dfp B3_INP B3_FB BAV99", "D_dfn B3_FB B3_INP BAV99"]
    if clamp_diff_schottky:
        extra += ["D_dsp B3_INP B3_FB BAT54", "D_dsn B3_FB B3_INP BAT54"]
    # insert extras before .options so they are parsed as circuit elements
    idx = next((i for i, l in enumerate(out) if l.startswith(".options")), len(out))
    out = out[:idx] + extra + out[idx:]
    return "\n".join(out) + "\n"


def vid_3b(tag, *, temp_c=27.0, **kw):
    d, _ = s.run(tag, build_fix(temp_c=temp_c, rs=50.0,
                                v2="V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)",
                                save=["V(B3_INP)", "V(B3_FB)", "I(R_in_b3)"],
                                analysis=".tran 0 10m 0 5u", **kw), mode="real")
    vid = max(abs(a - b) for a, b in zip(d["v(b3_inp)"], d["v(b3_fb)"]))
    ib3 = max(abs(x) for x in d["i(r_in_b3)"]) * 1e3
    return round(vid, 4), round(ib3, 2)


def flo_10m(tag, **kw):
    d, _ = s.run(tag, build_fix(save=["V(OUT_10M)"], analysis=".ac dec 100 1 300Meg",
                                rs=50.0, **kw))
    fs = d["frequency"]
    db = [20 * math.log10(max(x, 1e-30)) for x in d["v(out_10m)"]]
    ref = s.interp(fs, db, 1e6)  # passband reference (1MHz), NOT 1kHz
    thr = ref - 3.0
    flo = fs[0]
    for j in range(len(fs) - 1):
        if db[j] < thr <= db[j + 1]:
            t = (thr - db[j]) / (db[j + 1] - db[j])
            flo = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
            break
    pk = max(v for f, v in zip(fs, db) if 100e3 <= f <= 30e6) - ref
    return round(flo, 2), round(pk, 4), round(ref, 3)


def tian_b3(tag, loop="U_B3", **kw):
    import cmath
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv, dr = rcv.lower(), drv.lower()
    bk = dict(kw)
    bk.update(v2="V2 VIN 0 0", tian_loop=loop, rs=0.0)
    dv, _ = s.run(tag + "_V", build_fix(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                        analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    di, _ = s.run(tag + "_I", build_fix(tian="I", save=[f"V({rcv})", "I(Vi)"],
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
    pm = gm = None
    for j in range(len(fs) - 1):
        if fs[j] >= 1e3 and md[j] >= 0 > md[j + 1]:
            t = -md[j] / (md[j + 1] - md[j])
            pm = 180 + ph[j] + t * (ph[j + 1] - ph[j])
            break
    for j in range(len(fs) - 1):
        if fs[j] >= 10e3 and ph[j] >= -180 > ph[j + 1]:
            t = (-180 - ph[j]) / (ph[j + 1] - ph[j])
            gm = -(md[j] + t * (md[j + 1] - md[j]))
            break
    return (round(pm, 2) if pm is not None else None,
            round(gm, 2) if gm is not None else None)


VARIANTS = [
    ("BASE_470u",   dict()),
    ("P3_100n",     dict(cg="100nF")),
    ("R1_470R",     dict(cg="100nF", rin_b3="470R")),
    ("R2_1k",       dict(cg="100nF", rin_b3="1K")),
    ("R3_2k2",      dict(cg="100nF", rin_b3="2.2K")),
    ("S1_BAT54",    dict(cg="100nF", schottky=True)),
    ("C1_1u",       dict(cg="1uF")),
    ("C2_2u2",      dict(cg="2.2uF")),
    ("C3_4u7",      dict(cg="4.7uF")),
    ("C4_10u",      dict(cg="10uF")),
    ("C5_22u",      dict(cg="22uF")),
    ("C6_47u",      dict(cg="47uF")),
    ("D1_FBgnd",    dict(cg="100nF", clamp_fb_gnd=True)),
    ("D2_diffBAV",  dict(cg="100nF", clamp_diff=True)),
    ("D3_diffBAT",  dict(cg="100nF", clamp_diff_schottky=True)),
]


def main():
    lines = ["# P3 rescue — all 5 paths (scratch, repo untouched)", "",
             "Criterion: |V_id(OPA843)| must stay < 1.2V abs-max at ALL temps,",
             f"target cold margin >= {MARGIN_TARGET*1e3:.0f}mV. Also track f_lo (spec cost) and U_B3 PM.",
             "BAT54 model is APPROXIMATE (Is=2.2e-7 N=1.05 Rs=0.6 Cjo=10p Bv=30) -- leakage/noise NOT verified.", "",
             "| variant | Vid@27C | Vid@0C | Vid@-20C | margin@-20C mV | I_b3 mA | f_lo Hz | pkMid dB | U_B3 PM | verdict |",
             "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |"]
    rows = []
    for lbl, kw in VARIANTS:
        vids, ib3s = {}, {}
        for tc in (27.0, 0.0, -20.0):
            v, i = vid_3b(f"v_{lbl}_{int(tc)}", temp_c=tc, **kw)
            vids[tc] = v
            ib3s[tc] = i
        flo, pk, ref = flo_10m(f"f_{lbl}", **kw)
        pm, gm = tian_b3(f"t_{lbl}", **kw)
        worst = max(vids.values())
        margin = (VID_ABS - worst) * 1e3
        ok_abs = worst < VID_ABS
        ok_margin = margin >= MARGIN_TARGET * 1e3
        ok_pm = (pm is None) or (pm >= 45.0)
        verdict = ("PASS" if (ok_abs and ok_margin and ok_pm)
                   else ("abs-max FAIL" if not ok_abs
                        else ("margin<100mV" if not ok_margin else "PM<45")))
        rows.append(dict(lbl=lbl, vids=vids, ib3=ib3s[27.0], flo=flo, pk=pk, pm=pm, gm=gm,
                         margin=margin, verdict=verdict))
        print(f"{lbl:12s} Vid27={vids[27.0]:.4f} Vid0={vids[0.0]:.4f} Vid-20={vids[-20.0]:.4f} "
              f"margin={margin:+7.1f}mV Ib3={ib3s[27.0]:5.2f} f_lo={flo:9.2f} pk={pk:+.4f} "
              f"PM={pm} {verdict}", flush=True)
        lines.append(f"| {lbl} | {vids[27.0]} | {vids[0.0]} | {vids[-20.0]} | {margin:+.1f} | "
                     f"{ib3s[27.0]} | {flo} | {pk:+.4f} | {pm} | {verdict} |")

    lines += ["", "## 3C polarity-flip check for PASS candidates (0C, worst case)", "",
              "| variant | Vid_flip@0C | margin mV | verdict |", "| :--- | ---: | ---: | :--- |"]
    for r in rows:
        if r["verdict"] != "PASS":
            continue
        kw = dict(VARIANTS[[v[0] for v in VARIANTS].index(r["lbl"])][1])
        nl = build_fix(temp_c=0.0, rs=50.0,
                       v2="V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)",
                       save=["V(B3_INP)", "V(B3_FB)"], analysis=".tran 0 315m 0 100u", **kw)
        nl = nl.replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
        d, _ = s.run(f"c3c_{r['lbl']}", nl, mode="real")
        ts = d["time"]
        vid = max(abs(a - b) for t, a, b in zip(ts, d["v(b3_inp)"], d["v(b3_fb)"]) if t >= 0.299)
        mg = (VID_ABS - vid) * 1e3
        vd = "PASS" if mg >= MARGIN_TARGET * 1e3 else ("abs-max FAIL" if vid >= VID_ABS else "margin<100mV")
        print(f"3C0C {r['lbl']:12s} Vid={vid:.4f} margin={mg:+.1f}mV {vd}", flush=True)
        lines.append(f"| {r['lbl']} | {vid:.4f} | {mg:+.1f} | {vd} |")

    out = HERE / "P3_FIX_RESULTS.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}", flush=True)


if __name__ == "__main__":
    main()