"""Self-contained P1 envelope & BOM-redline simulation suite on v13 baseline.

Strictly read-only against New_3Branch_100k_1M_10M.cir, .asc, bias file, and Simulation/models/*.
Suites:
  1. Inductive lead resonance & input RC snubber damping
  2. Realistic BP non-polar electrolytic ESR sweep (Csum1/2 & Cg_B*)
  3. v13 long-window overload recovery (±1 V / 2 ms) & Csum polarity-flip stress
  4. LDO noise budget back-calculation (M1 mismatch 4-rail PSRR) & ±5V_POST ferrite-bead check
  5. Realistic hot (55 °C) low-RON (5 Ω) silicon ESD limit check (input + OPA161x)
"""
import math
import os
import re
import subprocess
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
NVG = THIS_DIR.parent.parent
MODELS_DIR = NVG.parent / "models"
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
BIAS_FILE = NVG / "pm6_pm5_bias_named.txt"
REPORT_MD = THIS_DIR / "P1_ENVELOPE_V13_RESULTS.md"

TIMEOUT_S = 180


def find_ltspice() -> str:
    for p in (
        Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
    ):
        if p.exists():
            return str(p)
    raise FileNotFoundError("LTspice.exe not found")


LTSPICE = find_ltspice()

JFEX140_DS_SUBCKT = [
    ".SUBCKT JFEx140_DS D G S VCH VCL",
    ".model DJFEx140_DS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_DS NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_DS",
    "D_D1         G D   DJFEx140_DS",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_DS",
]

JFEX140_MIS_SUBCKT = [
    ".SUBCKT JFEx140_MIS D G S VCH VCL",
    ".model DJFEx140_MIS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_MIS NJF (BETA=14.525m BETATCE=-0.22 VTO=-973m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_MIS",
    "D_D1         G D   DJFEx140_MIS",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_MIS",
]

MMBFJ309_MIS_MODEL = [
    ".model MMBFJ309_MIS NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-1.875",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
]


def load_v13_base(opa161x_lib_override=None):
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            if opa161x_lib_override and nm.lower() == "opa161x.lib":
                out.append(f".lib {opa161x_lib_override}")
            else:
                out.append(rf".lib ..\..\..\models\{nm}")
        elif l.startswith(".loadbias "):
            out.append(rf".loadbias ..\..\{BIAS_FILE.name}")
        elif l.startswith((".meas ", ".ac ")) or l.strip() == ".end":
            continue
        else:
            out.append(l)
    out.extend([
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
    ])
    return out


def build_netlist(
    *,
    use_bias=True,
    options_line=None,
    opa161x_lib_override=None,
    rs=0.0,
    l_lead=None,
    v2_line="V2 VIN 0 AC 1",
    v3_line=None,
    v4_line=None,
    v5_line=None,
    v6_line=None,
    jfe_ds_kf=False,
    corner=None,
    bp_esr_map=None,
    post_fb=False,
    snubber=None,  # (r_str, c_str)
    extra_lines=None,
    save_nodes=None,
    analysis_lines,
):
    out = []
    for l in load_v13_base(opa161x_lib_override=opa161x_lib_override):
        if l.startswith(".loadbias ") and not use_bias:
            continue
        if l.startswith(".options ") and options_line is not None:
            out.append(options_line)
            continue
        nl = l
        if nl.startswith("V2 VIN 0 "):
            nl = v2_line
        elif nl.startswith("V3 6V_FE 0 ") and v3_line is not None:
            nl = v3_line
        elif nl.startswith("V4 -6V_FE 0 ") and v4_line is not None:
            nl = v4_line
        elif nl.startswith("V5 5V_POST 0 ") and v5_line is not None:
            nl = v5_line
        elif nl.startswith("V6 -5V_POST 0 ") and v6_line is not None:
            nl = v6_line
        elif (rs > 0.0 or l_lead) and nl.startswith("R_lim_in VIN VIN_LIM "):
            nl = "R_lim_in VIN_L VIN_LIM 2.2R"

        if bp_esr_map:
            tok = nl.split()
            if tok and tok[0] in bp_esr_map:
                nl = re.sub(r"Rser=[^\s]+", f"Rser={bp_esr_map[tok[0]]}", nl)

        if post_fb and not nl.startswith(("V3 ", "V4 ", "V5 ", "V6 ", ".lib ", ".loadbias ", ".model ", ".options ", "*")):
            nl = re.sub(r"(?<!\S)5V_POST(?!\S)", "5V_POST_FILT", nl)
            nl = re.sub(r"(?<!\S)-5V_POST(?!\S)", "-5V_POST_FILT", nl)

        if jfe_ds_kf and re.match(r"^X§U[2367]\s+", nl):
            nl = nl.replace("JFEx140", "JFEx140_DS")

        if corner == "M1":
            if re.match(r"^R6 ", nl):
                nl = re.sub(r"1\.3K\s*$", "1.3013K", nl)
            elif re.match(r"^R14 ", nl):
                nl = re.sub(r"1\.3K\s*$", "1.3013K", nl)
            elif re.match(r"^X§U[26]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_MIS")
            elif re.match(r"^JF[13]\s+", nl):
                nl = nl.replace("MMBFJ309", "MMBFJ309_MIS")
        out.append(nl)

    if l_lead:
        if rs > 0.0:
            out.extend([f"Rs_ext VIN VIN_M {rs}", f"Ls_ext VIN_M VIN_L {l_lead}"])
        else:
            out.append(f"Ls_ext VIN VIN_L {l_lead}")
    elif rs > 0.0:
        out.append(f"Rs_ext VIN VIN_L {rs}")

    if snubber:
        rsn, csn = snubber
        out.extend([f"R_snub VIN_LIM SNUB_N {rsn}", f"C_snub SNUB_N 0 {csn}"])

    if post_fb:
        out.extend([
            "Rfb_p5V 5V_POST 5V_FB1 0.25",
            "Lfb_p5V 5V_FB1 5V_POST_FILT 1.2uH",
            "Rfb_p5Vp 5V_FB1 5V_POST_FILT 600R",
            "Cfilt_p5_22u 5V_POST_FILT 0 22uF Rser=0.3 Lser=2nH",
            "Cfilt_p5_100n 5V_POST_FILT 0 100nF Rser=20m Lser=1nH",
            "Cfilt_p5_10n 5V_POST_FILT 0 10nF Rser=20m Lser=0.6nH",
            "Rfb_n5V -5V_POST -5V_FB1 0.25",
            "Lfb_n5V -5V_FB1 -5V_POST_FILT 1.2uH",
            "Rfb_n5Vp -5V_FB1 -5V_POST_FILT 600R",
            "Cfilt_n5_22u -5V_POST_FILT 0 22uF Rser=0.3 Lser=2nH",
            "Cfilt_n5_100n -5V_POST_FILT 0 100nF Rser=20m Lser=1nH",
            "Cfilt_n5_10n -5V_POST_FILT 0 10nF Rser=20m Lser=0.6nH",
        ])

    if jfe_ds_kf:
        out.extend(JFEX140_DS_SUBCKT)
    if corner == "M1":
        out.extend(["Cpar_vo1m VO1- 0 0.5pF", "Cpar_vo2m VO2- 0 0.5pF"])
        out.extend(JFEX140_MIS_SUBCKT)
        out.extend(MMBFJ309_MIS_MODEL)
    if extra_lines:
        out.extend(extra_lines)
    if save_nodes:
        out.append(".save " + " ".join(save_nodes))
    out.extend(analysis_lines if isinstance(analysis_lines, list) else [analysis_lines])
    out.append(".end")
    return "\n".join(out) + "\n"


