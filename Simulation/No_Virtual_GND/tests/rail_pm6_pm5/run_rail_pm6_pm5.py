import json
import math
import os
import re
import subprocess
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
SRC_CIR = THIS_DIR / "New_3Branch_pm6_pm5.cir"
BIAS_FILE = THIS_DIR / "pm6_pm5_bias.txt"
SUMMARY_JSON = Path(
    r"C:\Users\16879\.gemini\antigravity\brain\bd26bcb7-bc3e-480f-a815-dad06c8c8bd6\scratch\rail_pm6_pm5_summary.json"
)

TIMEOUT_S = 120
PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
NOISE_FREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]


def find_ltspice() -> str:
    candidates = [
        Path(r"C:\Users\16879\AppData\Local\Programs\ADI\LTspice\LTspice.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
        Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    raise FileNotFoundError("LTspice.exe not found in expected paths")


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

JFEX140_HIPINCH_SUBCKT = [
    ".SUBCKT JFEx140_HIP D G S VCH VCL",
    ".model DJFEx140_HIP D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
    ".model NJFEx140_HIP NJF (BETA=8.0m BETATCE=-0.22 VTO=-1.5 VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
    "J_J1         D G S NJFEx140_HIP",
    "D_D1         G D   DJFEx140_HIP",
    "X_U1         D VCH VCL ESD_OUT_JFEx140",
    "X_U2         G VCH VCL ESD_OUT_JFEx140",
    "X_U3         S VCH VCL ESD_OUT_JFEx140",
    ".ENDS JFEx140_HIP",
]

MMBFJ309_MIS_MODEL = [
    ".model MMBFJ309_MIS NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-1.875",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
]

MMBFJ309_HI_BATCH_MODELS = [
    ".model MMBFJ309_HI NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.5",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
    ".model MMBFJ309_HIMIS NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.3",
    "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
    "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
]


def load_base():
    return SRC_CIR.read_text(encoding="utf-8").splitlines()


def build_netlist(
    *,
    analysis_lines,
    options_line=".options solver=alt",
    use_bias=True,
    v2_line=None,
    v3_line=None,
    v4_line=None,
    v5_line=None,
    v6_line=None,
    rs_ohm=0.0,
    c10_c16_val=None,
    jfe_ds_kf=False,
    corner=None,
    extra_lines=None,
    save_nodes=None,
):
    out = []
    for l in load_base():
        s = l.strip()
        if s == ".end":
            continue
        if l.startswith(".ac "):
            continue
        if l.startswith(".options "):
            if options_line:
                out.append(options_line)
            continue
        if l.startswith(".nodeset "):
            if not use_bias:
                out.append(l)
            continue
        if l.startswith("V2 VIN 0 ") and v2_line is not None:
            out.append(v2_line)
            continue
        if l.startswith("V3 6V_FE 0 ") and v3_line is not None:
            out.append(v3_line)
            continue
        if l.startswith("V4 -6V_FE 0 ") and v4_line is not None:
            out.append(v4_line)
            continue
        if l.startswith("V5 5V_POST 0 ") and v5_line is not None:
            out.append(v5_line)
            continue
        if l.startswith("V6 -5V_POST 0 ") and v6_line is not None:
            out.append(v6_line)
            continue
        nl = l
        if rs_ohm > 0.0 and re.match(r"^(R_pre|R_run_sw)\s+VIN\s+", nl):
            nl = re.sub(r"\bVIN\b", "VIN_EXT", nl, count=1)
        if c10_c16_val is not None and re.match(r"^C10 VO1\+ OUT1 ", nl):
            nl = f"C10 VO1+ OUT1 {c10_c16_val}"
        if c10_c16_val is not None and re.match(r"^C16 VO2\+ OUT2 ", nl):
            nl = f"C16 VO2+ OUT2 {c10_c16_val}"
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
        elif corner == "M2":
            if re.match(r"^JF[13]\s+", nl):
                nl = nl.replace("MMBFJ309", "MMBFJ309_HIMIS")
            elif re.match(r"^JF[24]\s+", nl):
                nl = nl.replace("MMBFJ309", "MMBFJ309_HI")
            elif nl.startswith("R40 6V_JFET N010 "):
                nl = "R40 -6V_FE N010 10K"
            elif nl.startswith("R39 N010 0 "):
                nl = "R39 N010 0 1.1K"
            elif nl.startswith("R4 6V_JFET N024 "):
                nl = "R4 -6V_FE N024 10K"
            elif nl.startswith("R3 N024 0 "):
                nl = "R3 N024 0 1.1K"
        elif corner == "M3":
            if re.match(r"^X§U[2367]\s+", nl):
                nl = nl.replace("JFEx140", "JFEx140_HIP")
            elif nl.startswith("R40 6V_JFET N010 "):
                nl = "R40 6V_JFET N010 6.8K"
            elif nl.startswith("R4 6V_JFET N024 "):
                nl = "R4 6V_JFET N024 6.8K"
        out.append(nl)

    if rs_ohm > 0.0:
        out.append(f"Rs_ext VIN VIN_EXT {rs_ohm}")

    if jfe_ds_kf:
        out.extend(JFEX140_DS_SUBCKT)

    if corner == "M1":
        out.append("Cpar_vo1m VO1- 0 0.5pF")
        out.append("Cpar_vo2m VO2- 0 0.5pF")
        out.extend(JFEX140_MIS_SUBCKT)
        out.extend(MMBFJ309_MIS_MODEL)
    elif corner == "M2":
        out.extend(MMBFJ309_HI_BATCH_MODELS)
    elif corner == "M3":
        out.extend(JFEX140_HIPINCH_SUBCKT)

    if use_bias and BIAS_FILE.exists():
        out.append(f".loadbias {BIAS_FILE.name}")

    if extra_lines:
        out.extend(extra_lines)

    if save_nodes:
        out.append(".save " + " ".join(save_nodes))

    if isinstance(analysis_lines, str):
        out.append(analysis_lines)
    else:
        out.extend(analysis_lines)

    out.append(".end")
    return "\n".join(out) + "\n"


def parse_raw_ascii(raw_p: Path, is_complex: bool):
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
    for _ in range(npts):
        if i >= len(lines):
            break
        tok0 = lines[i].strip().split()[1]
        if is_complex:
            re0, _ = tok0.split(",")
            data[names[0]].append(float(re0))
        else:
            data[names[0]].append(float(tok0))
        i += 1
        for v in range(1, nvars):
            tok = lines[i].strip().split()[0]
            if is_complex:
                rv, iv = tok.split(",")
                data[names[v]].append(math.hypot(float(rv), float(iv)))
            else:
                data[names[v]].append(float(tok))
            i += 1
    return data


def run_ltspice(tag: str, netlist: str, is_complex: bool, timeout_s: int = TIMEOUT_S):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    try:
        r = subprocess.run(
            [LTSPICE, "-b", "-ascii", str(cir)],
            cwd=str(THIS_DIR),
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return None, f"TIMEOUT after {timeout_s}s", time.monotonic() - t0
    dt = time.monotonic() - t0
    log_p = cir.with_suffix(".log")
    raw_p = cir.with_suffix(".raw")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0 or not raw_p.exists():
        return None, f"rc={r.returncode} raw_exists={raw_p.exists()} errs={extract_err_lines(log_txt)}", dt
    for err_kw in ("Fatal Error", "Trouble releasing nodesets", "Simulation Failed"):
        if err_kw in log_txt:
            return None, f"SPICE error ({err_kw}): {extract_err_lines(log_txt)}", dt
    data = parse_raw_ascii(raw_p, is_complex=is_complex)
    return data, log_txt, dt


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try:
            p.unlink()
        except OSError:
            pass


def interp_xy(xs, ys, x_target, log_x=True):
    if x_target <= xs[0]:
        return ys[0]
    if x_target >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= x_target <= x1:
            if log_x and x0 > 0 and x1 > 0:
                t = (math.log(x_target) - math.log(x0)) / (math.log(x1) - math.log(x0))
            else:
                t = (x_target - x0) / (x1 - x0) if x1 != x0 else 0.0
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(freqs, mags):
    m1k = interp_xy(freqs, mags, 1e3, log_x=True)
    av_1k_db = 20.0 * math.log10(max(m1k, 1e-30))
    m10m = interp_xy(freqs, mags, 10e6, log_x=True)
    err_10m_db = 20.0 * math.log10(max(m10m, 1e-30)) - av_1k_db
    hi_30m = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 30e6]
    hi_100m = [m for f, m in zip(freqs, mags) if 30e6 <= f <= 100e6]
    pk_30m = (20.0 * math.log10(max(max(hi_30m), 1e-30)) - av_1k_db) if hi_30m else float("nan")
    pk_100m = (20.0 * math.log10(max(max(hi_100m), 1e-30)) - av_1k_db) if hi_100m else float("nan")
    thr = m1k / math.sqrt(2.0)
    f_hi = freqs[-1]
    bw_found = False
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            bw_found = True
            break
    f_lo = freqs[0]
    for j in range(len(freqs) - 1, 0, -1):
        if freqs[j] <= 1e3 and mags[j] >= thr and mags[j - 1] < thr:
            t = (thr - mags[j]) / (mags[j - 1] - mags[j])
            f_lo = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j - 1]) - math.log(freqs[j])))
            break
    return {
        "av_1k_db": round(av_1k_db, 3),
        "f_lo_hz": round(f_lo, 3),
        "f_hi_mhz": round(f_hi / 1e6, 4) if bw_found else f">{freqs[-1]/1e6:.1f}",
        "err_10m_db": round(err_10m_db, 3),
        "pk_100k_30m_db": round(pk_30m, 3),
        "pk_30m_100m_db": round(pk_100m, 3),
    }


