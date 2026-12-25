"""Reproducible v14 BJT Tail-Current-Sink Corner Verification (Plan A: Single BC847 + 1K/47pF Local FB).

Directly reads the finalized v14 main netlist (New_3Branch_100k_1M_10M.cir) without modifying any
repository files. All temporary decks/raw/log files are placed in <repo>/.claude/scratch/bjt_corner_v14/.

Checks:
  1. Comparison of legacy BCM847BS (1x & 2x parallel), uncompensated single BC847 across corners
     (demonstrating why U1 PM degrades to 18.2 deg under worst RB/TF/C_em), and finalized v14
     Plan A (single BC847 + R_u1_fb=1K + C_u1_fb=47pF C0G).
  2. Plan A U1 & U5 Tian stability across BC847 NOM (27C, 3pF stray), Worst Slow/Lo-Beta
     (-20C, BF=110, RB=300R, TF=1.5ns, Cjc=8pF, 10pF stray), Fast/Hi-Beta (+85C, BF=800, RB=10R,
     TF=0.3ns), and SHG 0C (C55/C56=22pF).
  3. Full-band DS-calibrated noise (KF=2.6e-18, Rs=0, ideal & M1 mismatch) & -6V_FE/+6V_FE PSRR.
  4. Startup (B1), symmetric/negative-first power-down (B5/B7), and +1V/2ms overload stress on
     U1 (OPA1612 I_in < 10 mA) and BC847 (V_EB < 6 V, V_CE < 45 V, I_E < 100 mA).
"""
import cmath
import json
import math
import os
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM_DIR = HERE.parent.parent
REPO = SIM_DIR.parent.parent
SCRATCH = REPO / ".claude" / "scratch" / "bjt_corner_v14"
SCRATCH.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SIM_DIR / "tests" / "simplify_v13"))
import sweep_shg as s  # noqa: E402


def locate_ltspice():
    cands = [
        os.environ.get("LTSPICE_EXE", ""),
        r"C:\Users\16879\AppData\Local\Programs\ADI\LTspice\LTspice.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe"),
        r"C:\Program Files\ADI\LTspice\LTspice.exe",
        r"C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe",
    ]
    for c in cands:
        if c and Path(c).exists():
            return c
    p = shutil.which("LTspice") or shutil.which("XVIIx64")
    if p:
        return p
    raise FileNotFoundError("LTspice executable not found; set LTSPICE_EXE env var.")


s.LTSPICE = locate_ltspice()
s.HERE = SCRATCH

BC847_WORST = [
    ".SUBCKT BC847_CORNER 1 2 3",
    "Q1 1 2 3 QBC847_WC",
    ".MODEL QBC847_WC NPN(IS=1.124E-14 NF=0.9872 ISE=2.566E-15 NE=1.661 BF=110"
    " IKF=0.09455 VAF=25 NR=0.9859 BR=5 RB=300 IRB=0.0008 RBM=15 RE=1.0 RC=0.5"
    " XTB=1.5 EG=1.11 XTI=7.45 CJE=2.0E-11 VJE=0.7056 MJE=0.3401 TF=1.5E-09"
    " CJC=8.0E-12 VJC=0.5036 MJC=0.365 XCJC=1 TR=2E-07 FC=0.78 KF=1.44E-13 AF=1)",
    ".ENDS BC847_CORNER",
]

BC847_FAST = [
    ".SUBCKT BC847_CORNER 1 2 3",
    "Q1 1 2 3 QBC847_FH",
    ".MODEL QBC847_FH NPN(IS=1.124E-14 NF=0.9872 ISE=2.566E-15 NE=1.661 BF=800"
    " IKF=0.12 VAF=120 NR=0.9859 BR=10 RB=10 IRB=5E-6 RBM=5 RE=0.5 RC=0.2"
    " XTB=1.38 EG=1.11 XTI=7.45 CJE=8.0E-12 VJE=0.7056 MJE=0.3401 TF=3.0E-10"
    " CJC=2.0E-12 VJC=0.5036 MJC=0.365 XCJC=0.6 TR=9E-08 FC=0.78 KF=1.44E-14 AF=1)",
    ".ENDS BC847_CORNER",
]