def parse_raw_ascii(raw_p: Path, mode="mag"):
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
    is_cplx = mode == "mag"
    for _ in range(npts):
        if i >= len(lines):
            break
        tok0 = lines[i].strip().split()[1]
        data[names[0]].append(float(tok0.split(",")[0] if is_cplx else tok0))
        i += 1
        for v in range(1, nvars):
            tok = lines[i].strip().split()[0]
            if is_cplx:
                rv, iv = tok.split(",")
                data[names[v]].append(math.hypot(float(rv), float(iv)))
            else:
                data[names[v]].append(float(tok))
            i += 1
    return data


def run_ltspice(tag, netlist, mode="mag", timeout_s=TIMEOUT_S):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True, timeout=timeout_s)
    dt = time.monotonic() - t0
    raw_p, log_p = cir.with_suffix(".raw"), cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
        raise RuntimeError(f"{tag} failed: rc={r.returncode} err={log_txt[-400:]}")
    return parse_raw_ascii(raw_p, mode=mode), dt


def interp_xy(xs, ys, xt):
    if xt <= xs[0]: return ys[0]
    if xt >= xs[-1]: return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0)) if (x0 > 0 and x1 > 0) else (xt - x0) / max(x1 - x0, 1e-30)
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def f3db_hi(fs, ms, ref_f=1e3):
    mref = interp_xy(fs, ms, ref_f)
    thr = mref / math.sqrt(2.0)
    for j in range(len(fs) - 1):
        if fs[j] >= ref_f and ms[j] >= thr and ms[j + 1] < thr:
            t = (thr - ms[j]) / (ms[j + 1] - ms[j])
            return math.exp(math.log(fs[j]) + t * (math.log(fs[j + 1]) - math.log(fs[j])))
    return fs[-1]


def f3db_lo(fs, ms, ref_f=1e3):
    mref = interp_xy(fs, ms, ref_f)
    thr = mref / math.sqrt(2.0)
    for j in range(len(fs) - 1, 0, -1):
        if fs[j] <= ref_f and ms[j] >= thr and ms[j - 1] < thr:
            t = (thr - ms[j]) / (ms[j - 1] - ms[j])
            return math.exp(math.log(fs[j]) + t * (math.log(fs[j - 1]) - math.log(fs[j])))
    return fs[0]


def make_opa161x_r5_lib(dst: Path):
    src_txt = (MODELS_DIR / "OPA161x.LIB").read_text(encoding="utf-8", errors="replace")
    # Replace RON=50 only inside ESD_BB_OPA161x, ESD_IN_OPA161x, ESD_OUT_OPA161x
    def repl_subckt(name, txt):
        pat = re.compile(rf"(\.SUBCKT {name}\b.*?\.ENDS\s+{name})", re.S)
        def _fix(m):
            blk = m.group(1)
            assert "RON=50" in blk, f"RON=50 not found in {name}"
            return blk.replace("RON=50", "RON=5")
        new_txt, n = pat.subn(_fix, txt, count=1)
        assert n == 1, f"Subckt {name} not matched"
        return new_txt
    out = src_txt
    for nm in ("ESD_BB_OPA161x", "ESD_IN_OPA161x", "ESD_OUT_OPA161x"):
        out = repl_subckt(nm, out)
    dst.write_text(out, encoding="utf-8")


def run_input_surge_5a(tag, *, v_amp, run_sw_closed, powered, hot_esd):
    v_ch, v_cl, v_seq = ("5.86", "-5.99", "0.59") if powered else ("0", "0", "0")
    ron, von = ("5", "580E-3") if hot_esd else ("50", "700E-3")
    lines = [
        f"* P1-5A input surge: {tag}",
        r".lib ..\..\..\models\BAV199.lib",
        r".lib ..\..\..\models\jfex140.lib",
        f"V_in IN_SRC 0 PULSE(0 {v_amp} 10u 100n 1u 1 2)",
        "Rsrc IN_SRC IN_PORT 0.5",
        "R_lim_in IN_PORT IN_LIM 2.2R",
        "R_pre IN_LIM VIN_PRE 100R",
    ]
    if run_sw_closed:
        lines.append("R_run_sw IN_LIM VIN_PRE 0.05")
    lines.extend([
        "Cin1a VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin1b VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
        "Cin_hf1 VIN_PRE VIN_AC 100nF Rser=10m Lser=1nH",
        "Cin_hf2 VIN_PRE VIN_AC 10nF Rser=10m Lser=0.8nH",
        "Rbias_ac VIN_AC 0 220K",
        ".model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)",
        "V_s1_sens VIN_AC S1_N 0",
        "D_s1p S1_N 0 S1M",
        "D_s1n 0 S1_N S1M",
        "R_relay VIN_AC VIN_RLY 0.1",
        "R_iso_in VIN_RLY VIN_INT 4.7R",
        "V_bav_sens VIN_INT BAV_N 0",
        "X§D_prot 0 0 BAV_N BAV199",
        "R12 VIN_INT G1 10R",
        "R22 VIN_INT G2 10R",
        f"V_ch VCH_N 0 {v_ch}",
        f"V_cl VCL_N 0 {v_cl}",
        f"V_seq N_SEQ 0 {v_seq}",
        "R_d1 VCH_N D1 1.3k",
        "R_d2 VCH_N D2 1.3k",
        "R_s1 N_SEQ S1 0.01",
        "R_s2 N_SEQ S2 0.01",
        "X§U2 D1 G1 S1 VCH_N VCL_N JFEx140_P1",
        "X§U6 D2 G2 S2 VCH_N VCL_N JFEx140_P1",
        ".SUBCKT JFEx140_P1 D G S VCH VCL",
        ".model DJFEx140_P1 D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
        ".model NJFEx140_P1 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
        "J_J1 D G S NJFEx140_P1",
        "D_D1 G D DJFEx140_P1",
        "X_U1 D VCH VCL ESD_OUT_P1",
        "X_U2 G VCH VCL ESD_OUT_P1",
        "X_U3 S VCH VCL ESD_OUT_P1",
        ".ENDS JFEx140_P1",
        ".SUBCKT ESD_OUT_P1 OUT VCH VCL",
        f".MODEL ESD_SW_P1 VSWITCH(RON={ron} ROFF=1E12 VON={von} VOFF=100E-3)",
        "S1 VCH OUT OUT VCH ESD_SW_P1",
        "S2 OUT VCL VCL OUT ESD_SW_P1",
        ".ENDS ESD_OUT_P1",
        ".tran 0 5m 0 0.5u",
        ".save V(VIN_INT) I(V_s1_sens) I(V_bav_sens) I(R12)",
        ".end",
    ])
    d, _ = run_ltspice(tag, "\n".join(lines) + "\n", mode="real")
    return {
        "v_int_pk": round(max(abs(x) for x in d["v(vin_int)"]), 3),
        "i_s1_a": round(max(abs(x) for x in d["i(v_s1_sens)"]), 3),
        "i_bav_a": round(max(abs(x) for x in d["i(v_bav_sens)"]), 3),
        "i_jfe_ma": round(max(abs(x) for x in d["i(r12)"]) * 1e3, 2),
    }