def analyze_recovery(t, v, t_fall=4.01e-3, t_base=1.0e-3):
    v_base = interp_xy(t, v, t_base, log_x=False)
    v_max = max(v)
    v_min = min(v)
    t_desat = 0.0
    last_sat_idx = -1
    for idx, (ti, vi) in enumerate(zip(t, v)):
        if ti >= t_fall and (vi <= -4.5 or vi >= 4.5):
            last_sat_idx = idx
    if last_sat_idx >= 0:
        t_desat = (t[last_sat_idx + 1] - t_fall) if (last_sat_idx + 1 < len(t)) else float("inf")

    def settle(tol):
        last_out = -1
        for idx, (ti, vi) in enumerate(zip(t, v)):
            if ti >= t_fall and abs(vi - v_base) > tol:
                last_out = idx
        if last_out == -1:
            return 0.0
        if last_out + 1 < len(t):
            return t[last_out + 1] - t_fall
        return None

    t100 = settle(0.1)
    t10 = settle(0.01)

    def fmt(val):
        if val is None:
            return f">{(t[-1]-t_fall)*1e3:.0f}ms"
        if not math.isfinite(val):
            return "STUCK"
        return round(val * 1e3, 3)

    return {
        "v_base_v": round(v_base, 4),
        "v_min_v": round(v_min, 4),
        "v_max_v": round(v_max, 4),
        "t_desat_ms": fmt(t_desat),
        "t_100mv_ms": fmt(t100),
        "t_10mv_ms": fmt(t10),
        "resid_end_mv": round((v[-1] - v_base) * 1e3, 3),
    }


