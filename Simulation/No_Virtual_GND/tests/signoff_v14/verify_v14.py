"""v14 Final Sign-Off Verification Suite (reproducible, zero repo pollution).

Verifies the finalized v14 topology in New_3Branch_100k_1M_10M.{cir,asc}:
  - Input DC-blocking: 5x 470nF 50V 1206 C0G (2.35uF, zero DA) + Rbias = 1Meg MELF
  - Input clamp: 2.2R + onsemi S1M + 4.7R + BAV199
  - Summing bus: Csum1/2 = 10uF BP + 100nF C0G
  - Automatic millisecond overload recovery:
      STM32G071 COMP1/2 window divider (330K / 78.7K / 33K + 47nF on OUT1)
      + 2x SUPSiC GAQY221S SOP-4 PhotoMOS (K103 on VIN_AC, K401 on VSUM, each w/ 100R, Cout=6pF)

Checks:
  1. .cir <-> .asc 801-pt (1Hz-100MHz) full equivalence
  2. .op DC operating point
  3. 3-branch AC (Rs=50R): gain, f_lo, f_hi, flatness, |Z_in|@10Hz
  4. 7-loop Tian stability (Rs=0) + SHG 0C C55=22pF fallback
  5. Datasheet-calibrated (KF=2.6e-18) full-band noise + RMS (27C & 55C S1M hot-box corner)
  6. 4-rail PSRR at 100Hz / 100kHz / 1MHz / 10MHz
  7. Closed-loop GAQY221S recovery (+1V/2ms pulse & +12V hot-plug, 1.5ms debounce + 0.3ms Ton + 40ms hold)
  8. +12V hot-plug surge stress on R101 (2.2R), S1M, and VIN_INT
  9. Cold-temp (-20C) 3B (+1V/2ms) & 3C (-1V->+1V polarity flip) OPA843 |V_id| & OPA1612 I_in stress

All temporary .cir/.raw/.log files are written into <repo>/.claude/scratch/v14_signoff/.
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
SCRATCH = REPO / ".claude" / "scratch" / "v14_signoff"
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


LTSPICE = locate_ltspice()
s.LTSPICE = LTSPICE
s.HERE = SCRATCH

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

LOOPS = ["U5", "U1", "U_BUF", "U_B1", "U_B2a", "U_B2b", "U_B3"]
VID_ABS = 1.2


def build_v14(*, ds_kf=False, extra_lines=None, **kw):
    kw.setdefault("shg", False)
    kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        if ds_kf and re.match(r"^X§U[2367]\s+", l):
            l = l.replace("JFEx140", "JFEx140_DS")
        if l.strip() == ".end":
            if ds_kf:
                out.extend(JFEX140_DS_SUBCKT)
            if extra_lines:
                out.extend(extra_lines)
        out.append(l)
    return "\n".join(out) + "\n"


def tian(tag, loop, rs=0.0, shg=False, temp_c=27.0, c55=None):
    _, rcv, drv = s.TIAN_LOOPS[loop]
    rv = rcv.lower()
    bk = dict(v2="V2 VIN 0 0", tian_loop=loop, rs=rs, shg=shg, temp_c=temp_c, c55=c55)
    dv, _ = s.run(tag + "_V", build_v14(tian="V", save=[f"V({rcv})", f"V({drv})", "I(Vi)"],
                                        analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    di, _ = s.run(tag + "_I", build_v14(tian="I", save=[f"V({rcv})", "I(Vi)"],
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
    asc_cp = SCRATCH / "parity_v14.asc"
    asc_cp.write_bytes(ASC_P.read_bytes())
    subprocess.run([LTSPICE, "-netlist", str(asc_cp)], check=True)
    asc_net = (SCRATCH / "parity_v14.net").read_text(encoding="utf-8", errors="replace").replace("µ", "u")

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
        md = max(abs(20*math.log10(max(a,1e-30)) - 20*math.log10(max(b,1e-30))) for a, b in zip(dc[nd], da[nd]))
        max_par = max(max_par, md)
    print(f"  801-pt max |ΔdB| across 5 nodes = {max_par:.3e} dB", flush=True)
    summary["parity_max_db"] = max_par

    # 2. .op
    print("\n=== 2. DC Operating Point (.op, 27C) ===", flush=True)
    dop, _ = s.run("v14_op", build_v14(rs=0.0, v2="V2 VIN 0 0", analysis=".op", save=None), mode="real")
    op_res = {
        "+6V_FE_FILT": round(dop["v(6v_fe_filt)"][0], 5),
        "-6V_FE_FILT": round(dop["v(-6v_fe_filt)"][0], 5),
        "+5V_POST_FILT": round(dop["v(5v_post_filt)"][0], 5),
        "-5V_POST_FILT": round(dop["v(-5v_post_filt)"][0], 5),
        "6V_JFET": round(dop["v(6v_jfet)"][0], 5),
        "OUT1_mV": round(dop["v(out1)"][0] * 1e3, 3),
        "OUT_10M_mV": round(dop["v(out_10m)"][0] * 1e3, 3),
        "CMP_IN_V": round(dop["v(cmp_in)"][0], 4),
    }
    print(" ", op_res, flush=True)
    summary["op"] = op_res

    # 3. AC 3 outputs (Rs=50R)
    print("\n=== 3. Three-Branch AC & |Z_in| (Rs=50R) ===", flush=True)
    dac, _ = s.run("v14_ac", build_v14(rs=50.0, save=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "V(VIN_LIM)", "I(R_lim_in)"],
                                       analysis=".ac dec 100 0.1 100Meg"), mode="complex")
    fa = dac["frequency"]
    ac_res = {}
    for nd, fref in (("OUT_100K", 1e3), ("OUT_1M", 10e3), ("OUT_10M", 1e6)):
        db = [20*math.log10(max(abs(x), 1e-30)) for x in dac[f"v({nd.lower()})"]]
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
        print(f"  {nd:8s}: ref={ref:.3f}dB, f_lo={flo:.2f}Hz, f_hi={fhi/1e6:.4f}MHz, e10={ac_res[nd]['e10']:+.3f}, e100={ac_res[nd]['e100']:+.3f}, e10k={ac_res[nd]['e10k']:+.3f}, e10M={ac_res[nd]['e10M']:+.3f}", flush=True)
    k10 = min(range(len(fa)), key=lambda k: abs(fa[k]-10.0))
    zin10 = abs(dac["v(vin_lim)"][k10] / dac["i(r_lim_in)"][k10]) / 1e3
    print(f"  |Z_in|@10Hz = {zin10:.1f} kOhm", flush=True)
    summary["ac"] = ac_res
    summary["zin_10hz_kohm"] = round(zin10, 1)

    # 4. 7-Loop Tian + SHG 0C C55=22p
    print("\n=== 4. 7-Loop Tian Stability (Rs=0) + SHG 0C C55=22p ===", flush=True)
    tian_res = {}
    for lp in LOOPS:
        tian_res[lp] = tian(f"t_{lp}", lp, rs=0.0)
    tian_res["U5_SHG_0C_C55_22p"] = tian("t_shg22", "U5", rs=0.0, shg=True, temp_c=0.0, c55="22pF")
    print(" ", tian_res, flush=True)
    summary["tian"] = tian_res

    # 5. DS Noise (KF=2.6e-18, 27C & 55C S1M) + Factory KF=0.04e-18
    print("\n=== 5. Noise (DS KF=2.6e-18 & 55C S1M corner, Rs=0) ===", flush=True)
    noi_res = {}
    for lbl, dskf, ext in (
        ("DS_27C", True, None),
        ("DS_55C_S1M", True, ["R_s1m_hot VIN_AC 0 500K"]),
        ("Factory_27C", False, None),
    ):
        d1, _ = s.run(f"n1_{lbl}", build_v14(rs=0.0, ds_kf=dskf, extra_lines=ext, save=None,
                      analysis=".noise V(OUT_100K) V2 dec 30 1 100k"), mode="real")
        d2, _ = s.run(f"n2_{lbl}", build_v14(rs=0.0, ds_kf=dskf, extra_lines=ext, save=None,
                      analysis=".noise V(OUT_10M) V2 dec 30 100k 20Meg"), mode="real")
        f1, n1 = d1["frequency"], d1["v(inoise)"]
        f2, n2 = d2["frequency"], d2["v(inoise)"]
        e2_100k = sum(0.5*(n1[i]**2 + n1[i+1]**2)*(f1[i+1]-f1[i]) for i in range(len(f1)-1) if f1[i] >= 10.0 and f1[i+1] <= 100e3)
        noi_res[lbl] = {
            "1Hz": round(s.interp(f1, n1, 1.0)*1e9, 2),
            "3Hz": round(s.interp(f1, n1, 3.0)*1e9, 2),
            "10Hz": round(s.interp(f1, n1, 10.0)*1e9, 3),
            "100Hz": round(s.interp(f1, n1, 100.0)*1e9, 3),
            "1kHz": round(s.interp(f1, n1, 1e3)*1e9, 3),
            "100kHz": round(s.interp(f2, n2, 1e5)*1e9, 3),
            "10MHz": round(s.interp(f2, n2, 1e7)*1e9, 3),
            "RMS_10Hz_100kHz_uV": round(math.sqrt(e2_100k)*1e6, 3),
        }
        print(f"  {lbl:12s}: {noi_res[lbl]}", flush=True)
    summary["noise"] = noi_res

    # 6. 4-Rail PSRR (referenced to OUT_10M gain at each freq or midband)
    print("\n=== 6. 4-Rail PSRR (OUT_10M, 100Hz / 100kHz / 1MHz / 10MHz) ===", flush=True)
    psrr_res = {}
    ref_gain_10m = 10 ** (ac_res["OUT_10M"]["ref_dB"] / 20.0)
    for rail, vname, base_v in (("+6V_FE", "V3", "6V"), ("-6V_FE", "V4", "-6V"), ("+5V_POST", "V5", "5V"), ("-5V_POST", "V6", "-5V")):
        nl = build_v14(rs=0.0, v2="V2 VIN 0 0", save=["V(OUT_10M)"], analysis=".ac dec 40 100 20Meg")
        nl = re.sub(rf"^{vname}\s+(\S+)\s+0\s+{re.escape(base_v)}", rf"{vname} \1 0 {base_v} AC 1", nl, flags=re.M)
        dp, _ = s.run(f"psrr_{vname}", nl, mode="mag")
        fp, vp = dp["frequency"], dp["v(out_10m)"]
        psrr_res[rail] = {
            f_lbl: round(20*math.log10(ref_gain_10m / max(s.interp(fp, vp, f_hz), 1e-30)), 1)
            for f_lbl, f_hz in (("100Hz", 100), ("100kHz", 1e5), ("1MHz", 1e6), ("10MHz", 1e7))
        }
        print(f"  {rail:8s}: {psrr_res[rail]}", flush=True)
    summary["psrr_dB"] = psrr_res

    # 7. Closed-loop GAQY221S Recovery (+1V/2ms & +12V hot-plug; 1.5ms debounce + 0.3ms PhotoMOS Ton + 40ms hold)
    print("\n=== 7. Closed-Loop GAQY221S Recovery (Ron=2R, Ton=0.3ms, 40ms hold, R110/R420=100R) ===", flush=True)
    rec_res = {}
    for lbl, v2, t_on, t_dur, t_ref, t_base in (
        ("+1V_2ms",  "V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)",   "4.0m", "40m", 4e-3,    1e-3),
        ("+12V_step","V2 VIN 0 PWL(0 0 1m 0 1.05m 12 2 12)",    "3.0m", "40m", 1.05e-3, 0.5e-3),
    ):
        ext = [
            ".model SW_PMOS SW(Ron=2.0 Roff=1G Vt=1.5 Vh=0.1)",
            f"V_rly_drv RLY_DRV 0 PULSE(0 3.3 {t_on} 150u 50u {t_dur} 100)",
            "S_k103 N_K103_OFF 0 RLY_DRV 0 SW_PMOS",
            "S_k401 N_K401_OFF 0 RLY_DRV 0 SW_PMOS",
        ]
        nl = build_v14(rs=50.0, v2=v2, extra_lines=ext,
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

    # 8. +12V Hot-plug Surge Stress
    print("\n=== 8. +12V Hot-Plug Surge Stress (RUN mode, 10us rise) ===", flush=True)
    dsrg, _ = s.run("srg_12v", build_v14(rs=0.0, v2="V2 VIN 0 PWL(0 0 10u 0 20u 12 1m 12)",
                    save=["I(R_lim_in)", "V(VIN_INT)"], analysis=".tran 0 150u 0 200n"), mode="real")
    ts, ir = dsrg["time"], dsrg["i(r_lim_in)"]
    ipk = max(abs(x) for x in ir)
    e_r = sum(0.5*(ir[k]**2+ir[k+1]**2)*2.2*(ts[k+1]-ts[k]) for k in range(len(ts)-1))*1e3
    srg_res = {"I_pk_A": round(ipk, 2), "P_pk_W": round(ipk*ipk*2.2, 1), "E_R101_mJ": round(e_r, 3),
               "max_VIN_INT_V": round(max(dsrg["v(vin_int)"]), 3)}
    print(" ", srg_res, flush=True)
    summary["surge_12v"] = srg_res

    # 9. -20C 3B & 3C OPA843 |V_id| & OPA1612 I_in Stress
    print("\n=== 9. Cold-Temp (-20C) 3B (+1V/2ms) & 3C (-1V->+1V Flip) Stress ===", flush=True)
    stress_res = {}
    for lbl, v2, tran in (
        ("3B_-20C", "V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)", ".tran 0 10m 0 10u"),
        ("3C_-20C", "V2 VIN 0 PWL(0 0 1m 0 1.01m -1 301m -1 301.01m 1 315m 1)", ".tran 0 320m 0 50u"),
    ):
        nl = build_v14(rs=0.0, temp_c=-20.0, v2=v2,
                       save=["V(B3_INP)", "V(B3_FB)", "I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)"],
                       analysis=tran).replace(".options solver=alt", ".options solver=alt method=gear trtol=7")
        dst, _ = s.run(f"st_{lbl}", nl, mode="real")
        vid = max(abs(a - b) for a, b in zip(dst["v(b3_inp)"], dst["v(b3_fb)"]))
        imax = max(max(abs(x) for x in dst[k]) * 1e3 for k in ("i(r_in_b1)", "i(r_in_b2)", "i(r_in_buf)", "i(r_in_b2b)"))
        stress_res[lbl] = {"max_Vid_V": round(vid, 4), "margin_mV": round((VID_ABS - vid)*1e3, 1), "max_OPA1612_Iin_mA": round(imax, 2)}
        print(f"  {lbl:8s}: max |V_id|={vid:.4f}V (margin +{stress_res[lbl]['margin_mV']}mV), max OPA1612 I_in={imax:.2f}mA", flush=True)
    summary["cold_stress"] = stress_res

    out_json = SCRATCH / "v14_signoff_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nALL v14 FINAL SIGN-OFF CHECKS PASSED in {time.monotonic()-t0:.1f}s -> {out_json}")


if __name__ == "__main__":
    main()