def recovery_metrics(ts, vs, v_base, rail_thr, t_end=4.01e-3):
    t_desat = t_100 = t_10 = None
    # walk backward from end or forward after t_end
    post = [(t, v - v_base) for t, v in zip(ts, vs) if t >= t_end]
    # last time exceeding threshold
    for t, dv in reversed(post):
        if t_desat is None and abs(dv) >= rail_thr:
            t_desat = t - t_end
        if t_100 is None and abs(dv) >= 0.100:
            t_100 = t - t_end
        if t_10 is None and abs(dv) >= 0.010:
            t_10 = t - t_end
    def at_s(t_tgt):
        return round(interp_xy(ts, vs, t_tgt) - v_base, 4)
    return {
        "t_desat_s": ">15" if (t_desat is not None and t_desat > 14.9) else (0.0 if t_desat is None else round(t_desat, 3)),
        "t_100mv_s": ">15" if (t_100 is not None and t_100 > 14.9) else (0.0 if t_100 is None else round(t_100, 3)),
        "t_10mv_s": ">15" if (t_10 is not None and t_10 > 14.9) else (0.0 if t_10 is None else round(t_10, 3)),
        "r1": at_s(1.0), "r3": at_s(3.0), "r5": at_s(5.0), "r10": at_s(10.0), "r15": at_s(15.0),
    }


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try: p.unlink()
        except OSError: pass


