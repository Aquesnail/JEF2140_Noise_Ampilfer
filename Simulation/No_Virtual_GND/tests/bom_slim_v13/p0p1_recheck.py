"""P0+P1 re-validation: Csum 220->47uF, bead-output tantalum->X7R+0.47R.

Repo untouched; all decks generated here with absolute .lib paths.
Variants:
  BASE      : shipped v13 (Csum=220u Rser=50m; bead bulk 22u Rser=0.3)
  P0        : Csum1/2 = 47uF BP (Rser=0.15 est, Lser=20n)
  P1        : bead bulk = 2x 4.5uF effective X7R in parallel, Rser=0.47 damping
              (100n/10n C0G stay direct to GND); 6V_JFET RC bulk -> 10u X7R Rser=20m
  P0P1      : both
  P1_nodamp : bead bulk X7R WITHOUT 0.47R (shows the resonance the resistor kills)
Checks:
  A. AC OUT_100K/OUT_1M/OUT_10M: av1k, f_lo, f_hi, err10M, pkMid (NOM 27C, Rs=50)
  B. Rail transfer peaking: each rail AC 1, *_FILT node max dB 10Hz-100MHz
  C. PSRR NOM: 4 rails x OUT_10M at 100/1k/10k/100k/1M/10M
  D. Rail DC drop: .op *_FILT voltages
  E. Overload recovery: +1V/2ms pulse, OUT_100K t_100mV / t_10mV (P1 3A method)
  F. 100uV step OS/t_r/tail (Rs=50)
"""
import math
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shg_c55_v13"))
import sweep_shg as s

HERE = Path(__file__).resolve().parent
s.HERE = HERE  # redirect deck generation to this dir

PSRR_F = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
RAILS = [("+6V_FE", "v3", "6V_FE_FILT"), ("-6V_FE", "v4", "-6V_FE_FILT"),
         ("+5V_POST", "v5", "5V_POST_FILT"), ("-5V_POST", "v6", "-5V_POST_FILT")]


def build_pp(*, csum47=False, x7r=False, damp=True, **kw):
    """Wrap s.build with post-processing of the generated netlist text."""
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    lines = txt.splitlines()
    out = []
    for l in lines:
        if csum47:
            if l.startswith("Csum1 OUT1 OUT1_AC "):
                l = "Csum1 OUT1 OUT1_AC 47uF Rser=0.15 Lser=20nH"
            elif l.startswith("Csum2 OUT2 OUT2_AC "):
                l = "Csum2 OUT2 OUT2_AC 47uF Rser=0.15 Lser=20nH"
        if x7r:
            # bead bulk: 22u Rser=0.3 -> two 4.5u X7R; damping 0.47R in series with the pair
            m = re.match(r"^(Cfilt_(?:p|n)(?:5_)?22u) (\S+) 0 22uF Rser=0\.3 Lser=2nH$", l)
            if m:
                name, node = m.group(1), m.group(2)
                if damp:
                    mid = name + "_M"
                    out.append(f"Rdamp_{name} {node} {mid} 0.47")
                    out.append(f"{name}a {mid} 0 4.5uF Rser=0.01 Lser=1nH")
                    out.append(f"{name}b {mid} 0 4.5uF Rser=0.01 Lser=1nH")
                else:
                    out.append(f"{name}a {node} 0 4.5uF Rser=0.01 Lser=1nH")
                    out.append(f"{name}b {node} 0 4.5uF Rser=0.01 Lser=1nH")
                continue
            if l.startswith("Cfilt_22u 6V_JFET 0 "):
                l = "Cfilt_22u 6V_JFET 0 10uF Rser=0.02 Lser=1nH"
        out.append(l)
    return "\n".join(out) + "\n"


