"""Closure validation for SHG + C55/C56=22pF fallback (repo untouched).

Runs, all in this scratch dir:
  1. 7-loop Tian @ SHG 0C, Rs=0 (matches original signoff PM convention) for
     shipped caps (C55=10p) vs fallback (C55=22p).
  2. Noise .noise V(OUT_100K|OUT_10M) V2, Rs=0, SHG corner, both cap variants
     (model KF as-is; SHG subckt KF=0.04e-18 same as shipped lib).
  3. 100uV step @ SHG, Rs=50, both variants: OS / t_r / tail.
  4. NOM control: noise + step with C55=22p to bound the nominal-batch penalty.

Run with: python closure_shg_c55.py   (NOT -I: needs sweep_shg on sys.path)
"""
import math
from pathlib import Path
import sweep_shg as s

HERE = Path(__file__).resolve().parent
NOISE_F = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]
LOOPS = ["U5", "U1", "U_BUF", "U_B1", "U_B2a", "U_B2b", "U_B3"]


def fmt_f(f):
    if f < 1e3:
        return f"{int(f)}Hz"
    if f < 1e6:
        return f"{int(f/1e3)}kHz"
    return f"{int(f/1e6)}MHz"


def noise_row(tag, nd, **kw):
    d, dt = s.run(tag, s.build(rs=0.0, save=None,
                               analysis=f".noise V({nd}) V2 dec 30 1 20Meg", **kw), mode="real")
    vals = {fmt_f(f): round(s.interp(d["frequency"], d["v(inoise)"], f) * 1e9, 3) for f in NOISE_F}
    print(f"noise {tag:28s} {nd:9s} " + " ".join(f"{k}={v}" for k, v in vals.items()), flush=True)
    return vals


def step_row(tag, **kw):
    d, dt = s.run(tag, s.build(rs=50.0, v2="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)",
                               save=["V(OUT_10M)"], analysis=".tran 0 1.2u 0 1n", **kw), mode="real")
    ts, vs = d["time"], d["v(out_10m)"]
    pre = [v for t, v in zip(ts, vs) if t <= 90e-9]
    v0 = sum(pre) / max(1, len(pre))
    fin = [v for t, v in zip(ts, vs) if 0.90e-6 <= t <= 1.05e-6]
    vf = sum(fin) / len(fin)
    dv = vf - v0
    vpk = max((v - v0) * (1 if dv > 0 else -1) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)
    t10 = t90 = None
    for j in range(len(ts) - 1):
        if ts[j] < 95e-9:
            continue
        r0, r1 = (vs[j] - v0) / dv, (vs[j + 1] - v0) / dv
        if t10 is None and r0 <= 0.1 <= r1:
            t10 = ts[j] + (0.1 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
        if t90 is None and r0 <= 0.9 <= r1:
            t90 = ts[j] + (0.9 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
            break
    tail = max(abs(v - vf) for v in fin)  # same window as original run_step (0.90-1.05us)
    r = {"os_pct": round((vpk / abs(dv) - 1) * 100, 2),
         "tr_ns": round((t90 - t10) * 1e9, 2) if t10 and t90 else None,
         "tail_mv": round(tail * 1e3, 5)}
    print(f"step  {tag:28s} OS={r['os_pct']}% t_r={r['tr_ns']}ns tail={r['tail_mv']}mV", flush=True)
    return r


def main():
    lines = ["# SHG + C55=22pF closure validation (scratch, repo untouched)", "",
             "Tian convention: Rs=0 (matches original run_tian default used in signoff corner table).",
             "Noise: Rs=0, .noise dec 30 1 20Meg, input-referred v(inoise), SHG subckt KF=0.04e-18.", ""]

    print("== 1. 7-loop Tian: SHG shipped (C55=10p) vs fallback (C55=22p) ==", flush=True)
    lines += ["## 1. 7-loop Tian (SHG 0C, Rs=0)", "",
              "| loop | PM shipped (deg) | PM C55=22p (deg) | UGF shipped (MHz) | UGF 22p (MHz) | selfchk 22p (dB) |",
              "| :--- | ---: | ---: | ---: | ---: | ---: |"]
    for lp in LOOPS:
        t0 = s.tian(f"cl_{lp}_10p", loop=lp, rs=0.0)
        t1 = s.tian(f"cl_{lp}_22p", loop=lp, rs=0.0, c55="22pF")
        print(f"tian {lp:6s} PM10={t0['pm_deg']} PM22={t1['pm_deg']} "
              f"UGF10={t0['ugf_mhz']} UGF22={t1['ugf_mhz']} chk22={t1['selfchk_db']}", flush=True)
        lines.append(f"| {lp} | {t0['pm_deg']} | {t1['pm_deg']} | {t0['ugf_mhz']} | {t1['ugf_mhz']} | {t1['selfchk_db']:+.3f} |")

    print("== 2. Noise: SHG both variants + NOM control ==", flush=True)
    lines += ["", "## 2. Input-referred noise (nV/rtHz, Rs=0)", "",
              "| corner / caps / node | " + " | ".join(fmt_f(f) for f in NOISE_F) + " |",
              "| :--- | " + " | ".join(["---:"] * len(NOISE_F)) + " |"]
    for lbl, kw in [("SHG_C55_10p", dict()), ("SHG_C55_22p", dict(c55="22pF")),
                    ("NOM_C55_10p", dict(shg=False, temp_c=27.0)),
                    ("NOM_C55_22p", dict(shg=False, temp_c=27.0, c55="22pF"))]:
        for nd in ("OUT_100K", "OUT_10M"):
            v = noise_row(f"n_{lbl}_{nd}", nd, **kw)
            lines.append(f"| {lbl} / {nd} | " + " | ".join(f"{v[fmt_f(f)]:.3f}" for f in NOISE_F) + " |")

    print("== 3. Step: SHG both variants + NOM control ==", flush=True)
    lines += ["", "## 3. 100uV step (Rs=50)", "",
              "| corner / caps | OS (%) | t_r (ns) | tail (mV) |", "| :--- | ---: | ---: | ---: |"]
    for lbl, kw in [("SHG_C55_10p", dict()), ("SHG_C55_22p", dict(c55="22pF")),
                    ("NOM_C55_10p", dict(shg=False, temp_c=27.0)),
                    ("NOM_C55_22p", dict(shg=False, temp_c=27.0, c55="22pF"))]:
        r = step_row(f"st_{lbl}", **kw)
        lines.append(f"| {lbl} | {r['os_pct']} | {r['tr_ns']} | {r['tail_mv']} |")

    out = HERE / "CLOSURE_RESULTS.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}", flush=True)


if __name__ == "__main__":
    main()