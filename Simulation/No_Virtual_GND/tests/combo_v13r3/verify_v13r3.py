"""Reproducible verification script for v13-r3 final baseline (New_3Branch_100k_1M_10M.cir).

Runs read-only against Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.cir.
Scratch artifacts are placed in <repo>/.claude/scratch/combo_v13r3/ (gitignored).
No file deletion operations (unlink/rmtree) are performed.
"""
import cmath
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
NVG = HERE.parent.parent
REPO = NVG.parent.parent
SIMP_DIR = NVG / "tests" / "simplify_v13"
sys.path.insert(0, str(SIMP_DIR))

import sweep_shg as s  # noqa: E402

SCRATCH = REPO / ".claude" / "scratch" / "combo_v13r3"
SCRATCH.mkdir(parents=True, exist_ok=True)
s.HERE = SCRATCH

# Auto-locate LTspice executable across standard Windows install paths
for cand in (
    os.environ.get("LTSPICE_EXE", ""),
    r"C:\Program Files\ADI\LTspice\LTspice.exe",
    str(Path.home() / r"AppData\Local\Programs\ADI\LTspice\LTspice.exe"),
    r"C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe",
):
    if cand and Path(cand).exists():
        s.LTSPICE = cand
        break

LOOPS = ["U5", "U1", "U_BUF", "U_B1", "U_B2a", "U_B2b", "U_B3"]
VID_ABS = 1.2


def tian(tag, loop, rs=0.0, shg=False, temp_c=27.0, c55=None):
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv = rcv.lower()
    bk = dict(v2="V2 VIN 0 0", tian_loop=loop, rs=rs, shg=shg, temp_c=temp_c, c55=c55)
    dv, _ = s.run(tag + "_V", s.build(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                      analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    di, _ = s.run(tag + "_I", s.build(tian="I", save=[f"V({rcv})", "I(Vi)"],
                                      analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    fs = dv["frequency"]
    md, rp = [], []
    for v1, i1, v2, i2 in zip(dv[f"v({rv})"], dv["i(vi)"], di[f"v({rv})"], di["i(vi)"]):
        sp = 2 * (v1 * i2 - v2 * i1) + v1 + i2
        t = -sp / (1 + sp) if abs(1 + sp) > 1e-30 else complex(1e30, 0)
        md.append(20 * math.log10(max(abs(t), 1e-30)))
        rp.append(math.degrees(cmath.phase(t)))
    ph = s.unwrap(rp)
    k1 = min(range(len(fs)), key=lambda k: abs(fs[k] - 1e3))
    while ph[k1] >= 180:
        ph = [p - 360 for p in ph]
    while ph[k1] < -180:
        ph = [p + 360 for p in ph]
    pm = ugf = None
    for j in range(len(fs) - 1):
        if fs[j] >= 1e3 and md[j] >= 0 > md[j + 1]:
            t = -md[j] / (md[j + 1] - md[j])
            ugf = math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
            pm = 180 + ph[j] + t * (ph[j + 1] - ph[j])
            break
    return {"pm": round(pm, 2) if pm is not None else None,
            "ugf": round(ugf / 1e6, 3) if ugf else None}


def main():
    t0 = time.monotonic()
    print(f"LTspice: {s.LTSPICE}")
    print(f"Deck   : {s.SRC_CIR}")

    d_op, _ = s.run("v13r3_op", s.build(shg=False, temp_c=27.0, v2="V2 VIN 0 0", save=None, analysis=".op"), mode="real")
    print("OP:", {k: round(d_op[k][0], 5) for k in ("v(6v_fe_filt)", "v(-6v_fe_filt)", "v(5v_post_filt)", "v(-5v_post_filt)", "v(6v_jfet)")})

    d_ac, _ = s.run("v13r3_ac", s.build(shg=False, temp_c=27.0, rs=50.0,
                    save=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"], analysis=".ac dec 150 1 300Meg"), mode="mag")
    fs = d_ac["frequency"]
    for nd, rf in (("OUT_100K", 1e3), ("OUT_1M", 1e3), ("OUT_10M", 1e6)):
        db = [20 * math.log10(max(x, 1e-30)) for x in d_ac[f"v({nd.lower()})"]]
        ref = s.interp(fs, db, rf)
        thr = ref - 3.0
        flo = next((math.exp(math.log(fs[j]) + (thr - db[j]) / (db[j + 1] - db[j]) * (math.log(fs[j + 1]) - math.log(fs[j])))
                    for j in range(len(fs) - 1) if db[j] < thr <= db[j + 1]), fs[0])
        fhi = next((math.exp(math.log(fs[j]) + (thr - db[j]) / (db[j + 1] - db[j]) * (math.log(fs[j + 1]) - math.log(fs[j])))
                    for j in range(len(fs) - 1) if fs[j] >= rf and db[j] >= thr and db[j + 1] < thr), fs[-1])
        print(f"AC {nd:8s}: ref={ref:.3f}dB flo={flo:.2f}Hz fhi={fhi/1e6:.3f}MHz e10k={s.interp(fs,db,10e3)-ref:+.3f} e10M={s.interp(fs,db,10e6)-ref:+.3f}")

    for lp in LOOPS:
        print(f"TIAN {lp:6s}: {tian(f'v13r3_t_{lp}', lp)}")
    print("SHG 0C C55=22p U5:", tian("v13r3_shg22", "U5", shg=True, temp_c=0.0, c55="22pF"))

    for tc in (27.0, 0.0, -20.0):
        nl = s.build(shg=False, temp_c=tc, rs=50.0,
                     v2="V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)",
                     save=["V(B3_INP)", "V(B3_FB)", "I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)"],
                     analysis=".tran 0 315m 0 100u").replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
        ds, _ = s.run(f"v13r3_3c_{int(tc)}", nl, mode="real")
        tss = ds["time"]
        vid = max(abs(a - b) for t, a, b in zip(tss, ds["v(b3_inp)"], ds["v(b3_fb)"]) if t >= 0.299)
        imax = max(max(abs(x) for t, x in zip(tss, ds[f"i(r_in_{k})"]) if t >= 0.299) for k in ("b1", "b2", "buf", "b2b")) * 1e3
        print(f"3C @{tc:+5.1f}C: |V_id|={vid:.4f}V (margin={(VID_ABS-vid)*1e3:+.1f}mV) Imax={imax:.2f}mA")

    print(f"Done in {time.monotonic() - t0:.1f}s")


if __name__ == "__main__":
    main()