def ac3(tag, **kw):
    d, _ = s.run(tag, build_pp(save=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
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
        res[nd] = {"av1k": round(av, 4), "f_lo": round(f_lo, 3), "f_hi_mhz": round(f_hi / 1e6, 3),
                   "err10": round(20 * math.log10(s.interp(fs, ms, 10e6)) - av, 3),
                   "pkMid": round(20 * math.log10(hi1) - av, 3),
                   "at10Hz": round(20 * math.log10(s.interp(fs, ms, 10.0)) - av, 4)}
    return res


def rail_xfer(tag, **kw):
    res = {}
    for rname, vkey, filt in RAILS:
        vline = {"v3": "V3 6V_FE 0 6V AC 1", "v4": "V4 -6V_FE 0 -6V AC 1",
                 "v5": "V5 5V_POST 0 5V AC 1", "v6": "V6 -5V_POST 0 -5V AC 1"}[vkey]
        k2 = dict(kw)
        k2[vkey + "_line"] = vline
        d, _ = s.run(f"{tag}_x_{vkey}", build_pp(v2="V2 VIN 0 0", save=[f"V({filt})"],
                                                 analysis=".ac dec 60 10 100Meg", **k2))
        fs, ms = d["frequency"], d[f"v({filt.lower()})"]
        db = [20 * math.log10(max(m, 1e-30)) for m in ms]
        pk = max(db)
        ipk = db.index(pk)
        res[rname] = {"pk_db": round(pk, 4), "pk_f": round(fs[ipk], 1),
                      "at100k": round(s.interp(fs, db, 100e3), 3),
                      "at1m": round(s.interp(fs, db, 1e6), 3),
                      "at10m": round(s.interp(fs, db, 10e6), 3)}
    return res


def psrr(tag, **kw):
    res = {}
    for rname, vkey, filt in RAILS:
        vline = {"v3": "V3 6V_FE 0 6V AC 1", "v4": "V4 -6V_FE 0 -6V AC 1",
                 "v5": "V5 5V_POST 0 5V AC 1", "v6": "V6 -5V_POST 0 -5V AC 1"}[vkey]
        k2 = dict(kw)
        k2[vkey + "_line"] = vline
        d, _ = s.run(f"{tag}_p_{vkey}", build_pp(v2="V2 VIN 0 0", save=["V(OUT_10M)"],
                                                 analysis=".ac dec 40 10 20Meg", **k2))
        fs, ms = d["frequency"], d["v(out_10m)"]
        res[rname] = {f"{int(f)}" if f < 1e3 else (f"{int(f/1e3)}k" if f < 1e6 else f"{int(f/1e6)}M"):
                      round(-20 * math.log10(max(s.interp(fs, ms, f), 1e-30)), 1) for f in PSRR_F}
    return res


def op_drop(tag, **kw):
    d, _ = s.run(tag, build_pp(v2="V2 VIN 0 0", save=None, analysis=".op", **kw), mode="real")
    return {n: round(d[n][0], 5) for n in ("v(6v_fe_filt)", "v(-6v_fe_filt)",
                                          "v(5v_post_filt)", "v(-5v_post_filt)", "v(6v_jfet)")}


def recovery(tag, **kw):
    # Exact P1 3A stimulus: PULSE(0 1 2m 10u 10u 2m 100), .tran 0 15 0 2m
    # pulse high 2m..4m; recovery_metrics walks BACKWARD from t_end=4.01ms
    d, _ = s.run(tag, build_pp(rs=50.0, v2="V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)",
                               save=["V(OUT_100K)", "V(OUT1)"], analysis=".tran 0 15 0 2m", **kw), mode="real")
    ts = d["time"]
    res = {}
    for nd, thr in (("out_100k", 4.5), ("out1", 5.3)):
        vs = d[f"v({nd})"]
        pre = [v for t, v in zip(ts, vs) if t <= 1.9e-3]
        base = sum(pre) / max(1, len(pre))
        t_end = 4.01e-3
        post = [(t, v - base) for t, v in zip(ts, vs) if t >= t_end]
        t_desat = t100 = t10 = None
        for t, dv in reversed(post):
            if t_desat is None and abs(dv) >= thr:
                t_desat = t - t_end
            if t100 is None and abs(dv) >= 0.100:
                t100 = t - t_end
            if t10 is None and abs(dv) >= 0.010:
                t10 = t - t_end
        def fmt(x):
            if x is None:
                return 0.0
            return ">15" if x > 14.9 else round(x, 3)
        res[nd] = {"desat": fmt(t_desat), "t100": fmt(t100), "t10": fmt(t10)}
    return res


def step(tag, **kw):
    d, _ = s.run(tag, build_pp(rs=50.0, v2="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)",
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
    return {"os": round((vpk / abs(dv) - 1) * 100, 2),
            "tr_ns": round((t90 - t10) * 1e9, 2) if t10 and t90 else None,
            "tail_mv": round(max(abs(v - vf) for v in fin) * 1e3, 5)}


def main():
    variants = [("BASE", dict()), ("P0", dict(csum47=True)),
                ("P1", dict(x7r=True)), ("P0P1", dict(csum47=True, x7r=True)),
                ("P1_nodamp", dict(x7r=True, damp=False))]
    lines = ["# P0+P1 re-validation (scratch, repo untouched)", "",
             "P0: Csum1/2 220uF->47uF BP (Rser 0.15 est). P1: bead bulk 22u tantalum(Rser0.3) ->",
             "2x4.5uF eff X7R + 0.47R series damping; 6V_JFET bulk 22u->10u X7R. NOM 27C.", ""]

    print("== A. AC 3 outputs ==", flush=True)
    lines += ["## A. AC (Rs=50)", "", "| variant | node | av1k dB | f_lo Hz | f_hi MHz | err@10M | pkMid | 10Hz rel dB |",
              "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for lbl, kw in variants[:4]:
        r = ac3(f"ac_{lbl}", **kw)
        for nd, v in r.items():
            print(f"AC {lbl:9s} {nd:9s} {v}", flush=True)
            lines.append(f"| {lbl} | {nd} | {v['av1k']} | {v['f_lo']} | {v['f_hi_mhz']} | {v['err10']:+.3f} | {v['pkMid']:+.3f} | {v['at10Hz']:+.4f} |")

    print("== B. Rail transfer peaking ==", flush=True)
    lines += ["", "## B. Rail -> *_FILT transfer (AC 1 on rail)", "",
              "| variant | rail | pk dB | pk freq Hz | 100k dB | 1M dB | 10M dB |",
              "| :--- | :--- | ---: | ---: | ---: | ---: | ---: |"]
    for lbl, kw in variants:
        r = rail_xfer(f"xf_{lbl}", **kw)
        for rn, v in r.items():
            print(f"XF {lbl:9s} {rn:9s} {v}", flush=True)
            lines.append(f"| {lbl} | {rn} | {v['pk_db']:+.4f} | {v['pk_f']} | {v['at100k']:+.3f} | {v['at1m']:+.3f} | {v['at10m']:+.3f} |")

    print("== C. PSRR NOM OUT_10M ==", flush=True)
    lines += ["", "## C. PSRR (dB, OUT_10M, NOM)", "",
              "| variant | rail | 100 | 1k | 10k | 100k | 1M | 10M |",
              "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for lbl, kw in [("BASE", dict()), ("P0P1", dict(csum47=True, x7r=True))]:
        r = psrr(f"ps_{lbl}", **kw)
        for rn, v in r.items():
            print(f"PSRR {lbl:9s} {rn:9s} {v}", flush=True)
            lines.append(f"| {lbl} | {rn} | " + " | ".join(str(v[k]) for k in ("100", "1k", "10k", "100k", "1M", "10M")) + " |")

    print("== D. Rail DC drop ==", flush=True)
    lines += ["", "## D. .op rail voltages", "", "| variant | +6FILT | -6FILT | +5FILT | -5FILT | 6V_JFET |",
              "| :--- | ---: | ---: | ---: | ---: | ---: |"]
    for lbl, kw in [("BASE", dict()), ("P0P1", dict(csum47=True, x7r=True))]:
        r = op_drop(f"op_{lbl}", **kw)
        print(f"OP {lbl:9s} {r}", flush=True)
        lines.append(f"| {lbl} | " + " | ".join(str(r[n]) for n in ("v(6v_fe_filt)", "v(-6v_fe_filt)", "v(5v_post_filt)", "v(-5v_post_filt)", "v(6v_jfet)")) + " |")

    print("== E. Overload recovery +1V/2ms (P1 3A exact) ==", flush=True)
    lines += ["", "## E. +1V/2ms overload recovery (PULSE 2m..4m, backward walk from 4.01ms)", "",
              "| variant | node | t_desat (s) | t_100mV (s) | t_10mV (s) |", "| :--- | :--- | ---: | ---: | ---: |"]
    for lbl, kw in [("BASE", dict()), ("P0", dict(csum47=True)), ("P0P1", dict(csum47=True, x7r=True))]:
        r = recovery(f"rc2_{lbl}", **kw)
        for nd, v in r.items():
            print(f"REC {lbl:9s} {nd:9s} {v}", flush=True)
            lines.append(f"| {lbl} | {nd} | {v['desat']} | {v['t100']} | {v['t10']} |")

    print("== F. 100uV step ==", flush=True)
    lines += ["", "## F. 100uV step (Rs=50)", "", "| variant | OS % | t_r ns | tail mV |",
              "| :--- | ---: | ---: | ---: |"]
    for lbl, kw in [("BASE", dict()), ("P0P1", dict(csum47=True, x7r=True))]:
        r = step(f"st_{lbl}", **kw)
        print(f"STEP {lbl:9s} {r}", flush=True)
        lines.append(f"| {lbl} | {r['os']} | {r['tr_ns']} | {r['tail_mv']} |")

    out = HERE / "P0P1_RESULTS.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}", flush=True)


if __name__ == "__main__":
    main()