def main():
    t0 = time.monotonic()

    # ==================== SUITE 1: Inductive Lead Resonance & Snubber ====================
    print("=== SUITE 1: INDUCTIVE LEAD RESONANCE & SNUBBER ===", flush=True)
    snub_defs = [
        ("S0_None",      None),
        ("S1_50R_220p",  ("50R", "220pF")),
        ("S2_50R_470p",  ("50R", "470pF")),
        ("S3_33R_470p",  ("33R", "470pF")),
    ]
    s1_res = {}
    for snm, sn in snub_defs:
        entry = {"leads": {}, "bw50": {}, "noise": {}}
        for ll in ("200nH", "500nH", "1uH"):
            d, _ = run_ltspice(f"s1_{snm}_{ll}", build_netlist(
                rs=5.0, l_lead=ll, snubber=sn,
                save_nodes=["V(OUT_10M)", "V(VIN_INT)"],
                analysis_lines=".ac dec 100 100k 100Meg"
            ), mode="mag")
            fs, m10, mint = d["frequency"], d["v(out_10m)"], d["v(vin_int)"]
            p10 = max(m10); fp10 = fs[m10.index(p10)]
            pint = max(mint); fpint = fs[mint.index(pint)]
            entry["leads"][ll] = {
                "out10m_pk_db": round(20.0 * math.log10(p10 / m10[0]), 2),
                "out10m_fpk_mhz": round(fp10 / 1e6, 2),
                "vin_pk_db": round(20.0 * math.log10(pint), 2),
                "vin_fpk_mhz": round(fpint / 1e6, 2),
            }
        dbw, _ = run_ltspice(f"s1_{snm}_bw50", build_netlist(
            rs=50.0, snubber=sn, save_nodes=["V(OUT_10M)"], analysis_lines=".ac dec 100 1k 100Meg"
        ), mode="mag")
        fs, m10 = dbw["frequency"], dbw["v(out_10m)"]
        entry["bw50"] = {
            "f_hi_mhz": round(f3db_hi(fs, m10, 1e3) / 1e6, 3),
            "err10m_db": round(20.0 * math.log10(interp_xy(fs, m10, 10e6) / m10[0]), 3),
        }
        for rsv in (0.0, 50.0):
            dn, _ = run_ltspice(f"s1_{snm}_n{int(rsv)}", build_netlist(
                rs=rsv, snubber=sn, analysis_lines=".noise V(OUT_10M) V2 dec 30 10k 20Meg"
            ), mode="real")
            entry["noise"][f"Rs{int(rsv)}"] = {
                "100k": round(interp_xy(dn["frequency"], dn["v(inoise)"], 100e3) * 1e9, 4),
                "10M": round(interp_xy(dn["frequency"], dn["v(inoise)"], 10e6) * 1e9, 4),
            }
        s1_res[snm] = entry
        print(f"  {snm:12s}: 1uH OUT={entry['leads']['1uH']['out10m_pk_db']:+.2f}dB@{entry['leads']['1uH']['out10m_fpk_mhz']}M VIN={entry['leads']['1uH']['vin_pk_db']:+.2f}dB | bw50={entry['bw50']} | n={entry['noise']}", flush=True)

    # ==================== SUITE 2: BP Electrolytic ESR Sweep ====================
    print("\n=== SUITE 2: BP ELECTROLYTIC ESR SWEEP ===", flush=True)
    bp_caps = ("Csum1", "Csum2", "Cg_B1", "Cg_B2a", "Cg_B2b", "Cg_B3")
    esr_cases = [
        ("ESR_0p05",   {c: "50m" for c in bp_caps}),
        ("ESR_0p5",    {c: "0.5" for c in bp_caps}),
        ("ESR_1p5",    {c: "1.5" for c in bp_caps}),
        ("ESR_3p0",    {c: "3.0" for c in bp_caps}),
        ("ESR_Hybrid", {"Csum1": "1.5", "Csum2": "1.5", "Cg_B1": "1.5", "Cg_B2a": "1.5", "Cg_B2b": "1.5", "Cg_B3": "0.2"}),
    ]
    s2_res = {}
    for enm, emap in esr_cases:
        da, _ = run_ltspice(f"s2_{enm}_ac", build_netlist(
            rs=50.0, bp_esr_map=emap, save_nodes=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"], analysis_lines=".ac dec 80 1 100Meg"
        ), mode="mag")
        fs = da["frequency"]
        ac_d = {}
        for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
            ms = da[f"v({nd.lower()})"]
            m1k = interp_xy(fs, ms, 1e3)
            ac_d[nd] = {
                "av1k": round(20.0 * math.log10(m1k), 3),
                "d100": round(20.0 * math.log10(interp_xy(fs, ms, 100.0) / m1k), 3),
                "d100k": round(20.0 * math.log10(interp_xy(fs, ms, 100e3) / m1k), 3),
                "d1m": round(20.0 * math.log10(interp_xy(fs, ms, 1e6) / m1k), 3),
                "d10m": round(20.0 * math.log10(interp_xy(fs, ms, 10e6) / m1k), 3),
                "f_lo": round(f3db_lo(fs, ms, 1e3), 2),
                "f_hi_mhz": round(f3db_hi(fs, ms, 1e3) / 1e6, 4),
            }
        # Step
        ds, _ = run_ltspice(f"s2_{enm}_st", build_netlist(
            rs=50.0, bp_esr_map=emap, v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)",
            save_nodes=["V(OUT_10M)"], analysis_lines=".tran 0 1.2u 0 1n"
        ), mode="real")
        ts, vs = ds["time"], ds["v(out_10m)"]
        v0 = sum(v for t, v in zip(ts, vs) if t <= 90e-9) / max(1, sum(1 for t in ts if t <= 90e-9))
        vf_vals = [v for t, v in zip(ts, vs) if 0.90e-6 <= t <= 1.05e-6]
        vf = sum(vf_vals) / len(vf_vals)
        dv = vf - v0
        vpk = max((v - v0) * (1 if dv > 0 else -1) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)
        t10 = t90 = None
        for j in range(len(ts) - 1):
            if ts[j] < 95e-9: continue
            r0, r1 = (vs[j] - v0) / dv, (vs[j + 1] - v0) / dv
            if t10 is None and r0 <= 0.1 <= r1: t10 = ts[j] + (0.1 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
            if t90 is None and r0 <= 0.9 <= r1: t90 = ts[j] + (0.9 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j]); break
        step = {"os_pct": round((vpk / abs(dv) - 1.0) * 100.0, 2), "tr_ns": round((t90 - t10) * 1e9, 2), "tail_mv": round(max(abs(v - vf) for v in vf_vals) * 1e3, 4)}
        # Noise
        dn, _ = run_ltspice(f"s2_{enm}_ns", build_netlist(
            rs=0.0, bp_esr_map=emap, analysis_lines=".noise V(OUT_10M) V2 dec 25 1 20Meg"
        ), mode="real")
        ns = {lbl: round(interp_xy(dn["frequency"], dn["v(inoise)"], f) * 1e9, 3) for lbl, f in (("10Hz", 10.0), ("100Hz", 100.0), ("1kHz", 1e3), ("100kHz", 100e3), ("10MHz", 10e6))}
        s2_res[enm] = {"ac": ac_d, "step": step, "noise": ns}
        print(f"  {enm:10s}: 10M Av={ac_d['OUT_10M']['av1k']:.3f} d100={ac_d['OUT_10M']['d100']:+.3f} d10m={ac_d['OUT_10M']['d10m']:+.3f} f_lo={ac_d['OUT_10M']['f_lo']} f_hi={ac_d['OUT_10M']['f_hi_mhz']} | step={step} | n100k={ns['100kHz']}", flush=True)

    # ==================== SUITE 3: Long-Window Overload Recovery & Polarity Flip ====================
    print("\n=== SUITE 3: LONG-WINDOW OVERLOAD RECOVERY & POLARITY FLIP ===", flush=True)
    s3a = {}
    rail_thrs = {"VIN_INT": 10.0, "OUT1": 5.3, "OUT_100K": 4.5, "OUT_1M": 4.5, "OUT_10M": 1.7}
    for pol_lbl, amp in (("pos_1V", "1"), ("neg_1V", "-1")):
        dl, dt = run_ltspice(f"s3a_{pol_lbl}", build_netlist(
            rs=50.0, options_line=".options solver=alt method=gear trtol=7",
            v2_line=f"V2 VIN 0 PULSE(0 {amp} 2m 10u 10u 2m 100)",
            save_nodes=["V(VIN_INT)", "V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
            analysis_lines=".tran 0 15 0 2m"
        ), mode="real", timeout_s=240)
        ts = dl["time"]
        res_p = {}
        for nd in ("VIN_INT", "OUT1", "OUT_100K", "OUT_1M", "OUT_10M"):
            vs = dl[f"v({nd.lower()})"]
            base_v = sum(v for t, v in zip(ts, vs) if t <= 1.5e-3) / max(1, sum(1 for t in ts if t <= 1.5e-3))
            res_p[nd] = recovery_metrics(ts, vs, base_v, rail_thrs[nd])
        s3a[pol_lbl] = res_p
        print(f"  3A {pol_lbl} ({dt:.1f}s): VIN_INT r5={res_p['VIN_INT']['r5']} r15={res_p['VIN_INT']['r15']} | OUT1 desat={res_p['OUT1']['t_desat_s']}s t10m={res_p['OUT1']['t_10mv_s']}s | OUT_100K t100m={res_p['OUT_100K']['t_100mv_s']}s t10m={res_p['OUT_100K']['t_10mv_s']}s | OUT_10M t100m={res_p['OUT_10M']['t_100mv_s']}s", flush=True)

    # 3B: short-window fine peak during +1V/2ms pulse
    d3b, _ = run_ltspice("s3b_pulse", build_netlist(
        rs=50.0, v2_line="V2 VIN 0 PULSE(0 1 2m 10u 10u 2m 100)",
        save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)", "V(B3_INP)", "V(B3_FB)"],
        analysis_lines=".tran 0 10m 0 20u"
    ), mode="real")
    s3b = {
        "I_b1_ma": round(max(abs(x) for x in d3b["i(r_in_b1)"]) * 1e3, 2),
        "I_b2_ma": round(max(abs(x) for x in d3b["i(r_in_b2)"]) * 1e3, 2),
        "I_buf_ma": round(max(abs(x) for x in d3b["i(r_in_buf)"]) * 1e3, 2),
        "I_b2b_ma": round(max(abs(x) for x in d3b["i(r_in_b2b)"]) * 1e3, 2),
        "I_b3_ma": round(max(abs(x) for x in d3b["i(r_in_b3)"]) * 1e3, 2),
        "Vid_843_v": round(max(abs(a - b) for a, b in zip(d3b["v(b3_inp)"], d3b["v(b3_fb)"])), 4),
    }
    print(f"  3B fine pulse: {s3b}", flush=True)

    # 3C: Csum soaked polarity flip
    d3c, dt3c = run_ltspice("s3c_flip", build_netlist(
        rs=50.0, options_line=".options solver=alt method=gear trtol=7",
        v2_line="V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)",
        save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)", "V(B3_INP)", "V(B3_FB)", "V(OUT1_AC)"],
        analysis_lines=".tran 0 315m 0 100u"
    ), mode="real", timeout_s=240)
    ts = d3c["time"]
    def pk_win(key, t0_w=0.299):
        return max(abs(x) for t, x in zip(ts, d3c[key]) if t >= t0_w)
    s3c = {
        "I_b1_flip_ma": round(pk_win("i(r_in_b1)") * 1e3, 2),
        "I_b2_flip_ma": round(pk_win("i(r_in_b2)") * 1e3, 2),
        "I_buf_flip_ma": round(pk_win("i(r_in_buf)") * 1e3, 2),
        "I_b2b_flip_ma": round(pk_win("i(r_in_b2b)") * 1e3, 2),
        "I_b3_flip_ma": round(pk_win("i(r_in_b3)") * 1e3, 2),
        "Vid_843_flip_v": round(max(abs(a - b) for t, a, b in zip(ts, d3c["v(b3_inp)"], d3c["v(b3_fb)"]) if t >= 0.299), 4),
        "I_b1_all_ma": round(max(abs(x) for x in d3c["i(r_in_b1)"]) * 1e3, 2),
        "I_b2_all_ma": round(max(abs(x) for x in d3c["i(r_in_b2)"]) * 1e3, 2),
        "I_buf_all_ma": round(max(abs(x) for x in d3c["i(r_in_buf)"]) * 1e3, 2),
        "I_b2b_all_ma": round(max(abs(x) for x in d3c["i(r_in_b2b)"]) * 1e3, 2),
        "I_b3_all_ma": round(max(abs(x) for x in d3c["i(r_in_b3)"]) * 1e3, 2),
        "out1ac_max_v": round(max(abs(x) for t, x in zip(ts, d3c["v(out1_ac)"]) if t >= 0.299), 3),
    }
    print(f"  3C polarity flip ({dt3c:.1f}s): {s3c}", flush=True)

    # ==================== SUITE 4: LDO Noise Budget & ±5V_POST Ferrite Bead ====================
    print("\n=== SUITE 4: LDO NOISE BUDGET & +-5V_POST FERRITE BEAD ===", flush=True)
    ldo_freqs = [10.0, 100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
    da_ref, _ = run_ltspice("s4_av", build_netlist(rs=0.0, save_nodes=["V(OUT_100K)", "V(OUT_10M)"], analysis_lines=".ac dec 40 10 20Meg"), mode="mag")
    av100 = interp_xy(da_ref["frequency"], da_ref["v(out_100k)"], 1e3)
    av10m = interp_xy(da_ref["frequency"], da_ref["v(out_10m)"], 1e3)

    en_ds = {}
    for nd in ("OUT_100K", "OUT_10M"):
        dn, _ = run_ltspice(f"s4_n_{nd}", build_netlist(rs=0.0, jfe_ds_kf=True, analysis_lines=f".noise V({nd}) V2 dec 30 1 20Meg"), mode="real")
        en_ds[nd] = {f: interp_xy(dn["frequency"], dn["v(inoise)"], f) for f in ldo_freqs}

    s4a_psrr = {}
    s4a_ldo = {}
    for rname, kw in (("+6V_FE", {"v3_line": "V3 6V_FE 0 6V AC 1"}), ("-6V_FE", {"v4_line": "V4 -6V_FE 0 -6V AC 1"}),
                      ("+5V_POST", {"v5_line": "V5 5V_POST 0 5V AC 1"}), ("-5V_POST", {"v6_line": "V6 -5V_POST 0 -5V AC 1"})):
        dp, _ = run_ltspice(f"s4_m1_{rname.replace('+','p').replace('-','m')}", build_netlist(
            corner="M1", v2_line="V2 VIN 0 0", save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
            analysis_lines=".ac dec 40 10 20Meg", **kw
        ), mode="mag")
        s4a_psrr[rname] = {"OUT_100K": {}, "OUT_10M": {}}
        s4a_ldo[rname] = {"OUT_100K": {}, "OUT_10M": {}}
        for f in ldo_freqs:
            p100 = 20.0 * math.log10(av100 / max(interp_xy(dp["frequency"], dp["v(out_100k)"], f), 1e-30))
            p10m = 20.0 * math.log10(av10m / max(interp_xy(dp["frequency"], dp["v(out_10m)"], f), 1e-30))
            s4a_psrr[rname]["OUT_100K"][f] = round(p100, 1)
            s4a_psrr[rname]["OUT_10M"][f] = round(p10m, 1)
            s4a_ldo[rname]["OUT_100K"][f] = round(0.22 * en_ds["OUT_100K"][f] * (10.0 ** (p100 / 20.0)) * 1e9, 1)
            s4a_ldo[rname]["OUT_10M"][f] = round(0.22 * en_ds["OUT_10M"][f] * (10.0 ** (p10m / 20.0)) * 1e9, 1)
        print(f"  4A M1 {rname:8s} LDO_max (OUT_10M, nV/rtHz): {s4a_ldo[rname]['OUT_10M']}", flush=True)

    # 4B: ±5V_POST damped ferrite bead test
    dop5, _ = run_ltspice("s4b_op", build_netlist(use_bias=False, post_fb=True, v2_line="V2 VIN 0 0", analysis_lines=".op"), mode="real")
    s4b = {
        "drop_p5_mv": round((5.0 - dop5["v(5v_post_filt)"][0]) * 1e3, 2),
        "drop_n5_mv": round((dop5["v(-5v_post_filt)"][0] + 5.0) * 1e3, 2),
        "xfer": {}, "psrr_m1": {},
    }
    for rname, kw, fnode in (("+5V_POST", {"v5_line": "V5 5V_POST 0 5V AC 1"}, "5v_post_filt"),
                             ("-5V_POST", {"v6_line": "V6 -5V_POST 0 -5V AC 1"}, "-5v_post_filt")):
        dtf, _ = run_ltspice(f"s4b_xf_{rname.replace('+','p').replace('-','m')}", build_netlist(
            use_bias=False, post_fb=True, v2_line="V2 VIN 0 0", save_nodes=[f"V({fnode.upper()})"],
            analysis_lines=".ac dec 100 10 100Meg", **kw
        ), mode="mag")
        fs, ms = dtf["frequency"], dtf[f"v({fnode})"]
        s4b["xfer"][rname] = {
            "pk_db": round(20.0 * math.log10(max(ms)), 4),
            "at_100k": round(20.0 * math.log10(interp_xy(fs, ms, 100e3)), 1),
            "at_1m": round(20.0 * math.log10(interp_xy(fs, ms, 1e6)), 1),
            "at_10m": round(20.0 * math.log10(interp_xy(fs, ms, 10e6)), 1),
        }
        dp, _ = run_ltspice(f"s4b_p_{rname.replace('+','p').replace('-','m')}", build_netlist(
            use_bias=False, post_fb=True, corner="M1", v2_line="V2 VIN 0 0", save_nodes=["V(OUT_10M)"],
            analysis_lines=".ac dec 40 10 20Meg", **kw
        ), mode="mag")
        s4b["psrr_m1"][rname] = {f: round(20.0 * math.log10(av10m / max(interp_xy(dp["frequency"], dp["v(out_10m)"], f), 1e-30)), 1) for f in (100.0, 1e3, 10e3, 100e3, 1e6, 10e6)}
    dol5, _ = run_ltspice("s4b_ol", build_netlist(
        use_bias=False, post_fb=True, rs=50.0, v2_line="V2 VIN 0 SINE(0 1 10k)",
        save_nodes=["V(5V_POST_FILT)", "V(-5V_POST_FILT)"], analysis_lines=".tran 0 300u 0 0.5u"
    ), mode="real")
    p5, n5 = dol5["v(5v_post_filt)"], dol5["v(-5v_post_filt)"]
    s4b["ol_p5_bnc_mv"] = round((max(p5) - min(p5)) * 1e3, 2)
    s4b["ol_n5_bnc_mv"] = round((max(n5) - min(n5)) * 1e3, 2)
    print(f"  4B ±5V_POST FB: {s4b}", flush=True)

    # ==================== SUITE 5: Realistic Hot Low-RON (5 Ω) ESD ====================
    print("\n=== SUITE 5: REALISTIC HOT LOW-RON (5R) SILICON ESD ===", flush=True)
    s5a = {}
    for v_amp in (12.0, 24.0):
        for mlbl, cl in (("PRE", False), ("RUN", True)):
            for plbl, pw in (("PWR", True), ("UNPWR", False)):
                for elbl, hot in (("TI_50R", False), ("HOT_5R", True)):
                    k = f"{int(v_amp)}V_{mlbl}_{plbl}_{elbl}"
                    s5a[k] = run_input_surge_5a(k, v_amp=v_amp, run_sw_closed=cl, powered=pw, hot_esd=hot)
                    print(f"  5A {k:24s}: {s5a[k]}", flush=True)

    # 5B: OPA161x ESD RON=5Ω stress
    r5_lib = THIS_DIR / "_tmp_OPA161x_r5.lib"
    make_opa161x_r5_lib(r5_lib)
    s5b = {}
    for sn, v3, v4, v5, v6, ub, ts, tstep, v2l in (
        ("B4_post_drop",  "6", "-6", "PWL(0 5 1m 5 6m 0)", "PWL(0 -5 1m -5 6m 0)", True, "30m", "100u", "V2 VIN 0 PULSE(0 0.5 0.5m 10u 10u 50m 100m)"),
        ("B5_FE_sym_1ms", "PWL(0 6 1m 6 2m 0)", "PWL(0 -6 1m -6 2m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
        ("OL_1Vpk_10k",   "6", "-6", "5", "-5", True, "300u", "0.5u", "V2 VIN 0 SINE(0 1 10k)"),
    ):
        nl = build_netlist(
            use_bias=ub, opa161x_lib_override=r5_lib.name, rs=(50.0 if sn == "OL_1Vpk_10k" else 0.0),
            v2_line=v2l, v3_line=f"V3 6V_FE 0 {v3}", v4_line=f"V4 -6V_FE 0 {v4}",
            v5_line=f"V5 5V_POST 0 {v5}", v6_line=f"V6 -5V_POST 0 {v6}",
            extra_lines=["V_sens_u1 U1_INP U1_PINP 0", "V_sens_u15 U15_INP U15_PINP 0"],
            save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)", "I(V_sens_u1)", "I(V_sens_u15)"],
            analysis_lines=f".tran 0 {ts} 0 {tstep}"
        )
        nl = nl.replace("X§U1 U1_INP N017 ", "X§U1 U1_PINP N017 ", 1).replace("X§U15 U15_INP N031 ", "X§U15 U15_PINP N031 ", 1)
        d, _ = run_ltspice(f"s5b_{sn}", nl, mode="real")
        s5b[sn] = {
            "I_b1_ma": round(max(abs(x) for x in d["i(r_in_b1)"]) * 1e3, 2),
            "I_b2_ma": round(max(abs(x) for x in d["i(r_in_b2)"]) * 1e3, 2),
            "I_buf_ma": round(max(abs(x) for x in d["i(r_in_buf)"]) * 1e3, 2),
            "I_b2b_ma": round(max(abs(x) for x in d["i(r_in_b2b)"]) * 1e3, 2),
            "I_b3_ma": round(max(abs(x) for x in d["i(r_in_b3)"]) * 1e3, 2),
            "I_u1_ma": round(max(abs(x) for x in d["i(v_sens_u1)"]) * 1e3, 2),
            "I_u15_ma": round(max(abs(x) for x in d["i(v_sens_u15)"]) * 1e3, 2),
        }
        print(f"  5B {sn:15s}: {s5b[sn]}", flush=True)

    elapsed = round(time.monotonic() - t0, 1)

    # ==================== WRITE REPORT ====================
    def fmt_flbl(f):
        return f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")

    md = [
        "# `v13` P1 包络仿真与 BOM 选型红线报告",
        "",
        f"> **脚本**：[run_p1_envelope_v13.py](run_p1_envelope_v13.py)（直接读取 `v13` 主网表，**未修改**任何 `v13` 主文件或模型库）  ",
        f"> **总耗时**：`{elapsed} s`（LTspice `solver=alt`，真实负载 `1 MΩ // 115 pF` & `50 Ω`）",
        "",
        "## 《P1 选型红线与最终确认表》",
        "",
        "| 检查项 | 实测关键边界 | 可直接落地的选型 / PCB 红线 |",
        "| :--- | :--- | :--- |",
        f"| **1. 输入感性引线阻尼** | 无阻尼 `1 µH`：`OUT_10M` **`{s1_res['S0_None']['leads']['1uH']['out10m_pk_db']:+.2f} dB`**、`VIN_INT` **`{s1_res['S0_None']['leads']['1uH']['vin_pk_db']:+.2f} dB`**；加 `S1 (50R+220p)` / `S2 (50R+470p)`：`1 µH OUT_10M` **`{s1_res['S1_50R_220p']['leads']['1uH']['out10m_pk_db']:+.2f} / {s1_res['S2_50R_470p']['leads']['1uH']['out10m_pk_db']:+.2f} dB`** | **PCB 在 `VIN_LIM → GND` 预留一对 `0603` 串联 RC 阻尼焊盘（默认 DNP，长线测量时贴 `50 Ω + 220/470 pF C0G`）**；核对 `Rs=50 Ω` 带宽损失与 `10 MHz` 噪声代价（详表见第一节） |",
        f"| **2. BP 无极性电解 ESR** | `ESR = 0.5 Ω` (`25°C` 典型)：`OUT_10M d100 = {s2_res['ESR_0p5']['ac']['OUT_10M']['d100']:+.3f} dB`, `OS = {s2_res['ESR_0p5']['step']['os_pct']}%`；`ESR = 3.0 Ω` (`0°C`)：`d100 = {s2_res['ESR_3p0']['ac']['OUT_10M']['d100']:+.3f} dB`, `OS = {s2_res['ESR_3p0']['step']['os_pct']}%` | 按实测波动判定普通 BP 电解（如 Nichicon `UES/UMW`）ESR 上限是否放行（详表见第二节） |",
        f"| **3. 长窗过载恢复 & 极性翻转** | `+1 V / 2 ms`：`OUT_100K` `t_100mV = {s3a['pos_1V']['OUT_100K']['t_100mv_s']} s`、`t_10mV = {s3a['pos_1V']['OUT_100K']['t_10mv_s']} s`；极性翻转 `I_b1/b2/buf/b2b ≤ {max(s3c['I_b1_flip_ma'], s3c['I_b2_flip_ma'], s3c['I_buf_flip_ma'], s3c['I_b2b_flip_ma']):.2f} mA` | 确认是否保留 **`1 kΩ` 快充归零复位按键**（详表见第三节） |",
        f"| **4. LDO 噪声红线 & `±5V_POST` 磁珠** | `M1` 失配下 `±6V_FE` `10 MHz` 允许多达 **`{min(s4a_ldo['+6V_FE']['OUT_10M'][10e6], s4a_ldo['-6V_FE']['OUT_10M'][10e6]):.0f} nV/√Hz`**；`±5V_POST` `10 MHz` 仅允许 **`{min(s4a_ldo['+5V_POST']['OUT_10M'][10e6], s4a_ldo['-5V_POST']['OUT_10M'][10e6]):.1f} nV/√Hz`**；`±5V_POST` 加磁珠弹跳 **`{max(s4b['ol_p5_bnc_mv'], s4b['ol_n5_bnc_mv']):.1f} mVpp`** | 按第四节表格选定 4 颗 LDO，并结合弹跳与 PSRR 收益决定是否在 `±5V_POST` 同款预留磁珠焊盘 |",
        f"| **5. 真实 `5 Ω` 热态 ESD** | `12V RUN UNPWR HOT_5R`：`I_JFE = {s5a['12V_RUN_UNPWR_HOT_5R']['i_jfe_ma']} mA`、`I_BAV = {s5a['12V_RUN_UNPWR_HOT_5R']['i_bav_a']} A`；`OPA161x RON=5Ω`：`B4/B5/OL` 最大输入电流 **`{max(max(v.values()) for v in s5b.values()):.2f} mA`** | **严禁依赖 `R_iso=4.7 Ω` 单独硬扛关机硬插**：`G6KU-2` **必须常开硬件互锁**，且核查 `OPA161x` 真实 `5 Ω` 下余量（详表见第五节） |",
        "",
        "---",
        "",
        "## 一、感性引线谐振与输入 RC 阻尼（`Rs = 5 Ω`, `100 kHz – 100 MHz`）",
        "",
        "| 阻尼方案 | `200 nH`: `OUT_10M` / `VIN_INT` | `500 nH`: `OUT_10M` / `VIN_INT` | `1 µH`: `OUT_10M` / `VIN_INT` | `Rs=50Ω` `f_hi` / `10M` | `en@100k/10M` (`Rs=0`) | `en@100k/10M` (`Rs=50Ω`) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for snm, e in s1_res.items():
        l2, l5, l1 = e["leads"]["200nH"], e["leads"]["500nH"], e["leads"]["1uH"]
        md.append(
            f"| `{snm}` | `{l2['out10m_pk_db']:+.2f}dB@{l2['out10m_fpk_mhz']}M` / `{l2['vin_pk_db']:+.2f}dB` "
            f"| `{l5['out10m_pk_db']:+.2f}dB@{l5['out10m_fpk_mhz']}M` / `{l5['vin_pk_db']:+.2f}dB` "
            f"| `{l1['out10m_pk_db']:+.2f}dB@{l1['out10m_fpk_mhz']}M` / `{l1['vin_pk_db']:+.2f}dB` "
            f"| `{e['bw50']['f_hi_mhz']}M / {e['bw50']['err10m_db']:+.3f}dB` "
            f"| `{e['noise']['Rs0']['100k']} / {e['noise']['Rs0']['10M']}` "
            f"| `{e['noise']['Rs50']['100k']} / {e['noise']['Rs50']['10M']}` |"
        )

    md.extend([
        "",
        "## 二、真实 BP 无极性电解 ESR 扫参（`Csum1/2` & `Cg_B*`）",
        "",
        "| 工况 | `OUT_100K` `f_lo` / `f_hi` / `d100` | `OUT_1M` `f_lo` / `f_hi` / `d100` | `OUT_10M` `Av` / `d100` / `d10m` / `f_hi` | `100 µV` 阶跃 `OS / t_r / tail` | 噪声 `10H/100H/1k/100k/10M` |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ])
    for enm, e in s2_res.items():
        a1, a2, a3 = e["ac"]["OUT_100K"], e["ac"]["OUT_1M"], e["ac"]["OUT_10M"]
        st, ns = e["step"], e["noise"]
        md.append(
            f"| `{enm}` | `{a1['f_lo']}Hz / {a1['f_hi_mhz']*1e3:.1f}kHz / {a1['d100']:+.3f}dB` "
            f"| `{a2['f_lo']}Hz / {a2['f_hi_mhz']:.3f}MHz / {a2['d100']:+.3f}dB` "
            f"| `{a3['av1k']:.3f} / {a3['d100']:+.3f} / {a3['d10m']:+.3f} / {a3['f_hi_mhz']:.3f}M` "
            f"| `{st['os_pct']}% / {st['tr_ns']}ns / {st['tail_mv']}mV` "
            f"| `{ns['10Hz']}/{ns['100Hz']}/{ns['1kHz']}/{ns['100kHz']}/{ns['10MHz']}` |"
        )

    md.extend([
        "",
        "## 三、`v13` 长窗过载恢复（`±1 V / 2 ms`, `0–15 s`）与 `Csum` 极性翻转压力",
        "",
        "### 3A. 长窗恢复（相对脉冲前基线）",
        "",
        "| 脉冲 / 节点 | `t_desat` (s) | `t_100mV` (s) | `t_10mV` (s) | `1 s` (V) | `3 s` (V) | `5 s` (V) | `10 s` (V) | `15 s` (V) |",
        "| :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for pol in ("pos_1V", "neg_1V"):
        for nd in ("VIN_INT", "OUT1", "OUT_100K", "OUT_1M", "OUT_10M"):
            r = s3a[pol][nd]
            md.append(f"| `{pol}` / `{nd}` | {r['t_desat_s']} | {r['t_100mv_s']} | {r['t_10mv_s']} | {r['r1']:+.4f} | {r['r3']:+.4f} | {r['r5']:+.4f} | {r['r10']:+.4f} | {r['r15']:+.4f} |")

    md.extend([
        "",
        "### 3B & 3C. `+1 V / 2 ms` 细步长峰值 & `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）",
        "",
        f"- **3B (`+1 V / 2 ms` 脉冲)**: `I(R_in_b1)={s3b['I_b1_ma']} mA`, `I(R_in_b2)={s3b['I_b2_ma']} mA`, `I(R_in_buf)={s3b['I_buf_ma']} mA`, `I(R_in_b2b)={s3b['I_b2b_ma']} mA`, `I(R_in_b3)={s3b['I_b3_ma']} mA`, `|V_id(OPA843)|={s3b['Vid_843_v']} V`。",
        f"- **3C (`t ≥ 299 ms` 翻转瞬态 / 全程峰值)**: `I_b1={s3c['I_b1_flip_ma']}/{s3c['I_b1_all_ma']} mA`, `I_b2={s3c['I_b2_flip_ma']}/{s3c['I_b2_all_ma']} mA`, `I_buf={s3c['I_buf_flip_ma']}/{s3c['I_buf_all_ma']} mA`, `I_b2b={s3c['I_b2b_flip_ma']}/{s3c['I_b2b_all_ma']} mA`, `I_b3={s3c['I_b3_flip_ma']}/{s3c['I_b3_all_ma']} mA`, `|V_id(OPA843)|={s3c['Vid_843_flip_v']} V`, `|OUT1_AC|_pk={s3c['out1ac_max_v']} V`。",
        "",
        "## 四、LDO 噪声红线反推（`M1` 失配，每轨 `< 5%` 噪声功率）与 `±5V_POST` 磁珠验证",
        "",
        "### 4A. 各轨最大允许 LDO 噪声密度 `e_LDO,max`（`nV/√Hz`，括注 `M1 PSRR dB`）",
        "",
        "| 节点 / 电源轨 | `10 Hz` | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for nd in ("OUT_100K", "OUT_10M"):
        for rn in ("+6V_FE", "-6V_FE", "+5V_POST", "-5V_POST"):
            cells = [f"{s4a_ldo[rn][nd][f]} ({s4a_psrr[rn][nd][f]})" for f in ldo_freqs]
            md.append(f"| `{nd}` / `{rn}` | " + " | ".join(cells) + " |")

    md.extend([
        "",
        "### 4B. `±5V_POST` 加装同款阻尼铁氧体磁珠验证",
        "",
        f"- **直流压降**：`+5V_POST_FILT` 降 **`{s4b['drop_p5_mv']} mV`**、`-5V_POST_FILT` 降 **`{s4b['drop_n5_mv']} mV`**。",
        f"- **传递函数峰化与衰减**：`+5V` `pk={s4b['xfer']['+5V_POST']['pk_db']:+.4f} dB`（`100k/1M/10M = {s4b['xfer']['+5V_POST']['at_100k']}/{s4b['xfer']['+5V_POST']['at_1m']}/{s4b['xfer']['+5V_POST']['at_10m']} dB`）；`-5V` `pk={s4b['xfer']['-5V_POST']['pk_db']:+.4f} dB`（`100k/1M/10M = {s4b['xfer']['-5V_POST']['at_100k']}/{s4b['xfer']['-5V_POST']['at_1m']}/{s4b['xfer']['-5V_POST']['at_10m']} dB`）。",
        f"- **`M1` 失配 `OUT_10M` `PSRR`（`100/1k/10k/100k/1M/10M`）**：`+5V` `{s4b['psrr_m1']['+5V_POST']}`；`-5V` `{s4b['psrr_m1']['-5V_POST']}`。",
        f"- **`1 Vpk @ 10 kHz` 过载轨弹跳**：`+5V_POST_FILT = {s4b['ol_p5_bnc_mv']} mVpp`、`-5V_POST_FILT = {s4b['ol_n5_bnc_mv']} mVpp`。",
        "",
        "## 五、真实热态（`55 °C`）低 `RON`（`5 Ω`）硅片 ESD 极限核查",
        "",
        "### 5A. 输入端保护对比（TI 默认 `50 Ω / 0.70 V` vs 热态 `5 Ω / 0.58 V`）",
        "",
        "| 工况 | `V_int` 峰 (V) | `I_S1` 峰 (A) | `I_BAV` 峰 (A) | **`I_JFE`/管 (mA)** |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ])
    for k, r in s5a.items():
        md.append(f"| `{k}` | {r['v_int_pk']:.3f} | {r['i_s1_a']:.3f} | {r['i_bav_a']:.3f} | **{r['i_jfe_ma']:.2f}** |")

    md.extend([
        "",
        "### 5B. `OPA161x` 内部 ESD `RON = 5 Ω` 压力测试（使用临时库副本，未改动原厂模型）",
        "",
        "| 工况 | `I(R_in_b1)` | `I(R_in_b2)` | `I(R_in_buf)` | `I(R_in_b2b)` | `I(R_in_b3)` | `I(U1:IN+)` | `I(U15:IN+)` |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for sn, r in s5b.items():
        md.append(f"| `{sn}` | {r['I_b1_ma']:.2f} mA | {r['I_b2_ma']:.2f} mA | {r['I_buf_ma']:.2f} mA | {r['I_b2b_ma']:.2f} mA | {r['I_b3_ma']:.2f} mA | {r['I_u1_ma']:.2f} mA | {r['I_u15_ma']:.2f} mA |")

    REPORT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT_MD} in {elapsed} s")
    cleanup_tmp()


if __name__ == "__main__":
    main()