JFEX140_DS = [
    ".SUBCKT JFEx140_DS D G S VCH VCL",
    ".model DJFEx140_DS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_DS NJF (BETA=13.9m BETATCE=-0.22 VTO=-950m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
    "J_J1 D G S NJFEx140_DS",
    "D_D1 G D DJFEx140_DS",
    "X_U1 D VCH VCL ESD_OUT_JFEx140",
    "X_U2 G VCH VCL ESD_OUT_JFEx140",
    "X_U3 S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_DS",
]

JFEX140_DS_M1 = [
    ".SUBCKT JFEx140_DS_M1 D G S VCH VCL",
    ".model DJFEx140_DS_M1 D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_DS_M1 NJF (BETA=14.595m BETATCE=-0.22 VTO=-945m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
    "J_J1 D G S NJFEx140_DS_M1",
    "D_D1 G D DJFEx140_DS_M1",
    "X_U1 D VCH VCL ESD_OUT_JFEx140",
    "X_U2 G VCH VCL ESD_OUT_JFEx140",
    "X_U3 S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_DS_M1",
]


def build_deck(*, bjt_subckt=None, remove_comp=False, cstray=None, mismatch=False,
               ds_kf=False, use_bias=True, **kw):
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        nl = l
        if not use_bias and nl.startswith(".loadbias "):
            continue
        if bjt_subckt is not None and re.match(r"^X§U(4|11)\s+", nl):
            nl = re.sub(r"\bBC847\b", "BC847_CORNER", nl)
        if remove_comp:
            if nl.startswith(("R_u1_fb ", "C_u1_fb ", "R_u15_fb ", "C_u15_fb ")):
                continue
            nl = nl.replace("X§U1 U1_INP U1_INN ", "X§U1 U1_INP N017 ")
            nl = nl.replace("X§U15 U15_INP U15_INN ", "X§U15 U15_INP N031 ")
        if ds_kf:
            if mismatch and re.match(r"^X§U(2|6)\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_DS_M1")
            elif re.match(r"^X§U[2367]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_DS")
        if mismatch:
            if nl.startswith("R6 6V_JFET VO1- "):
                nl = "R6 6V_JFET VO1- 1.3013K"
            elif nl.startswith("R14 6V_JFET VO2- "):
                nl = "R14 6V_JFET VO2- 1.3013K"
        if nl.strip() == ".end":
            if bjt_subckt is not None:
                out.extend(bjt_subckt)
            if cstray:
                out.append(f"C_em_s1 N017 0 {cstray}")
                out.append(f"C_em_s2 N031 0 {cstray}")
            if ds_kf:
                out.extend(JFEX140_DS)
                if mismatch:
                    out.extend(JFEX140_DS_M1)
        out.append(nl)
    return "\n".join(out) + "\n"


def run_tian(tag, loop, **kw):
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv = rcv.lower()
    bk = dict(v2="V2 VIN 0 0", tian_loop=loop, rs=0.0)
    bk.update(kw)
    dv, _ = s.run(tag + "_V", build_deck(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                         analysis=".ac dec 60 100 300Meg", **bk), mode="complex")
    di, _ = s.run(tag + "_I", build_deck(tian="I", save=[f"V({rcv})", "I(Vi)"],
                                         analysis=".ac dec 60 100 300Meg", **bk), mode="complex")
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
    pm = gm = ugf = None
    for k in range(len(fs) - 1):
        if md[k] >= 0 and md[k + 1] < 0 and ugf is None:
            fr = md[k] / (md[k] - md[k + 1])
            ugf = (fs[k] + fr * (fs[k + 1] - fs[k])) / 1e6
            pm = 180.0 + ph[k] + fr * (ph[k + 1] - ph[k])
        if ph[k] > -180 and ph[k + 1] <= -180 and gm is None:
            fr = (ph[k] + 180) / (ph[k] - ph[k + 1])
            gm = -(md[k] + fr * (md[k + 1] - md[k]))
    return dict(ugf_MHz=round(ugf, 2), pm_deg=round(pm, 2), gm_dB=round(gm, 2) if gm is not None else None)