def extract_err_lines(log_txt: str) -> str:
    hits = [
        x.strip()
        for x in log_txt.splitlines()
        if any(k in x.lower() for k in ("fail", "error", "trouble", "singular", "time step", "pseudo", "source step"))
    ]
    return " | ".join(hits[-8:]) if hits else " | ".join(log_txt.splitlines()[-8:])


def run_ltspice_raw(tag: str, netlist: str, timeout_s: int = TIMEOUT_S):
    cir = THIS_DIR / f"_tmp_{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    t0 = time.monotonic()
    try:
        r = subprocess.run(
            [LTSPICE, "-b", str(cir)],
            cwd=str(THIS_DIR),
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return False, f"TIMEOUT after {timeout_s}s", time.monotonic() - t0
    dt = time.monotonic() - t0
    log_p = cir.with_suffix(".log")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    if r.returncode != 0:
        return False, f"rc={r.returncode} errs={extract_err_lines(log_txt)}", dt
    for err_kw in ("Fatal Error", "Trouble releasing nodesets", "Simulation Failed"):
        if err_kw in log_txt:
            return False, f"SPICE error ({err_kw}): {extract_err_lines(log_txt)}", dt
    return True, log_txt, dt


def filter_named_nodeset(raw_bias_text: str) -> str:
    # Strip auto-numbered V(n0xx)=... tokens while preserving named and subcircuit internal nodes
    toks = re.findall(r"V\([^)]+\)=[^\s]+", raw_bias_text)
    kept = [t for t in toks if not re.match(r"^V\(n\d+\)=", t, re.IGNORECASE)]
    lines = [
        "* Named-only DC operating point bias file for ±6.0V FE + ±5.0V Post",
        f"* Kept {len(kept)}/{len(toks)} nodes (auto-named V(n0xx) stripped)",
    ]
    for i in range(0, len(kept), 6):
        lines.append(".nodeset " + " ".join(kept[i : i + 6]))
    return "\n".join(lines) + "\n"


def bootstrap_bias_file(tag: str, target_bias: Path, *, corner=None) -> bool:
    fe_bias = THIS_DIR / f"_tmp_{tag}_fe.txt"
    post_bias = THIS_DIR / f"_tmp_{tag}_post.txt"
    stitched = THIS_DIR / f"_tmp_{tag}_stitched.txt"
    exact_bias = THIS_DIR / f"_tmp_{tag}_exact.txt"
    for p in (fe_bias, post_bias, stitched, exact_bias):
        if p.exists():
            p.unlink()

    full_lines = build_netlist(
        analysis_lines=[],
        use_bias=False,
        v2_line="V2 VIN 0 0",
        corner=corner,
    ).splitlines()

    # Split into Front-End (preserving any appended corner .SUBCKT/.model/Cpar lines) and Post-Stage
    fe_lines = []
    post_lines = [
        "* Post-stage only OP",
        r".lib ..\..\..\models\OPA161x.LIB",
        r".lib ..\..\..\models\OPA843_LT2410.lib",
        "V5 5V_POST 0 5V",
        "V6 -5V_POST 0 -5V",
    ]
    in_post = False
    in_corner_defs = False
    for l in full_lines:
        s = l.strip()
        if s == ".end" or l.startswith((".ac ", ".nodeset ", ".options ")):
            continue
        if "3-BRANCH POST-STAGE" in l:
            in_post = True
            continue
        if not in_post:
            fe_lines.append(l)
        else:
            # Corner subcircuits/models/Cpar appended after default loads belong to FE
            if s.startswith(("Cpar_", ".model ", ".SUBCKT ", ".subckt ")):
                in_corner_defs = True
            if in_corner_defs:
                fe_lines.append(l)
                if s.startswith((".ENDS", ".ends")):
                    in_corner_defs = False
            else:
                if not l.startswith(("Csum", "Rsum1", "Rsum2")):
                    post_lines.append(l)

    fe_lines += [".options solver=alt", f".savebias {fe_bias.name} internal", ".op", ".end"]
    post_lines += [".options solver=alt", f".savebias {post_bias.name} internal", ".op", ".end"]

    ok_fe, err_fe, dt_fe = run_ltspice_raw(f"{tag}_fe_op", "\n".join(fe_lines) + "\n", timeout_s=60)
    if not ok_fe or not fe_bias.exists():
        print(f"  [FAIL] {tag} FE-only .op failed ({dt_fe:.2f}s): {err_fe[:240]}")
        return False
    ok_post, err_post, dt_post = run_ltspice_raw(f"{tag}_post_op", "\n".join(post_lines) + "\n", timeout_s=60)
    if not ok_post or not post_bias.exists():
        print(f"  [FAIL] {tag} Post-only .op failed ({dt_post:.2f}s): {err_post[:240]}")
        return False

    # Stitch tokens from FE and Post bias files (deduplicated case-insensitively)
    toks = []
    seen = set()
    for bf in (fe_bias, post_bias):
        for m in re.finditer(r"V\(([^)]+)\)=([^\s]+)", bf.read_text(encoding="utf-8", errors="replace")):
            k = m.group(1).lower()
            if k not in seen:
                seen.add(k)
                toks.append(f"V({m.group(1)})={m.group(2)}")
    stitched_txt = "\n".join(".nodeset " + " ".join(toks[i : i + 6]) for i in range(0, len(toks), 6)) + "\n"
    stitched.write_text(stitched_txt, encoding="utf-8")

    # Refine exact DC operating point on the full unmodified coupled netlist
    op_net = build_netlist(
        analysis_lines=[f".savebias {exact_bias.name} internal", ".op"],
        use_bias=False,
        v2_line="V2 VIN 0 0",
        corner=corner,
        extra_lines=[f".loadbias {stitched.name}"],
    )
    ok_op, oerr, odt = run_ltspice_raw(f"{tag}_refine_op", op_net, timeout_s=60)
    if not ok_op or not exact_bias.exists():
        print(f"  [FAIL] {tag} exact .op refinement failed ({odt:.2f}s): {oerr[:240]}")
        return False

    filtered = filter_named_nodeset(exact_bias.read_text(encoding="utf-8", errors="replace"))
    target_bias.write_text(filtered, encoding="utf-8")
    print(f"  [OK] {tag} split-stitch OP ready (FE={dt_fe:.2f}s, Post={dt_post:.2f}s, Refine={odt:.2f}s)")
    return True


def generate_bias_and_test1():
    print("\n================ TEST 1: DC OPERATING POINT & POWER BUDGET ================")
    if BIAS_FILE.exists():
        BIAS_FILE.unlink()
    if not bootstrap_bias_file("t1", BIAS_FILE, corner=None):
        return {"error": "Failed to generate exact settled bias file"}

    op_net = build_netlist(
        analysis_lines=".op",
        use_bias=True,
        v2_line="V2 VIN 0 0",
    )
    data, err, dt = run_ltspice("t1_op", op_net, is_complex=False)
    if data is None:
        print(f"  [FAIL] Test 1 OP ({dt:.2f}s): {err}")
        return {"error": err}

    def gv(k):
        return data[k][0] if k in data else float("nan")

    v_6v_jfet = gv("v(6v_jfet)")
    v_n016 = gv("v(n016)")
    v_n015 = gv("v(n015)")
    v_n011 = gv("v(n011)")
    v_n010 = gv("v(n010)")
    v_vo1m = gv("v(vo1-)")
    v_vo1p = gv("v(vo1+)")
    v_out1 = gv("v(out1)")
    v_out2 = gv("v(out2)")
    v_vsum = gv("v(vsum)")
    v_out10m = gv("v(out_10m)")
    v_n017 = gv("v(n017)")

    vds_u2 = v_n011 - v_n015
    vds_jf1 = v_vo1m - v_n011
    i_r6 = (v_6v_jfet - v_vo1m) / 1300.0
    i_v3 = gv("i(v3)")
    i_v4 = gv("i(v4)")
    i_v5 = gv("i(v5)")
    i_v6 = gv("i(v6)")

    p_fe = abs(6.0 * i_v3) + abs(-6.0 * i_v4)
    p_post = abs(5.0 * i_v5) + abs(-5.0 * i_v6)

    res = {
        "elapsed_s": round(dt, 2),
        "bias_exists": BIAS_FILE.exists(),
        "v_6v_jfet": round(v_6v_jfet, 4),
        "v_n016": round(v_n016, 4),
        "v_n017": round(v_n017, 4),
        "v_n015": round(v_n015, 4),
        "v_n011": round(v_n011, 4),
        "v_n010": round(v_n010, 4),
        "v_vo1m": round(v_vo1m, 4),
        "v_vo1p": round(v_vo1p, 4),
        "vds_u2": round(vds_u2, 4),
        "vds_jf1": round(vds_jf1, 4),
        "i_r6_ma": round(i_r6 * 1e3, 4),
        "v_out1": round(v_out1, 4),
        "v_out2": round(v_out2, 4),
        "v_vsum": round(v_vsum, 4),
        "v_out_10m": round(v_out10m, 4),
        "u1_cm_margin_v": round(v_n016 - (-4.0), 4),
        "u5_cm_margin_v": round(4.0 - max(v_vo1m, v_vo1p), 4),
        "vce_u4_v": round(v_n015 - v_n017, 4),
        "i_v3_ma": round(i_v3 * 1e3, 3),
        "i_v4_ma": round(i_v4 * 1e3, 3),
        "i_v5_ma": round(i_v5 * 1e3, 3),
        "i_v6_ma": round(i_v6 * 1e3, 3),
        "p_fe_w": round(p_fe, 4),
        "p_post_w": round(p_post, 4),
        "p_total_w": round(p_fe + p_post, 4),
    }
    print(f"  [OK] OP ({dt:.2f}s), bias_saved={res['bias_exists']}")
    print(f"    6V_JFET={v_6v_jfet:.4f}V  VO1-={v_vo1m:.4f}V  VO1+={v_vo1p:.4f}V  U5_CM_margin={res['u5_cm_margin_v']:.4f}V")
    print(f"    N016={v_n016:.4f}V  U1_CM_margin={res['u1_cm_margin_v']:.4f}V  Vce(U4)={res['vce_u4_v']:.4f}V")
    print(f"    N015={v_n015:.4f}V  N011={v_n011:.4f}V  N010(VG)={v_n010:.4f}V")
    print(f"    Vds(U2)={vds_u2:.4f}V  Vds(JF1)={vds_jf1:.4f}V  I(R6)={res['i_r6_ma']:.3f}mA")
    print(f"    OUT1={v_out1:+.4f}V  OUT2={v_out2:+.4f}V  VSUM={v_vsum:+.4f}V  OUT_10M={v_out10m:+.4f}V")
    print(f"    Supply I: V3(+6)={res['i_v3_ma']:+.2f}mA  V4(-6)={res['i_v4_ma']:+.2f}mA  V5(+5)={res['i_v5_ma']:+.2f}mA  V6(-5)={res['i_v6_ma']:+.2f}mA")
    print(f"    Power: FE={p_fe:.3f}W  Post={p_post:.3f}W  Total={p_fe+p_post:.3f}W")
    return res


def test2_ac():
    print("\n================ TEST 2: AC RESPONSE (1 Hz - 100 MHz) ================")
    res = {}
    for label, c10_val in [("baseline_C10_2pF", None), ("dnp_C10_0p2pF", "0.2pF")]:
        net = build_netlist(
            analysis_lines=".ac dec 100 1 100Meg",
            v2_line="V2 VIN 0 AC 1",
            c10_c16_val=c10_val,
            save_nodes=["V(OUT1)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
        )
        data, err, dt = run_ltspice(f"t2_{label}", net, is_complex=True)
        if data is None:
            print(f"  [FAIL] {label} ({dt:.2f}s): {err}")
            res[label] = {"error": err}
            continue
        f = data["frequency"]
        row = {"elapsed_s": round(dt, 2)}
        print(f"  --- {label} ({dt:.2f}s) ---")
        for nd in ["OUT1", "OUT_100K", "OUT_1M", "OUT_10M"]:
            m = ac_metrics(f, data[f"v({nd.lower()})"])
            row[nd] = m
            print(
                f"    {nd:8s}: Av@1k={m['av_1k_db']:.2f}dB  BW=[{m['f_lo_hz']}Hz, {m['f_hi_mhz']}MHz]  "
                f"10M={m['err_10m_db']:+.2f}dB  pk[100k-30M]={m['pk_100k_30m_db']:+.2f}dB  pk[30-100M]={m['pk_30m_100m_db']:+.2f}dB"
            )
        res[label] = row
    return res


def test3_noise():
    print("\n================ TEST 3: NOISE (Rs=0, Rs=50, Datasheet KF) ================")
    res = {}
    cases = [
        ("Rs0_repoKF_OUT_100K", "OUT_100K", 0.0, False),
        ("Rs0_repoKF_OUT_1M", "OUT_1M", 0.0, False),
        ("Rs0_repoKF_OUT_10M", "OUT_10M", 0.0, False),
        ("Rs50_repoKF_OUT_100K", "OUT_100K", 50.0, False),
        ("Rs50_repoKF_OUT_10M", "OUT_10M", 50.0, False),
        ("Rs0_dsKF2p6e18_OUT_100K", "OUT_100K", 0.0, True),
        ("Rs0_dsKF2p6e18_OUT_10M", "OUT_10M", 0.0, True),
    ]
    lbls = ["1Hz", "10Hz", "100Hz", "1kHz", "100kHz", "1MHz", "10MHz"]
    for tag, nd, rs, ds_kf in cases:
        net = build_netlist(
            analysis_lines=f".noise V({nd}) V2 dec 40 1 20Meg",
            v2_line="V2 VIN 0 0",
            rs_ohm=rs,
            jfe_ds_kf=ds_kf,
            save_nodes=["V(inoise)", "V(onoise)"],
        )
        data, err, dt = run_ltspice(f"t3_{tag}", net, is_complex=False)
        if data is None:
            print(f"  [FAIL] {tag} ({dt:.2f}s): {err}")
            res[tag] = {"error": err}
            continue
        fn = data["frequency"]
        inv = data["v(inoise)"]
        vals = {lbl: round(interp_xy(fn, inv, fv, log_x=True) * 1e9, 3) for fv, lbl in zip(NOISE_FREQS, lbls)}
        res[tag] = vals
        s = "  ".join(f"{k}={vals[k]:.3f}" for k in lbls)
        print(f"  {tag:24s} ({dt:.2f}s): {s}")
    return res


def test4_psrr():
    print("\n================ TEST 4: 4-RAIL PSRR (10 Hz - 20 MHz) ================")
    # First get reference Av@1k for OUT_100K and OUT_10M
    ac_net = build_netlist(
        analysis_lines=".ac dec 50 100 10k",
        v2_line="V2 VIN 0 AC 1",
        save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
    )
    ac_d, err, _ = run_ltspice("t4_ref", ac_net, is_complex=True)
    if ac_d is None:
        return {"error": f"ref AC failed: {err}"}
    ref_db = {
        nd: 20.0 * math.log10(max(interp_xy(ac_d["frequency"], ac_d[f"v({nd.lower()})"], 1e3, log_x=True), 1e-30))
        for nd in ["OUT_100K", "OUT_10M"]
    }

    rails = [
        ("PSRR_p6V_FE", dict(v3_line="V3 6V_FE 0 6V AC 1")),
        ("PSRR_m6V_FE", dict(v4_line="V4 -6V_FE 0 -6V AC 1")),
        ("PSRR_p5V_POST", dict(v5_line="V5 5V_POST 0 5V AC 1")),
        ("PSRR_m5V_POST", dict(v6_line="V6 -5V_POST 0 -5V AC 1")),
    ]
    res = {"ref_av1k_db": {k: round(v, 3) for k, v in ref_db.items()}}
    for rname, rkw in rails:
        p_net = build_netlist(
            analysis_lines=".ac dec 50 10 20Meg",
            v2_line="V2 VIN 0 0",
            save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
            **rkw,
        )
        p_d, err, dt = run_ltspice(f"t4_{rname}", p_net, is_complex=True)
        if p_d is None:
            print(f"  [FAIL] {rname}: {err}")
            res[rname] = {"error": err}
            continue
        fp = p_d["frequency"]
        rrow = {}
        for nd in ["OUT_100K", "OUT_10M"]:
            mp = p_d[f"v({nd.lower()})"]
            row = {}
            for fv in PSRR_FREQS:
                val = interp_xy(fp, mp, fv, log_x=True)
                row[f"{int(fv)}Hz"] = round(ref_db[nd] - 20.0 * math.log10(max(val, 1e-30)), 2)
            rrow[nd] = row
        res[rname] = rrow
        print(f"  {rname:14s} ({dt:.2f}s) OUT_100K: " + "  ".join(f"{k}:{v:.1f}" for k, v in rrow["OUT_100K"].items()))
        print(f"  {'':14s}         OUT_10M : " + "  ".join(f"{k}:{v:.1f}" for k, v in rrow["OUT_10M"].items()))
    return res


def test5_corners():
    print("\n================ TEST 5: SCREENED MMBFJ309 & JFE2140 CORNERS ================")
    corners = [
        ("M1_Worst_Screened_C3", "M1"),
        ("M2_HighPinchoff_J309_TrimVG", "M2"),
        ("M3_HighPinchoff_JFE2140", "M3"),
    ]
    res = {}
    for cname, cid in corners:
        print(f"\n  --- {cname} ---")
        crow = {}
        # OP (with fallback corner-specific bias bootstrap if nominal named bias fails)
        corner_bias_extra = None
        use_nom_bias = True
        op_net = build_netlist(
            analysis_lines=".op",
            v2_line="V2 VIN 0 0",
            use_bias=use_nom_bias,
            corner=cid,
            save_nodes=["V(6V_JFET)", "V(N010)", "V(N011)", "V(N015)", "V(VO1-)", "V(OUT1)", "V(OUT_10M)"],
        )
        op_d, err, dt = run_ltspice(f"t5_{cid}_op", op_net, is_complex=False)
        if op_d is None:
            print(f"    [WARN] OP with nominal bias failed ({dt:.2f}s); bootstrapping {cid} bias...")
            c_bias_p = THIS_DIR / f"_tmp_{cid}_bias.txt"
            if bootstrap_bias_file(f"t5_{cid}", c_bias_p, corner=cid):
                use_nom_bias = False
                corner_bias_extra = [f".loadbias {c_bias_p.name}"]
                op_net = build_netlist(
                    analysis_lines=".op",
                    v2_line="V2 VIN 0 0",
                    use_bias=False,
                    corner=cid,
                    extra_lines=corner_bias_extra,
                    save_nodes=["V(6V_JFET)", "V(N010)", "V(N011)", "V(N015)", "V(VO1-)", "V(OUT1)", "V(OUT_10M)"],
                )
                op_d, err, dt = run_ltspice(f"t5_{cid}_op_cb", op_net, is_complex=False)
        if op_d is None:
            print(f"    [FAIL] OP: {err}")
            crow["op"] = {"error": err}
        else:
            def gv(k):
                return op_d[k][0] if k in op_d else float("nan")
            vds_u2 = gv("v(n011)") - gv("v(n015)")
            vds_jf1 = gv("v(vo1-)") - gv("v(n011)")
            crow["op"] = {
                "v_6v_jfet": round(gv("v(6v_jfet)"), 4),
                "v_vg": round(gv("v(n010)"), 4),
                "v_n015": round(gv("v(n015)"), 4),
                "v_n011": round(gv("v(n011)"), 4),
                "v_vo1m": round(gv("v(vo1-)"), 4),
                "vds_u2": round(vds_u2, 4),
                "vds_jf1": round(vds_jf1, 4),
                "v_out1": round(gv("v(out1)"), 4),
                "v_out_10m": round(gv("v(out_10m)"), 4),
            }
            print(
                f"    OP ({dt:.2f}s): VG={crow['op']['v_vg']:+.3f}V  N015={crow['op']['v_n015']:.3f}V  "
                f"N011={crow['op']['v_n011']:.3f}V  Vds(U2)={vds_u2:.3f}V  Vds(JF1)={vds_jf1:.3f}V  OUT1={crow['op']['v_out1']:+.3f}V"
            )

        # AC
        ac_net = build_netlist(
            analysis_lines=".ac dec 100 1 100Meg",
            v2_line="V2 VIN 0 AC 1",
            use_bias=use_nom_bias,
            corner=cid,
            extra_lines=corner_bias_extra,
            save_nodes=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
        )
        ac_d, err, dt = run_ltspice(f"t5_{cid}_ac", ac_net, is_complex=True)
        av1k = {}
        if ac_d is None:
            print(f"    [FAIL] AC: {err}")
            crow["ac"] = {"error": err}
        else:
            f = ac_d["frequency"]
            crow["ac"] = {}
            for nd in ["OUT_10M", "OUT_1M"]:
                m = ac_metrics(f, ac_d[f"v({nd.lower()})"])
                crow["ac"][nd] = m
                av1k[nd] = m["av_1k_db"]
                print(
                    f"    AC {nd:8s}: Av@1k={m['av_1k_db']:.2f}dB  BW_hi={m['f_hi_mhz']}MHz  "
                    f"10M={m['err_10m_db']:+.2f}dB  pk[100k-30M]={m['pk_100k_30m_db']:+.2f}dB  pk[30-100M]={m['pk_30m_100m_db']:+.2f}dB"
                )

        # Noise at 100 kHz
        n_net = build_netlist(
            analysis_lines=".noise V(OUT_10M) V2 dec 30 1k 20Meg",
            v2_line="V2 VIN 0 0",
            use_bias=use_nom_bias,
            corner=cid,
            extra_lines=corner_bias_extra,
            save_nodes=["V(inoise)"],
        )
        n_d, err, dt = run_ltspice(f"t5_{cid}_n", n_net, is_complex=False)
        if n_d is None:
            crow["noise_10m"] = {"error": err}
        else:
            fn = n_d["frequency"]
            inv = n_d["v(inoise)"]
            crow["noise_10m"] = {
                "100kHz": round(interp_xy(fn, inv, 100e3, log_x=True) * 1e9, 3),
                "10MHz": round(interp_xy(fn, inv, 10e6, log_x=True) * 1e9, 3),
            }
            print(f"    Noise OUT_10M: 100kHz={crow['noise_10m']['100kHz']:.3f}  10MHz={crow['noise_10m']['10MHz']:.3f} nV/rtHz")

        # PSRR+_FE and PSRR-_FE on OUT_10M
        for pkey, pkw in [
            ("psrr_p6v", dict(v3_line="V3 6V_FE 0 6V AC 1")),
            ("psrr_m6v", dict(v4_line="V4 -6V_FE 0 -6V AC 1")),
        ]:
            p_net = build_netlist(
                analysis_lines=".ac dec 50 10 20Meg",
                v2_line="V2 VIN 0 0",
                use_bias=use_nom_bias,
                corner=cid,
                extra_lines=corner_bias_extra,
                save_nodes=["V(OUT_10M)"],
                **pkw,
            )
            p_d, err, dt = run_ltspice(f"t5_{cid}_{pkey}", p_net, is_complex=True)
            if p_d is None:
                crow[pkey] = {"error": err}
            else:
                fp = p_d["frequency"]
                mp = p_d["v(out_10m)"]
                ref = av1k.get("OUT_10M", 52.37)
                row = {
                    f"{int(fv)}Hz": round(ref - 20.0 * math.log10(max(interp_xy(fp, mp, fv, log_x=True), 1e-30)), 2)
                    for fv in PSRR_FREQS
                }
                crow[pkey] = row
                print(f"    {pkey.upper():8s} OUT_10M: " + "  ".join(f"{k}:{v:.1f}" for k, v in row.items()))
        res[cname] = crow
    return res


def test6_transient():
    print("\n================ TEST 6: TRANSIENT (STEP, SWING, OVERLOAD) ================")
    res = {}

    # 6A: Small-signal 100 uV step
    step_cases = [
        ("Step_50R", None),
        (
            "Step_115pF",
            [
                "Rload_10m_alt OUT_10M 0 1Meg",
                "Cload_10m_alt OUT_10M 0 115pF",
            ],
        ),
    ]
    for sname, extra in step_cases:
        if sname == "Step_115pF":
            # Replace Rload_10m 50R cleanly
            base_lines = []
            for l in load_base():
                if l.startswith("Rload_10m "):
                    base_lines.append("Rload_10m OUT_10M 0 1Meg")
                    base_lines.append("Cload_10m OUT_10M 0 115pF")
                elif l.startswith(".ac ") or l.startswith(".nodeset ") or l.startswith(".options ") or l.strip() == ".end":
                    continue
                elif l.startswith("V2 VIN 0 "):
                    base_lines.append("V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)")
                else:
                    base_lines.append(l)
            base_lines.append(".options solver=alt method=gear trtol=7")
            if BIAS_FILE.exists():
                base_lines.append(f".loadbias {BIAS_FILE.name}")
            base_lines.append(".save V(OUT_10M) V(OUT_10M_AMP)")
            base_lines.append(".tran 0 2.5u 0 5n")
            base_lines.append(".end")
            net = "\n".join(base_lines) + "\n"
        else:
            net = build_netlist(
                analysis_lines=".tran 0 2.5u 0 5n",
                options_line=".options solver=alt method=gear trtol=7",
                v2_line="V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)",
                save_nodes=["V(OUT_10M)", "V(OUT_10M_AMP)"],
            )
        d, err, dt = run_ltspice(f"t6_{sname}", net, is_complex=False)
        if d is None:
            print(f"  [FAIL] {sname}: {err}")
            res[sname] = {"error": err}
            continue
        t = d["time"]
        v = d["v(out_10m)"]
        vb = interp_xy(t, v, 0.45e-6, log_x=False)
        vf = interp_xy(t, v, 2.4e-6, log_x=False)
        dvf = vf - vb
        post = [(ti, vi - vb) for ti, vi in zip(t, v) if ti >= 0.5e-6]
        dvpk = max(y for _, y in post)
        os_pct = (dvpk / dvf - 1.0) * 100.0 if abs(dvf) > 1e-6 else float("nan")
        t10 = t90 = None
        for ti, y in post:
            if t10 is None and y >= 0.1 * dvf:
                t10 = ti
            if t90 is None and y >= 0.9 * dvf:
                t90 = ti
                break
        tr_ns = (t90 - t10) * 1e9 if (t10 and t90) else float("nan")
        tail = [vi for ti, vi in zip(t, v) if 1.8e-6 <= ti <= 2.4e-6]
        tail_p2p_mv = (max(tail) - min(tail)) * 1e3 if tail else float("nan")
        res[sname] = {
            "elapsed_s": round(dt, 2),
            "dv_fin_mv": round(dvf * 1e3, 3),
            "dv_pk_mv": round(dvpk * 1e3, 3),
            "overshoot_pct": round(os_pct, 2),
            "tr_ns": round(tr_ns, 2),
            "tail_1p8_2p4u_p2p_mv": round(tail_p2p_mv, 4),
        }
        print(f"  {sname:12s} ({dt:.2f}s): dV_fin={dvf*1e3:.2f}mV  OS={os_pct:+.1f}%  tr={tr_ns:.1f}ns  tail_p2p={tail_p2p_mv:.4f}mV")

    # 6B: Large-signal 1 kHz sine swing on OUT_10M (3.5 mVpk and 6.0 mVpk)
    for amp_label, amp_v in [("Swing_3p5mVpk", "3.5m"), ("Swing_6mVpk", "6m")]:
        net = build_netlist(
            analysis_lines=".tran 0 5m 0 2u",
            options_line=".options solver=alt method=gear trtol=7",
            v2_line=f"V2 VIN 0 SINE(0 {amp_v} 1k)",
            save_nodes=["V(OUT1)", "V(VSUM)", "V(OUT_10M)", "V(OUT_10M_AMP)"],
        )
        d, err, dt = run_ltspice(f"t6_{amp_label}", net, is_complex=False)
        if d is None:
            print(f"  [FAIL] {amp_label}: {err}")
            res[amp_label] = {"error": err}
            continue
        t = d["time"]
        idxs = [k for k, ti in enumerate(t) if ti >= 2.0e-3]
        v10 = [d["v(out_10m)"][k] for k in idxs]
        vamp = [d["v(out_10m_amp)"][k] for k in idxs]
        vsum = [d["v(vsum)"][k] for k in idxs]
        res[amp_label] = {
            "elapsed_s": round(dt, 2),
            "out_10m_min_v": round(min(v10), 4),
            "out_10m_max_v": round(max(v10), 4),
            "out_10m_amp_min_v": round(min(vamp), 4),
            "out_10m_amp_max_v": round(max(vamp), 4),
            "vsum_min_v": round(min(vsum), 4),
            "vsum_max_v": round(max(vsum), 4),
        }
        print(
            f"  {amp_label:14s} ({dt:.2f}s): OUT_10M=[{min(v10):+.3f}, {max(v10):+.3f}]V  "
            f"AMP=[{min(vamp):+.3f}, {max(vamp):+.3f}]V  VSUM=[{min(vsum):+.3f}, {max(vsum):+.3f}]V"
        )

    # 6C: Overload recovery
    ol_cases = [
        ("OL_10mV_pos", "V2 VIN 0 PULSE(0 10m 2ms 10u 10u 2ms 10)", ".tran 0 500ms 0 500u"),
        ("OL_1V_pos", "V2 VIN 0 PULSE(0 1 2ms 10u 10u 2ms 10)", ".tran 0 1s 0 1m"),
        ("OL_1V_neg", "V2 VIN 0 PULSE(0 -1 2ms 10u 10u 2ms 10)", ".tran 0 1s 0 1m"),
    ]
    for oname, v2, tr in ol_cases:
        net = build_netlist(
            analysis_lines=tr,
            options_line=".options solver=alt method=gear trtol=7",
            v2_line=v2,
            save_nodes=["V(VIN_INT)", "V(OUT1)", "V(VSUM)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
        )
        d, err, dt = run_ltspice(f"t6_{oname}", net, is_complex=False)
        if d is None:
            print(f"  [FAIL] {oname}: {err}")
            res[oname] = {"error": err}
            continue
        t = d["time"]
        orow = {"elapsed_s": round(dt, 2), "nodes": {}}
        print(f"  {oname} ({dt:.2f}s):")
        for nd in ["VIN_INT", "OUT1", "VSUM", "OUT_100K", "OUT_1M", "OUT_10M"]:
            k = f"v({nd.lower()})"
            if k not in d:
                continue
            ar = analyze_recovery(t, d[k])
            orow["nodes"][nd] = ar
            print(
                f"    {nd:8s}: min={ar['v_min_v']:+.3f}V  max={ar['v_max_v']:+.3f}V  "
                f"desat={ar['t_desat_ms']}  10mV={ar['t_10mv_ms']}  resid={ar['resid_end_mv']:+.2f}mV"
            )
        res[oname] = orow

    return res


def main():
    t0 = time.monotonic()
    print(f"Using LTspice: {LTSPICE}")
    summary = {}
    try:
        summary["test1_op"] = generate_bias_and_test1()
        if "error" not in summary["test1_op"]:
            summary["test2_ac"] = test2_ac()
            summary["test3_noise"] = test3_noise()
            summary["test4_psrr"] = test4_psrr()
            summary["test5_corners"] = test5_corners()
            summary["test6_transient"] = test6_transient()
    finally:
        SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
        SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        cleanup_tmp()
    print(f"\nALL DONE in {time.monotonic() - t0:.1f}s. Saved JSON to {SUMMARY_JSON}")


if __name__ == "__main__":
    main()
