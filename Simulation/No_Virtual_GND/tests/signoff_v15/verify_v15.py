"""v15 Final Sign-Off Verification Suite (reproducible, zero repo pollution).

Verifies the finalized v15 topology in New_3Branch_100k_1M_10M.{cir,asc}:
  - Front-end (v14 Plan A + v15 BOM refinements):
      * 5x 470nF 50V 1206 C0G (2.35uF) + Rbias = 1Meg MELF
      * Input clamp: 2.2R + onsemi S1M + 4.7R + BAV199
      * Tail current sink: single BC847C (SOT-23) + 1K/47pF local feedback
      * VG cascode gate bypass: 22uF 10V 3216 tantalum (per channel)
  - Branch 1 (v15 upgrade, BW3_180p_1n):
      * 3rd-order Butterworth active LPF utilizing U401B (second half of OPA1612):
        U401A 1st-order pole (Rf=7.9K, Cf=180pF)
        + U401B unity-gain 2nd-order Sallen-Key (R422/R423=1.43K 1% 0402, C430=2.2nF C0G, C431=560pF C0G)
        + output isolation (R407=160R 0603, C410=1nF C0G 0402)
  - Automatic millisecond overload recovery:
      * STM32G071 COMP1/2 window divider (330K / 78.7K / 33K + 47nF on OUT1)
      * 2x SUPSiC GAQY221S SOP-4 PhotoMOS (K103 on VIN_AC, K401 on VSUM, each w/ 100R, Cout=6pF)

Checks:
  1. .cir <-> .asc 801-pt (1Hz-100MHz) full equivalence
  2. .op DC operating point
  3. 3-branch AC (Rs=50R): gain, f_lo, f_hi, flatness, |Z_in|@10Hz, OUT_100K stopband & ENBW
  4. 8-loop Tian stability (Rs=0, including U_B1_SK + Cload/cold corners) + SHG 0C C55=22pF fallback
  5. Datasheet-calibrated (KF=2.6e-18) full-band noise + brick-wall & real wideband OUT_100K RMS
  6. 4-rail PSRR on OUT_10M + +/-5V_POST PSRR on OUT_100K
  7. OUT_100K 100uV step response & 5mVpk SMPS ripple suppression (500kHz / 1MHz)
  8. Closed-loop GAQY221S recovery (+1V/2ms pulse & +12V hot-plug)
  9. +12V hot-plug surge stress on R101 (2.2R), S1M, and VIN_INT
 10. Cold-temp (-20C) 3B & 3C OPA843 |V_id| & all-5 OPA1612 I_in stress (incl. U_B1_SK)

All temporary .cir/.raw/.log files are written into <repo>/.claude/scratch/v15_signoff/.
"""
import cmath
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM_DIR = HERE.parent.parent
REPO = SIM_DIR.parent.parent
CIR_P = SIM_DIR / "New_3Branch_100k_1M_10M.cir"
ASC_P = SIM_DIR / "New_3Branch_100k_1M_10M.asc"
SCRATCH = REPO / ".claude" / "scratch" / "v15_signoff"
SCRATCH.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(SIM_DIR / "tests" / "simplify_v13"))
import sweep_shg as s  # noqa: E402


def locate_ltspice():
    cands = [
        os.environ.get("LTSPICE_EXE", ""),
        r"C:\Program Files\ADI\LTspice\LTspice.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe"),
        r"C:\Users\16879\AppData\Local\Programs\ADI\LTspice\LTspice.exe",
        r"C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe",
    ]
    for c in cands:
        if c and Path(c).exists():
            return c
    p = shutil.which("LTspice") or shutil.which("XVIIx64")
    if p:
        return p
    raise FileNotFoundError("LTspice executable not found; set LTSPICE_EXE env var.")


LTSPICE = locate_ltspice()
s.LTSPICE = LTSPICE
s.HERE = SCRATCH

# Register v15 8th Tian loop (U_B1_SK unity-gain Sallen-Key stage)
s.TIAN_LOOPS["U_B1_SK"] = ("X§U_B1_SK ", "B1_SK_OUT", "B1_SK_DRV")