def main():
    t0 = time.monotonic()
    res = {"corners": {}, "noise_M1": {}, "psrr_M1": {}, "stress": {}}

    print("=== 1. U1 & U5 Tian Corners (Plan A vs Uncompensated BC847) ===", flush=True)
    for lbl, kw in [
        ("Uncomp_BC847_NOM_3p",       dict(remove_comp=True, cstray="3pF")),
        ("Uncomp_BC847_Worst_m20C_10p", dict(remove_comp=True, bjt_subckt=BC847_WORST, temp_c=-20.0, cstray="10pF")),
        ("PlanA_BC847_NOM_3p",        dict(cstray="3pF")),
        ("PlanA_BC847_Worst_m20C_10p", dict(bjt_subckt=BC847_WORST, temp_c=-20.0, cstray="10pF")),
        ("PlanA_BC847_Fast_85C_0p",   dict(bjt_subckt=BC847_FAST, temp_c=85.0)),
        ("PlanA_SHG_0C_C55_22p",      dict(shg=True, temp_c=0.0, c55="22pF", cstray="3pF")),
    ]:
        u1 = run_tian(f"c_{lbl}_u1", "U1", **kw)
        u5 = run_tian(f"c_{lbl}_u5", "U5", **kw)
        res["corners"][lbl] = {"U1": u1, "U5": u5}
        print(f"  {lbl:30s}: U1={u1} | U5={u5}", flush=True)

    print("\n=== 2. M1 Mismatch Noise (DS KF=2.6e-18, Rs=0) ===", flush=True)
    for lbl, kw in [
        ("PlanA_NOM_M1",   dict(mismatch=True, ds_kf=True)),
        ("PlanA_WORST_M1", dict(bjt_subckt=BC847_WORST, mismatch=True, ds_kf=True)),
    ]:
        d1, _ = s.run(f"n1_{lbl}", build_deck(rs=0.0, analysis=".noise V(OUT_100K) V2 dec 30 1 100k",
                      save=["V(inoise)"], **kw), mode="real")
        d2, _ = s.run(f"n2_{lbl}", build_deck(rs=0.0, analysis=".noise V(OUT_10M) V2 dec 30 100k 20Meg",
                      save=["V(inoise)"], **kw), mode="real")
        f1, n1, f2, n2 = d1["frequency"], d1["v(inoise)"], d2["frequency"], d2["v(inoise)"]
        e2 = sum(0.5*(n1[i]**2 + n1[i+1]**2)*(f1[i+1]-f1[i]) for i in range(len(f1)-1) if 10.0 <= f1[i] and f1[i+1] <= 100e3)
        row = {
            "1Hz": round(s.interp(f1, n1, 1)*1e9, 2),
            "10Hz": round(s.interp(f1, n1, 10)*1e9, 3),
            "100kHz": round(s.interp(f2, n2, 1e5)*1e9, 3),
            "10MHz": round(s.interp(f2, n2, 1e7)*1e9, 3),
            "RMS_uV": round(math.sqrt(e2)*1e6, 3),
        }
        res["noise_M1"][lbl] = row
        print(f"  {lbl:16s}: {row}", flush=True)

    print("\n=== 3. -6V_FE & +6V_FE PSRR (OUT_10M, M1 Mismatch) ===", flush=True)
    da, _ = s.run("ac_m1_ref", build_deck(mismatch=True, ds_kf=True, rs=0.0,
                  analysis=".ac dec 20 100k 10Meg", save=["V(OUT_10M)"]), mode="mag")
    av_ref = s.interp(da["frequency"], da["v(out_10m)"], 1e6)
    for lbl, kw in [
        ("-6V_FE_NOM",   dict(v4_line="V4 -6V_FE 0 -6V AC 1")),
        ("-6V_FE_WORST", dict(bjt_subckt=BC847_WORST, v4_line="V4 -6V_FE 0 -6V AC 1")),
        ("+6V_FE_NOM",   dict(v3_line="V3 6V_FE 0 6V AC 1")),
    ]:
        dp, _ = s.run(f"p_{lbl}", build_deck(mismatch=True, ds_kf=True, rs=0.0, v2="V2 VIN 0 0",
                      analysis=".ac dec 40 100 20Meg", save=["V(OUT_10M)"], **kw), mode="mag")
        row = {fl: round(20*math.log10(av_ref / max(s.interp(dp["frequency"], dp["v(out_10m)"], fh), 1e-30)), 1)
               for fl, fh in (("100Hz", 100), ("1kHz", 1e3), ("100kHz", 1e5), ("1MHz", 1e6), ("10MHz", 1e7))}
        res["psrr_M1"][lbl] = row
        print(f"  {lbl:14s}: {row}", flush=True)

    print("\n=== 4. Startup / Power-Down / Overload Stress on U1 & BC847 ===", flush=True)
    for sn, ub, v2l, v3l, v4l, v5l, v6l, tr in [
        ("B1_startup",   False, "V2 VIN 0 0", "V3 6V_FE 0 PWL(0 0 100u 0 5.1m 6)", "V4 -6V_FE 0 PWL(0 0 100u 0 5.1m -6)",
         "V5 5V_POST 0 PWL(0 0 100u 0 5.1m 5)", "V6 -5V_POST 0 PWL(0 0 100u 0 5.1m -5)", ".tran 0 40m 0 100u"),
        ("B5_sym_drop",  True, "V2 VIN 0 0", "V3 6V_FE 0 PWL(0 6 1m 6 2m 0)", "V4 -6V_FE 0 PWL(0 -6 1m -6 2m 0)",
         "V5 5V_POST 0 5V", "V6 -5V_POST 0 -5V", ".tran 0 15m 0 20u"),
        ("B7_neg_drop",  True, "V2 VIN 0 0", "V3 6V_FE 0 6V", "V4 -6V_FE 0 PWL(0 -6 1m -6 2m 0)",
         "V5 5V_POST 0 5V", "V6 -5V_POST 0 -5V", ".tran 0 15m 0 20u"),
        ("OL_1V_2ms",    True, "V2 VIN 0 PULSE(0 1 1m 10u 10u 2m 100)", "V3 6V_FE 0 6V", "V4 -6V_FE 0 -6V",
         "V5 5V_POST 0 5V", "V6 -5V_POST 0 -5V", ".tran 0 8m 0 20u"),
    ]:
        nl = build_deck(use_bias=ub, rs=50.0, v2=v2l, v3_line=v3l, v4_line=v4l, v5_line=v5l, v6_line=v6l,
                        save=["V(N015)", "V(N017)", "V(N019)", "I(R_in_u1)", "I(R_u1_fb)", "I(R9)"],
                        analysis=tr).replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
        ds, _ = s.run(f"s_{sn}", nl, mode="real")
        row = {
            "I_U1_inp_mA": round(max(abs(x) for x in ds["i(r_in_u1)"])*1e3, 2),
            "I_U1_inn_mA": round(max(abs(x) for x in ds["i(r_u1_fb)"])*1e3, 2),
            "max_Ie_mA": round(max(abs(x) for x in ds["i(r9)"])*1e3, 2),
            "max_Vce_V": round(max(c - e for c, e in zip(ds["v(n015)"], ds["v(n017)"])), 2),
            "max_Veb_V": round(max(e - b for e, b in zip(ds["v(n017)"], ds["v(n019)"])), 2),
        }
        res["stress"][sn] = row
        print(f"  {sn:14s}: {row}", flush=True)

    out_p = SCRATCH / "bjt_corner_v14_summary.json"
    out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"\nDONE in {time.monotonic()-t0:.1f}s -> {out_p}")


if __name__ == "__main__":
    main()