JFEX140_DS_SUBCKT = [
    ".SUBCKT JFEx140_DS D G S VCH VCL",
    ".model DJFEx140_DS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_DS NJF (BETA=13.9m BETATCE=-0.22 VTO=-950m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_DS",
    "D_D1         G D   DJFEx140_DS",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_DS",
]

LOOPS = ["U5", "U1", "U_BUF", "U_B1", "U_B1_SK", "U_B2a", "U_B2b", "U_B3"]
VID_ABS = 1.2


def build_v15(*, ds_kf=False, extra_lines=None, cscope_100k=None, **kw):
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        if ds_kf and re.match(r"^X§U[2367]\s+", l):
            l = l.replace("JFEx140", "JFEx140_DS")
        if cscope_100k is not None and l.startswith("Cscope_100k OUT_100K 0 "):
            if cscope_100k == 0:
                continue
            l = f"Cscope_100k OUT_100K 0 {cscope_100k}pF"
        if l.strip() == ".end":
            if ds_kf:
                out.extend(JFEX140_DS_SUBCKT)
            if extra_lines:
                out.extend(extra_lines)
        out.append(l)
    return "\n".join(out) + "\n"


def tian(tag, loop, rs=0.0, shg=False, temp_c=27.0, c55=None, cscope_100k=None):
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv = rcv.lower()
    bk = dict(v2="V2 VIN 0 0", tian_loop=loop, rs=rs, shg=shg, temp_c=temp_c, c55=c55, cscope_100k=cscope_100k)
    dv, _ = s.run(tag + "_V", build_v15(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                        analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    di, _ = s.run(tag + "_I", build_v15(tian="I", save=[f"V({rcv})", "I(Vi)"],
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
    return round(pm, 2) if pm is not None else None


def recovery_times(ts, ys, t_ref_end, t_base=0.5e-3, tmax_lim=1.5):
    base = s.interp(ts, ys, t_base)
    res = {}
    for nm, thr in (("100mV", 0.1), ("10mV", 0.01)):
        tl = 0.0
        for t, y in zip(reversed(ts), reversed(ys)):
            if t <= t_ref_end:
                break
            if abs(y - base) > thr:
                tl = t - t_ref_end
                break
        res[nm] = f">{tmax_lim:.1f}s" if tl >= tmax_lim - t_ref_end - 0.02 else f"{tl*1e3:.1f}ms"
    return res


def main():
    t0 = time.monotonic()
    summary = {}

    # 1. .cir <-> .asc 801-pt parity
    print("=== 1. .cir <-> .asc 801-pt Equivalence (1Hz-100MHz) ===", flush=True)
    asc_cp = SCRATCH / "parity_v15.asc"
    asc_cp.write_bytes(ASC_P.read_bytes())
    subprocess.run([LTSPICE, "-netlist", str(asc_cp)], check=True)
    asc_net = (SCRATCH / "parity_v15.net").read_text(encoding="utf-8", errors="replace").replace("µ", "u")

    def prep_ac(net_txt):
        out = []
        for l in net_txt.splitlines():
            if re.match(r"^\.(ac|op|tran|noise|meas|loadbias|backanno)\b", l.strip(), re.I):
                continue
            if l.strip().lower().startswith(".lib ") and "standard." not in l.lower():
                fn = l.strip().split()[-1].split("\\")[-1].split("/")[-1]
                l = f".lib {REPO / 'Simulation' / 'models' / fn}"
            if l.strip().lower() == ".end":
                out += [".options solver=alt", f".loadbias {SIM_DIR / 'pm6_pm5_bias_named.txt'}",
                        ".ac dec 100 1 100Meg",
                        ".save V(OUT1) V(VSUM) V(OUT_100K) V(OUT_1M) V(OUT_10M)"]
            out.append(l)
        return "\n".join(out) + "\n"

    dc, _ = s.run("par_cir", prep_ac(CIR_P.read_text(encoding="utf-8")), mode="mag")
    da, _ = s.run("par_asc", prep_ac(asc_net), mode="mag")
    max_par = 0.0
    for nd in ("v(out1)", "v(vsum)", "v(out_100k)", "v(out_1m)", "v(out_10m)"):
        md = max(abs(20*math.log10(max(a, 1e-30)) - 20*math.log10(max(b, 1e-30))) for a, b in zip(dc[nd], da[nd]))
        max_par = max(max_par, md)
    print(f"  801-pt max |ΔdB| across 5 nodes = {max_par:.3e} dB", flush=True)
    summary["parity_max_db"] = max_par

    # 2. .op
    print("\n=== 2. DC Operating Point (.op, 27C) ===", flush=True)
    dop, _ = s.run("v15_op", build_v15(rs=0.0, v2="V2 VIN 0 0", analysis=".op", save=None), mode="real")
    op_res = {
        "+6V_FE_FILT": round(dop["v(6v_fe_filt)"][0], 5),
        "-6V_FE_FILT": round(dop["v(-6v_fe_filt)"][0], 5),
        "+5V_POST_FILT": round(dop["v(5v_post_filt)"][0], 5),
        "-5V_POST_FILT": round(dop["v(-5v_post_filt)"][0], 5),
        "6V_JFET": round(dop["v(6v_jfet)"][0], 5),
        "OUT1_mV": round(dop["v(out1)"][0] * 1e3, 3),
        "OUT_100K_mV": round(dop["v(out_100k)"][0] * 1e3, 3),
        "OUT_10M_mV": round(dop["v(out_10m)"][0] * 1e3, 3),
        "CMP_IN_V": round(dop["v(cmp_in)"][0], 4),
    }
    print(" ", op_res, flush=True)
    summary["op"] = op_res

    # 3. AC 3 outputs (Rs=50R) + OUT_100K Butterworth stopband & ENBW
    print("\n=== 3. Three-Branch AC, OUT_100K Stopband/ENBW & |Z_in| (Rs=50R) ===", flush=True)
    dac, _ = s.run("v15_ac", build_v15(rs=50.0, save=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "V(VIN_LIM)", "I(R_lim_in)"],
                                       analysis=".ac dec 100 0.1 100Meg"), mode="complex")
    fa = dac["frequency"]
    ac_res = {}
    for nd, fref in (("OUT_100K", 1e3), ("OUT_1M", 10e3), ("OUT_10M", 1e6)):
        mags = [abs(x) for x in dac[f"v({nd.lower()})"]]
        db = [20*math.log10(max(m, 1e-30)) for m in mags]
        ref = s.interp(fa, db, fref)
        flo = next(math.exp(math.log(fa[j]) + (ref-3-db[j])/(db[j+1]-db[j])*(math.log(fa[j+1])-math.log(fa[j])))
                   for j in range(len(fa)-1) if db[j] < ref-3 <= db[j+1])
        fhi = next(math.exp(math.log(fa[j]) + (ref-3-db[j])/(db[j+1]-db[j])*(math.log(fa[j+1])-math.log(fa[j])))
                   for j in range(len(fa)-1) if fa[j] >= fref and db[j] >= ref-3 > db[j+1])
        ac_res[nd] = {
            "ref_dB": round(ref, 3), "f_lo_Hz": round(flo, 2), "f_hi_MHz": round(fhi/1e6, 4),
            "e10": round(s.interp(fa, db, 10)-ref, 3),
            "e100": round(s.interp(fa, db, 100)-ref, 3),
            "e10k": round(s.interp(fa, db, 10e3)-ref, 3),
            "e10M": round(s.interp(fa, db, 10e6)-ref, 3),
        }
        if nd == "OUT_100K":
            g0 = 10 ** (ref / 20.0)
            pk_pb = max(d - ref for f, d in zip(fa, db) if 100 <= f <= 100e3)
            max_hf = max(d - ref for f, d in zip(fa, db) if f >= 10e6)
            enbw = sum(0.5*((mags[i]/g0)**2 + (mags[i+1]/g0)**2)*(fa[i+1]-fa[i])
                       for i in range(len(fa)-1) if fa[i] >= 10.0 and fa[i+1] <= 100e6)
            ac_res[nd].update({
                "pkPB_dB": round(pk_pb, 3),
                "e50k": round(s.interp(fa, db, 50e3)-ref, 3),
                "e200k": round(s.interp(fa, db, 200e3)-ref, 2),
                "e500k": round(s.interp(fa, db, 500e3)-ref, 2),
                "e1M": round(s.interp(fa, db, 1e6)-ref, 2),
                "max_gt10M": round(max_hf, 2),
                "ENBW_kHz": round(enbw/1e3, 2),
            })
        print(f"  {nd:8s}: ref={ref:.3f}dB, f_lo={flo:.2f}Hz, f_hi={fhi/1e6:.4f}MHz, e10={ac_res[nd]['e10']:+.3f}, e100={ac_res[nd]['e100']:+.3f}, e10k={ac_res[nd]['e10k']:+.3f}, e10M={ac_res[nd]['e10M']:+.3f}", flush=True)
    b1 = ac_res["OUT_100K"]
    print(f"  OUT_100K BW3: pkPB={b1['pkPB_dB']:+.3f}dB, e50k={b1['e50k']:+.3f}dB, e200k={b1['e200k']:+.2f}dB, e500k={b1['e500k']:+.2f}dB, e1M={b1['e1M']:+.2f}dB, max>10M={b1['max_gt10M']:+.2f}dB, ENBW={b1['ENBW_kHz']:.2f}kHz", flush=True)
    k10 = min(range(len(fa)), key=lambda k: abs(fa[k]-10.0))
    zin10 = abs(dac["v(vin_lim)"][k10] / dac["i(r_lim_in)"][k10]) / 1e3
    print(f"  |Z_in|@10Hz = {zin10:.1f} kOhm", flush=True)
    summary["ac"] = ac_res
    summary["zin_10hz_kohm"] = round(zin10, 1)

    # 4. 8-Loop Tian + U_B1_SK Cload/cold corners + SHG 0C C55=22p
    print("\n=== 4. 8-Loop Tian Stability (Rs=0) + U_B1_SK Corners + SHG 0C C55=22p ===", flush=True)
    tian_res = {}
    for lp in LOOPS:
        tian_res[lp] = tian(f"t_{lp}", lp, rs=0.0)
    tian_res["U_B1_SK_0pF"] = tian("t_sk_0p", "U_B1_SK", rs=0.0, cscope_100k=0)
    tian_res["U_B1_SK_300pF"] = tian("t_sk_300p", "U_B1_SK", rs=0.0, cscope_100k=300)
    tian_res["U_B1_SK_-20C"] = tian("t_sk_m20", "U_B1_SK", rs=0.0, temp_c=-20.0)
    tian_res["U5_SHG_0C_C55_22p"] = tian("t_shg22", "U5", rs=0.0, shg=True, temp_c=0.0, c55="22pF")
    print(" ", tian_res, flush=True)
    summary["tian"] = tian_res

    # 5. DS Noise (KF=2.6e-18, 27C & 55C S1M) + Factory KF=0.04e-18 + Real Wideband OUT_100K RMS
    print("\n=== 5. Noise (DS KF=2.6e-18 & 55C S1M corner, Rs=0) + Wideband OUT_100K RMS ===", flush=True)
    noi_res = {}
    g0_100k = 10 ** (ac_res["OUT_100K"]["ref_dB"] / 20.0)
    for lbl, dskf, ext in (
        ("DS_27C", True, None),
        ("DS_55C_S1M", True, ["R_s1m_hot VIN_AC 0 500K"]),
        ("Factory_27C", False, None),
    ):
        d1, _ = s.run(f"n1_{lbl}", build_v15(rs=0.0, ds_kf=dskf, extra_lines=ext, save=None,
                      analysis=".noise V(OUT_100K) V2 dec 30 1 10Meg"), mode="real")
        d2, _ = s.run(f"n2_{lbl}", build_v15(rs=0.0, ds_kf=dskf, extra_lines=ext, save=None,
                      analysis=".noise V(OUT_10M) V2 dec 30 100k 20Meg"), mode="real")
        f1, n1, on1 = d1["frequency"], d1["v(inoise)"], d1["v(onoise)"]
        f2, n2 = d2["frequency"], d2["v(inoise)"]
        e2_100k = sum(0.5*(n1[i]**2 + n1[i+1]**2)*(f1[i+1]-f1[i]) for i in range(len(f1)-1) if f1[i] >= 10.0 and f1[i+1] <= 100e3)
        vo2_wb = sum(0.5*(on1[i]**2 + on1[i+1]**2)*(f1[i+1]-f1[i]) for i in range(len(f1)-1) if f1[i] >= 10.0 and f1[i+1] <= 10e6)
        vout_rms_mv = math.sqrt(vo2_wb) * 1e3
        rti_wb_uv = (math.sqrt(vo2_wb) / g0_100k) * 1e6
        noi_res[lbl] = {
            "1Hz": round(s.interp(f1, n1, 1.0)*1e9, 2),
            "3Hz": round(s.interp(f1, n1, 3.0)*1e9, 2),
            "10Hz": round(s.interp(f1, n1, 10.0)*1e9, 3),
            "100Hz": round(s.interp(f1, n1, 100.0)*1e9, 3),
            "1kHz": round(s.interp(f1, n1, 1e3)*1e9, 3),
            "50kHz": round(s.interp(f1, n1, 50e3)*1e9, 3),
            "100kHz": round(s.interp(f2, n2, 1e5)*1e9, 3),
            "10MHz": round(s.interp(f2, n2, 1e7)*1e9, 3),
            "RMS_brick_10Hz_100kHz_uV": round(math.sqrt(e2_100k)*1e6, 3),
            "OUT_100K_wb_10Hz_10MHz_mVrms": round(vout_rms_mv, 3),
            "OUT_100K_wb_RTI_uVrms": round(rti_wb_uv, 3),
        }
        print(f"  {lbl:12s}: {noi_res[lbl]}", flush=True)
    summary["noise"] = noi_res

    # 6. 4-Rail PSRR (OUT_10M) + +/-5V_POST PSRR (OUT_100K)
    print("\n=== 6. 4-Rail PSRR (OUT_10M & OUT_100K) ===", flush=True)
    psrr_res = {"OUT_10M": {}, "OUT_100K": {}}
    ref_gain_10m = 10 ** (ac_res["OUT_10M"]["ref_dB"] / 20.0)
    ref_gain_100k = 10 ** (ac_res["OUT_100K"]["ref_dB"] / 20.0)
    for rail, vname, base_v in (("+6V_FE", "V3", "6V"), ("-6V_FE", "V4", "-6V"), ("+5V_POST", "V5", "5V"), ("-5V_POST", "V6", "-5V")):
        nl = build_v15(rs=0.0, v2="V2 VIN 0 0", save=["V(OUT_10M)", "V(OUT_100K)"], analysis=".ac dec 40 100 20Meg")
        nl = re.sub(rf"^{vname}\s+(\S+)\s+0\s+{re.escape(base_v)}", rf"{vname} \1 0 {base_v} AC 1", nl, flags=re.M)
        dp, _ = s.run(f"psrr_{vname}", nl, mode="mag")
        fp = dp["frequency"]
        psrr_res["OUT_10M"][rail] = {
            f_lbl: round(20*math.log10(ref_gain_10m / max(s.interp(fp, dp["v(out_10m)"], f_hz), 1e-30)), 1)
            for f_lbl, f_hz in (("100Hz", 100), ("100kHz", 1e5), ("1MHz", 1e6), ("10MHz", 1e7))
        }
        psrr_res["OUT_100K"][rail] = {
            f_lbl: round(20*math.log10(ref_gain_100k / max(s.interp(fp, dp["v(out_100k)"], f_hz), 1e-30)), 1)
            for f_lbl, f_hz in (("100Hz", 100), ("100kHz", 1e5), ("1MHz", 1e6), ("10MHz", 1e7))
        }
        print(f"  {rail:8s} OUT_10M : {psrr_res['OUT_10M'][rail]}", flush=True)
        print(f"  {rail:8s} OUT_100K: {psrr_res['OUT_100K'][rail]}", flush=True)
    summary["psrr_dB"] = psrr_res

    # 7. OUT_100K 100uV Step Response & 5mVpk SMPS Ripple Suppression
    print("\n=== 7. OUT_100K 100uV Step & 5mVpk SMPS Ripple (500kHz / 1MHz) ===", flush=True)
    nl_step = build_v15(rs=50.0, v2="V2 VIN 0 PULSE(0 100u 20u 100n 100n 1m 2m)",
                        save=["V(OUT_100K)"], analysis=".tran 0 160u 0 500n").replace(
                            ".options solver=alt", ".options solver=alt method=gear trtol=7")
    dstep, _ = s.run("b1_step", nl_step, mode="real")
    ts, ys = dstep["time"], dstep["v(out_100k)"]
    y0 = s.interp(ts, ys, 15e-6)
    yf = s.interp(ts, ys, 140e-6)
    dy = yf - y0
    ypk = max(y for t, y in zip(ts, ys) if t >= 20e-6)
    os_pct = (ypk - yf) / dy * 100.0
    t10 = next(t for t, y in zip(ts, ys) if t >= 20e-6 and (y - y0) >= 0.1 * dy)
    t90 = next(t for t, y in zip(ts, ys) if t >= 20e-6 and (y - y0) >= 0.9 * dy)
    step_res = {"OS_pct": round(os_pct, 2), "tr_us": round((t90 - t10)*1e6, 2), "Vstep_mV": round(dy*1e3, 2)}
    smps_res = {}
    for f_khz, f_hz, tran_cmd in (
        (500,  500e3, ".tran 0 40u 24u 100n"),
        (1000, 1e6,   ".tran 0 30u 20u 50n"),
    ):
        nl_sm = build_v15(rs=50.0, v2=f"V2 VIN 0 SINE(0 5m {f_hz})",
                          save=["V(B1_AMP)", "V(OUT_100K)"], analysis=tran_cmd).replace(
                              ".options solver=alt", ".options solver=alt method=gear trtol=7")
        dsm, _ = s.run(f"b1_smps_{f_khz}", nl_sm, mode="real")
        v_amp = (max(dsm["v(b1_amp)"]) - min(dsm["v(b1_amp)"]))
        v_out = (max(dsm["v(out_100k)"]) - min(dsm["v(out_100k)"])) * 1e3
        smps_res[f"{f_khz}kHz"] = {"B1_AMP_Vpp": round(v_amp, 2), "OUT_100K_mVpp": round(v_out, 2)}
    print(f"  Step 100uV: {step_res} | SMPS 5mVpk: {smps_res}", flush=True)
    summary["b1_transient"] = {"step_100uV": step_res, "smps_5mVpk": smps_res}

    # 8. Closed-loop GAQY221S Recovery (+1V/2ms & +12V hot-plug)
    print("\n=== 8. Closed-Loop GAQY221S Recovery (Ron=2R, Ton=0.3ms, 40ms hold, R110/R420=100R) ===", flush=True)
    rec_res = {}
    for lbl, v2, t_on, t_dur, t_ref, t_base in (
        ("+1V_2ms",   "V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)", "4.0m", "40m", 4e-3,    1e-3),
        ("+12V_step", "V2 VIN 0 PWL(0 0 1m 0 1.05m 12 2 12)",  "3.0m", "40m", 1.05e-3, 0.5e-3),
    ):
        ext = [
            ".model SW_PMOS SW(Ron=2.0 Roff=1G Vt=1.5 Vh=0.1)",
            f"V_rly_drv RLY_DRV 0 PULSE(0 3.3 {t_on} 150u 50u {t_dur} 100)",
            "S_k103 N_K103_OFF 0 RLY_DRV 0 SW_PMOS",
            "S_k401 N_K401_OFF 0 RLY_DRV 0 SW_PMOS",
        ]
        nl = build_v15(rs=50.0, v2=v2, extra_lines=ext,
                       save=["V(OUT1)", "V(CMP_IN)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "I(R_k103_off)"],
                       analysis=".tran 0 1.2 0 200u").replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
        dr, _ = s.run(f"rec_{lbl}", nl, mode="real")
        ts = dr["time"]
        r100 = recovery_times(ts, dr["v(out_100k)"], t_ref, t_base, 1.2)
        r1m  = recovery_times(ts, dr["v(out_1m)"],   t_ref, t_base, 1.2)
        r10m = recovery_times(ts, dr["v(out_10m)"],  t_ref, t_base, 1.2)
        ik = max(abs(x) for x in dr["i(r_k103_off)"]) * 1e3
        rec_res[lbl] = {"OUT_100K": r100, "OUT_1M": r1m, "OUT_10M": r10m, "I_pk_mA": round(ik, 2)}
        print(f"  {lbl:10s}: 100K={r100} | 1M={r1m} | 10M={r10m} | I_k103_pk={ik:.2f}mA", flush=True)
    summary["recovery"] = rec_res

    # 9. +12V Hot-plug Surge Stress
    print("\n=== 9. +12V Hot-Plug Surge Stress (RUN mode, 10us rise) ===", flush=True)
    dsrg, _ = s.run("srg_12v", build_v15(rs=0.0, v2="V2 VIN 0 PWL(0 0 10u 0 20u 12 1m 12)",
                    save=["I(R_lim_in)", "V(VIN_INT)"], analysis=".tran 0 150u 0 200n"), mode="real")
    ts, ir = dsrg["time"], dsrg["i(r_lim_in)"]
    ipk = max(abs(x) for x in ir)
    e_r = sum(0.5*(ir[k]**2+ir[k+1]**2)*2.2*(ts[k+1]-ts[k]) for k in range(len(ts)-1))*1e3
    srg_res = {"I_pk_A": round(ipk, 2), "P_pk_W": round(ipk*ipk*2.2, 1), "E_R101_mJ": round(e_r, 3),
               "max_VIN_INT_V": round(max(dsrg["v(vin_int)"]), 3)}
    print(" ", srg_res, flush=True)
    summary["surge_12v"] = srg_res

    # 10. -20C 3B & 3C OPA843 |V_id| & ALL-5 OPA1612 I_in Stress (including U_B1_SK!)
    print("\n=== 10. Cold-Temp (-20C) 3B (+1V/2ms) & 3C (-1V->+1V Flip) Stress ===", flush=True)
    stress_res = {}
    for lbl, v2, tran in (
        ("3B_-20C", "V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)", ".tran 0 10m 0 10u"),
        ("3C_-20C", "V2 VIN 0 PWL(0 0 1m 0 1.01m -1 301m -1 301.01m 1 315m 1)", ".tran 0 320m 0 50u"),
    ):
        nl = build_v15(rs=0.0, temp_c=-20.0, v2=v2,
                       save=["V(B3_INP)", "V(B3_FB)", "I(R_in_b1)", "I(R_sk2)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)"],
                       analysis=tran).replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
        dst, _ = s.run(f"st_{lbl}", nl, mode="real")
        vid = max(abs(a - b) for a, b in zip(dst["v(b3_inp)"], dst["v(b3_fb)"]))
        per_in = {k: round(max(abs(x) for x in dst[k]) * 1e3, 2)
                  for k in ("i(r_in_b1)", "i(r_sk2)", "i(r_in_b2)", "i(r_in_buf)", "i(r_in_b2b)")}
        imax = max(per_in.values())
        stress_res[lbl] = {
            "max_Vid_V": round(vid, 4),
            "margin_mV": round((VID_ABS - vid)*1e3, 1),
            "max_OPA1612_Iin_mA": imax,
            "I_U_B1_SK_mA": per_in["i(r_sk2)"],
            "per_input_mA": per_in,
        }
        print(f"  {lbl:8s}: max |V_id|={vid:.4f}V (margin +{stress_res[lbl]['margin_mV']}mV), max OPA1612 I_in={imax:.2f}mA (U_B1_SK={per_in['i(r_sk2)']:.2f}mA)", flush=True)
    summary["cold_stress"] = stress_res

    out_json = SCRATCH / "v15_signoff_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Assertions for automated pass/fail
    assert max_par < 1e-6, f"Parity failed: {max_par}"
    assert all(v is not None and v >= 45.0 for k, v in tian_res.items()), f"Tian PM < 45 deg: {tian_res}"
    assert b1["e1M"] <= -60.0 and b1["max_gt10M"] <= -100.0, f"OUT_100K stopband regression: {b1}"
    assert all(v["max_Vid_V"] < 0.85 and v["max_OPA1612_Iin_mA"] < 10.0 for v in stress_res.values()), f"Cold stress exceeded: {stress_res}"

    print(f"\nALL v15 FINAL SIGN-OFF CHECKS PASSED in {time.monotonic()-t0:.1f}s -> {out_json}")


if __name__ == "__main__":
    main()
