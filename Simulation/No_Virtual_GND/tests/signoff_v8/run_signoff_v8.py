import json
import math
import re
import subprocess
import time
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
THIS_DIR = Path(__file__).resolve().parent
NVG = THIS_DIR.parent.parent
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
REL_MODELS = r"..\..\..\models"
REL_BIAS = r"..\.."

TIMEOUT_S = 90
PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
NOISE_FREQS = [10.0, 100e3, 10e6]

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


def load_v8_base():
    lines = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            lines.append(f".lib {REL_MODELS}\\{nm}")
        elif l.startswith(".loadbias "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            lines.append(f".loadbias {REL_BIAS}\\{nm}")
        elif l.startswith(".meas AC "):
            continue
        else:
            lines.append(l)
    return lines


def default_real_loads():
    return [
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
        "Rload_10m OUT_10M 0 50R",
    ]


def build_netlist(
    *,
    analysis_lines,
    options_line=".options solver=alt",
    v2_line=None,
    v3_line=None,
    v4_line=None,
    load_lines=None,
    extra_lines=None,
    pcb_asym=False,
    mismatch=False,
    rc_7v=False,
    temp_c=None,
    save_nodes=None,
):
    base = load_v8_base()
    out = []
    for l in base:
        if l.startswith("V2 VIN 0 ") and v2_line is not None:
            out.append(v2_line)
        elif l.startswith("V3 7V 0 ") and v3_line is not None:
            out.append(v3_line)
        elif l.startswith("V4 -3V 0 ") and v4_line is not None:
            out.append(v4_line)
        elif l.startswith(".options "):
            if options_line:
                out.append(options_line)
        elif l.startswith(".ac "):
            continue
        elif l.strip() == ".end":
            continue
        else:
            nl = l
            if rc_7v:
                if re.match(r"^(R6|R7|R14|R17) 7V ", nl):
                    nl = nl.replace(" 7V ", " 7V_JFET ", 1)
            if mismatch:
                if re.match(r"^R6 ", nl):
                    nl = re.sub(r"1\.5K\s*$", "1.5015K", nl)
                elif re.match(r"^R14 ", nl):
                    nl = re.sub(r"1\.5K\s*$", "1.5015K", nl)
                elif re.match(r"^X§U2\s+", nl) or re.match(r"^X§U6\s+", nl):
                    nl = nl.replace("JFEx140", "JFEx140_MIS")
                elif re.match(r"^JF1\s+", nl) or re.match(r"^JF3\s+", nl):
                    nl = nl.replace("MMBFJ309", "MMBFJ309_MIS")
            out.append(nl)

    if load_lines is None:
        out.extend(default_real_loads())
    else:
        out.extend(load_lines)

    if pcb_asym:
        out.append("Cpar_vo1m VO1- 0 0.5pF")
        out.append("Cpar_vo2m VO2- 0 0.5pF")

    if mismatch:
        out.extend(JFEX140_MIS_SUBCKT)
        out.extend(MMBFJ309_MIS_MODEL)

    if rc_7v:
        out.extend([
            "Rfilt_7V 7V 7V_JFET 22R",
            "Cfilt_10u 7V_JFET 0 10uF",
            "Cfilt_100n 7V_JFET 0 100nF Lser=1nH",
            "Cfilt_10n 7V_JFET 0 10nF Lser=0.6nH",
        ])

    if extra_lines:
        out.extend(extra_lines)

    if temp_c is not None:
        out.append(f".temp {temp_c}")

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


def cleanup_tmp():
    for p in THIS_DIR.glob("_tmp_*"):
        try:
            p.unlink()
        except OSError:
            pass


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
        tail = "\n".join(log_txt.splitlines()[-15:])
        return None, f"rc={r.returncode} raw_exists={raw_p.exists()} log_tail={tail}", dt
    # Check fatal errors in log
    for err_kw in ("Fatal Error", "Trouble releasing nodesets", "Simulation Failed"):
        if err_kw in log_txt:
            return None, f"SPICE error ({err_kw}): {log_txt[-400:]}", dt
    data = parse_raw_ascii(raw_p, is_complex=is_complex)
    return data, log_txt, dt


def interp_log_or_lin(xs, ys, x_target, log_x=True):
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
    m1k = interp_log_or_lin(freqs, mags, 1e3, log_x=True)
    av_1k_db = 20.0 * math.log10(max(m1k, 1e-30))
    m10m = interp_log_or_lin(freqs, mags, 10e6, log_x=True)
    err_10m_db = 20.0 * math.log10(max(m10m, 1e-30)) - av_1k_db
    # peak in 100k..20M
    hi_mags = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 20e6]
    pk_db = (20.0 * math.log10(max(max(hi_mags), 1e-30)) - av_1k_db) if hi_mags else float("nan")
    # -3 dB upper BW (starting from 1 kHz upward)
    thr = m1k / math.sqrt(2.0)
    f_hi = freqs[-1]
    bw_found = False
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            # log interpolation
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            bw_found = True
            break
    # -3 dB lower BW (from 1 kHz downward)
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
        "pk_100k_20m_db": round(pk_db, 3),
    }


def analyze_recovery(t, v, t_fall=4.01e-3, t_base=1.0e-3):
    v_base = interp_log_or_lin(t, v, t_base, log_x=False)
    v_max = max(v)
    v_min = min(v)
    # Find last sample index outside linear window (-2.5, +6.0) after t_fall
    t_desat = 0.0
    last_sat_idx = -1
    for idx, (ti, vi) in enumerate(zip(t, v)):
        if ti >= t_fall and (vi <= -2.5 or vi >= 6.0):
            last_sat_idx = idx
    if last_sat_idx >= 0:
        if last_sat_idx + 1 < len(t):
            t_desat = t[last_sat_idx + 1] - t_fall
        else:
            t_desat = float("inf")

    def settle_time(tol):
        last_out = -1
        for idx, (ti, vi) in enumerate(zip(t, v)):
            if ti >= t_fall and abs(vi - v_base) > tol:
                last_out = idx
        if last_out == -1:
            return 0.0
        if last_out + 1 < len(t):
            return t[last_out + 1] - t_fall
        return None  # > t_stop

    t_100mv = settle_time(0.1)
    t_10mv = settle_time(0.01)
    v_end = v[-1]
    resid_mv = (v_end - v_base) * 1e3

    # Oscillation check on tail: t > max(10ms, t_fall + t_desat + 5ms)
    t_tail_start = max(0.01, (t_fall + (t_desat if math.isfinite(t_desat) else 0.0)) + 0.005)
    tail_pairs = [(ti, vi) for ti, vi in zip(t, v) if ti >= t_tail_start]
    sign_changes = 0
    max_rebound_mv = 0.0
    if len(tail_pairs) >= 4:
        prev_d = None
        extrema = [tail_pairs[0][1]]
        for k in range(1, len(tail_pairs)):
            dv = tail_pairs[k][1] - tail_pairs[k - 1][1]
            if abs(dv) < 1e-4:  # ignore < 0.1 mV numerical noise
                continue
            d = 1 if dv > 0 else -1
            if prev_d is not None and d != prev_d:
                sign_changes += 1
                extrema.append(tail_pairs[k - 1][1])
            prev_d = d
        extrema.append(tail_pairs[-1][1])
        # Ignore first monotonic recovery segment; check rebounds after first extremum
        if len(extrema) >= 3:
            rebounds = [abs(extrema[k] - extrema[k - 1]) * 1e3 for k in range(2, len(extrema))]
            max_rebound_mv = max(rebounds) if rebounds else 0.0

    def fmt_t(val):
        if val is None:
            return f">{(t[-1] - t_fall)*1e3:.0f}ms"
        if not math.isfinite(val):
            return "STUCK_SAT"
        return round(val * 1e3, 3)

    return {
        "v_base_v": round(v_base, 4),
        "v_min_v": round(v_min, 4),
        "v_max_v": round(v_max, 4),
        "t_desat_ms": fmt_t(t_desat),
        "t_100mv_ms": fmt_t(t_100mv),
        "t_10mv_ms": fmt_t(t_10mv),
        "resid_end_mv": round(resid_mv, 3),
        "tail_sign_changes": sign_changes,
        "tail_max_rebound_mv": round(max_rebound_mv, 3),
    }


def run_group1():
    print("\n================ GROUP 1: OVERLOAD RECOVERY ================")
    save_nodes = ["V(VIN)", "V(VIN_INT)", "V(OUT1)", "V(VSUM)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"]
    cases = [
        ("g1_OL_10mV_pos", "V2 VIN 0 PULSE(0 10m 2ms 10u 10u 2ms 10)", ".tran 0 500ms 0 500u"),
        ("g1_OL_1V_pos", "V2 VIN 0 PULSE(0 1 2ms 10u 10u 2ms 10)", ".tran 0 1s 0 1m"),
        ("g1_OL_1V_neg", "V2 VIN 0 PULSE(0 -1 2ms 10u 10u 2ms 10)", ".tran 0 1s 0 1m"),
    ]
    results = {}
    for tag, v2, tran_cmd in cases:
        net = build_netlist(
            analysis_lines=tran_cmd,
            options_line=".options solver=alt method=gear trtol=7",
            v2_line=v2,
            save_nodes=save_nodes,
        )
        data, log_or_err, dt = run_ltspice(tag, net, is_complex=False, timeout_s=90)
        if data is None:
            print(f"  [FAIL] {tag} ({dt:.2f}s): {log_or_err}")
            results[tag] = {"error": log_or_err, "elapsed_s": round(dt, 2)}
            continue
        t = data["time"]
        res = {"elapsed_s": round(dt, 2), "npts": len(t), "t_stop_s": round(t[-1], 4), "nodes": {}}
        print(f"  [OK] {tag} ({dt:.2f}s, {len(t)} pts, t_stop={t[-1]:.3f}s)")
        for nd in ["vin_int", "out1", "vsum", "out_100k", "out_1m", "out_10m"]:
            key = f"v({nd})"
            if key not in data:
                continue
            r = analyze_recovery(t, data[key])
            res["nodes"][nd.upper()] = r
            print(
                f"    {nd.upper():8s}: base={r['v_base_v']:+.4f}V  min={r['v_min_v']:+.3f}V  max={r['v_max_v']:+.3f}V  "
                f"desat={r['t_desat_ms']}ms  100mV={r['t_100mv_ms']}  10mV={r['t_10mv_ms']}  "
                f"resid={r['resid_end_mv']:+.2f}mV  rev={r['tail_sign_changes']} reb={r['tail_max_rebound_mv']:.2f}mV"
            )
        results[tag] = res
    return results


def run_group2():
    print("\n================ GROUP 2: PCB PARASITIC + MISMATCH + 7V RC ================")
    configs = [
        ("C0_v8_Nominal", dict(pcb_asym=False, mismatch=False, rc_7v=False)),
        ("C1_PCB_0p5pF_Asym", dict(pcb_asym=True, mismatch=False, rc_7v=False)),
        ("C2_PCB_Mismatch_NoRC", dict(pcb_asym=True, mismatch=True, rc_7v=False)),
        ("C3_PCB_Mismatch_With7VRC", dict(pcb_asym=True, mismatch=True, rc_7v=True)),
    ]
    results = {}
    for cname, kw in configs:
        print(f"\n  --- {cname} ---")
        cres = {}
        # 1. OP
        op_save = ["V(N010)", "V(N011)", "V(N015)", "V(VO1-)", "V(OUT1)", "V(OUT2)", "V(OUT_10M)"]
        if kw["rc_7v"]:
            op_save.append("V(7V_JFET)")
        op_net = build_netlist(
            analysis_lines=".op",
            v2_line="V2 VIN 0 0",
            save_nodes=op_save,
            **kw,
        )
        op_data, err, dt = run_ltspice(f"g2_{cname}_op", op_net, is_complex=False)
        if op_data is None:
            print(f"    [FAIL] OP ({dt:.2f}s): {err}")
            cres["op"] = {"error": err}
        else:
            def gv(k):
                return op_data[k][0] if k in op_data else float("nan")
            vds_u2 = gv("v(n011)") - gv("v(n015)")
            vds_jf1 = gv("v(vo1-)") - gv("v(n011)")
            cres["op"] = {
                "v_7v_jfet": round(gv("v(7v_jfet)"), 4) if kw["rc_7v"] else 7.0,
                "v_vg": round(gv("v(n010)"), 4),
                "vds_u2": round(vds_u2, 4),
                "vds_jf1": round(vds_jf1, 4),
                "v_out1": round(gv("v(out1)"), 4),
                "v_out2": round(gv("v(out2)"), 4),
                "v_out_10m": round(gv("v(out_10m)"), 4),
                "elapsed_s": round(dt, 2),
            }
            print(
                f"    OP ({dt:.2f}s): 7V_JFET={cres['op']['v_7v_jfet']:.3f}V  VG={cres['op']['v_vg']:.3f}V  "
                f"Vds(U2)={vds_u2:.3f}V  Vds(JF1)={vds_jf1:.3f}V  OUT1={cres['op']['v_out1']:+.3f}V  OUT2={cres['op']['v_out2']:+.3f}V"
            )

        # 2. AC
        ac_net = build_netlist(
            analysis_lines=".ac dec 100 1 30Meg",
            v2_line="V2 VIN 0 AC 1",
            save_nodes=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
            **kw,
        )
        ac_data, err, dt = run_ltspice(f"g2_{cname}_ac", ac_net, is_complex=True)
        av1k = {}
        if ac_data is None:
            print(f"    [FAIL] AC ({dt:.2f}s): {err}")
            cres["ac"] = {"error": err}
        else:
            f = ac_data["frequency"]
            cres["ac"] = {"elapsed_s": round(dt, 2)}
            for nd in ["OUT_100K", "OUT_1M", "OUT_10M"]:
                m = ac_metrics(f, ac_data[f"v({nd.lower()})"])
                cres["ac"][nd] = m
                av1k[nd] = m["av_1k_db"]
                print(
                    f"    AC {nd:8s}: Av@1k={m['av_1k_db']:.2f}dB  BW=[{m['f_lo_hz']}Hz, {m['f_hi_mhz']}MHz]  "
                    f"10M={m['err_10m_db']:+.2f}dB  pk={m['pk_100k_20m_db']:+.2f}dB"
                )

        # 3. Noise
        cres["noise"] = {}
        for nd in ["OUT_100K", "OUT_10M"]:
            n_net = build_netlist(
                analysis_lines=f".noise V({nd}) V2 dec 50 1 20Meg",
                v2_line="V2 VIN 0 0",
                save_nodes=["V(inoise)", "V(onoise)"],
                **kw,
            )
            n_data, err, dt = run_ltspice(f"g2_{cname}_n_{nd}", n_net, is_complex=False)
            if n_data is None:
                print(f"    [FAIL] Noise {nd} ({dt:.2f}s): {err}")
                cres["noise"][nd] = {"error": err}
            else:
                fn = n_data["frequency"]
                in_v = n_data["v(inoise)"]
                vals = {
                    lbl: round(interp_log_or_lin(fn, in_v, fv, log_x=True) * 1e9, 3)
                    for fv, lbl in zip(NOISE_FREQS, ["10Hz", "100kHz", "10MHz"])
                }
                cres["noise"][nd] = vals
                print(f"    Noise {nd:8s} ({dt:.2f}s): 10Hz={vals['10Hz']:.3f}  100kHz={vals['100kHz']:.3f}  10MHz={vals['10MHz']:.3f} nV/rtHz")

        # 4. PSRR+ and PSRR-
        cres["psrr_pos"] = {}
        cres["psrr_neg"] = {}
        for pkey, v3, v4 in [
            ("psrr_pos", "V3 7V 0 7V AC 1", "V4 -3V 0 -3V"),
            ("psrr_neg", "V3 7V 0 7V", "V4 -3V 0 -3V AC 1"),
        ]:
            p_net = build_netlist(
                analysis_lines=".ac dec 50 10 20Meg",
                v2_line="V2 VIN 0 0",
                v3_line=v3,
                v4_line=v4,
                save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
                **kw,
            )
            p_data, err, dt = run_ltspice(f"g2_{cname}_{pkey}", p_net, is_complex=True)
            if p_data is None:
                print(f"    [FAIL] {pkey} ({dt:.2f}s): {err}")
                cres[pkey] = {"error": err}
            else:
                fp = p_data["frequency"]
                for nd in ["OUT_100K", "OUT_10M"]:
                    mp = p_data[f"v({nd.lower()})"]
                    ref = av1k.get(nd, 0.0)
                    row = {}
                    for fv in PSRR_FREQS:
                        val = interp_log_or_lin(fp, mp, fv, log_x=True)
                        psrr_db = ref - 20.0 * math.log10(max(val, 1e-30))
                        row[f"{int(fv)}Hz"] = round(psrr_db, 2)
                    cres[pkey][nd] = row
                s100 = "  ".join(f"{k}:{v:.1f}" for k, v in cres[pkey]["OUT_100K"].items())
                s10m = "  ".join(f"{k}:{v:.1f}" for k, v in cres[pkey]["OUT_10M"].items())
                print(f"    {pkey.upper()} OUT_100K ({dt:.2f}s): {s100}")
                print(f"    {pkey.upper()} OUT_10M  ({dt:.2f}s): {s10m}")
        results[cname] = cres
    return results


def run_group3():
    print("\n================ GROUP 3A: TEMPERATURE SWEEP (0 / 27 / 55 C) ================")
    temp_res = {}
    for tc in [0, 27, 55]:
        print(f"\n  --- Temp = {tc} C ---")
        tres = {}
        op_net = build_netlist(
            analysis_lines=".op",
            v2_line="V2 VIN 0 0",
            temp_c=tc,
            save_nodes=["V(N010)", "V(N011)", "V(N015)", "V(VO1-)", "V(OUT1)", "V(OUT2)", "V(OUT_10M)"],
        )
        op_data, err, dt = run_ltspice(f"g3_t{tc}_op", op_net, is_complex=False)
        if op_data is None:
            print(f"    [FAIL] OP ({dt:.2f}s): {err}")
            tres["op"] = {"error": err}
        else:
            def gv(k):
                return op_data[k][0] if k in op_data else float("nan")
            vds_u2 = gv("v(n011)") - gv("v(n015)")
            vds_jf1 = gv("v(vo1-)") - gv("v(n011)")
            tres["op"] = {
                "v_vg": round(gv("v(n010)"), 4),
                "v_n015": round(gv("v(n015)"), 4),
                "v_n011": round(gv("v(n011)"), 4),
                "v_vo1m": round(gv("v(vo1-)"), 4),
                "vds_u2": round(vds_u2, 4),
                "vds_jf1": round(vds_jf1, 4),
                "v_out1": round(gv("v(out1)"), 4),
                "v_out2": round(gv("v(out2)"), 4),
                "v_out_10m": round(gv("v(out_10m)"), 4),
            }
            print(
                f"    OP ({dt:.2f}s): VG={tres['op']['v_vg']:.3f}V  Vds(U2)={vds_u2:.3f}V  Vds(JF1)={vds_jf1:.3f}V  "
                f"OUT1={tres['op']['v_out1']:+.3f}V  OUT2={tres['op']['v_out2']:+.3f}V  OUT_10M={tres['op']['v_out_10m']:+.3f}V"
            )

        ac_net = build_netlist(
            analysis_lines=".ac dec 100 1 30Meg",
            v2_line="V2 VIN 0 AC 1",
            temp_c=tc,
            save_nodes=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
        )
        ac_data, err, dt = run_ltspice(f"g3_t{tc}_ac", ac_net, is_complex=True)
        if ac_data is None:
            print(f"    [FAIL] AC ({dt:.2f}s): {err}")
            tres["ac"] = {"error": err}
        else:
            f = ac_data["frequency"]
            tres["ac"] = {}
            for nd in ["OUT_100K", "OUT_1M", "OUT_10M"]:
                m = ac_metrics(f, ac_data[f"v({nd.lower()})"])
                tres["ac"][nd] = m
                print(
                    f"    AC {nd:8s}: Av@1k={m['av_1k_db']:.2f}dB  BW=[{m['f_lo_hz']}Hz, {m['f_hi_mhz']}MHz]  "
                    f"10M={m['err_10m_db']:+.2f}dB  pk={m['pk_100k_20m_db']:+.2f}dB"
                )

        tres["noise"] = {}
        for nd in ["OUT_100K", "OUT_10M"]:
            n_net = build_netlist(
                analysis_lines=f".noise V({nd}) V2 dec 50 1 20Meg",
                v2_line="V2 VIN 0 0",
                temp_c=tc,
                save_nodes=["V(inoise)", "V(onoise)"],
            )
            n_data, err, dt = run_ltspice(f"g3_t{tc}_n_{nd}", n_net, is_complex=False)
            if n_data is None:
                print(f"    [FAIL] Noise {nd} ({dt:.2f}s): {err}")
                tres["noise"][nd] = {"error": err}
            else:
                fn = n_data["frequency"]
                in_v = n_data["v(inoise)"]
                vals = {
                    lbl: round(interp_log_or_lin(fn, in_v, fv, log_x=True) * 1e9, 3)
                    for fv, lbl in zip(NOISE_FREQS, ["10Hz", "100kHz", "10MHz"])
                }
                tres["noise"][nd] = vals
                print(f"    Noise {nd:8s} ({dt:.2f}s): 10Hz={vals['10Hz']:.3f}  100kHz={vals['100kHz']:.3f}  10MHz={vals['10MHz']:.3f} nV/rtHz")

        temp_res[f"{tc}C"] = tres

    print("\n================ GROUP 3B: OUT_10M SMALL-SIGNAL STEP (50R vs 1Meg//115pF) ================")
    step_res = {}
    step_cases = [
        (
            "Step_50R_Matched",
            [
                "Rscope_100k OUT_100K 0 1Meg",
                "Cscope_100k OUT_100K 0 115pF",
                "Rscope_1m OUT_1M 0 1Meg",
                "Cscope_1m OUT_1M 0 115pF",
                "Rload_10m OUT_10M 0 50R",
            ],
        ),
        (
            "Step_Unterm_115pF",
            [
                "Rscope_100k OUT_100K 0 1Meg",
                "Cscope_100k OUT_100K 0 115pF",
                "Rscope_1m OUT_1M 0 1Meg",
                "Cscope_1m OUT_1M 0 115pF",
                "Rload_10m OUT_10M 0 1Meg",
                "Cload_10m OUT_10M 0 115pF",
            ],
        ),
    ]
    solver_ladder = [
        (".options solver=alt method=gear trtol=7", ".tran 0 2.5u 0 5n"),
        (".options solver=alt method=gear trtol=7 reltol=3e-3", ".tran 0 2.5u 0 5n"),
        (".options solver=alt method=gear trtol=7 reltol=3e-3 cshunt=1e-16", ".tran 0 2.5u 0 5n"),
    ]

    for sname, llines in step_cases:
        sres = {}
        # AC first
        ac_net = build_netlist(
            analysis_lines=".ac dec 100 1 30Meg",
            v2_line="V2 VIN 0 AC 1",
            load_lines=llines,
            save_nodes=["V(OUT_10M)", "V(OUT_10M_AMP)"],
        )
        ac_data, err, dt = run_ltspice(f"g3b_{sname}_ac", ac_net, is_complex=True)
        if ac_data is not None:
            m = ac_metrics(ac_data["frequency"], ac_data["v(out_10m)"])
            m_amp = ac_metrics(ac_data["frequency"], ac_data["v(out_10m_amp)"])
            sres["ac_out_10m"] = m
            sres["ac_out_10m_amp"] = m_amp
            print(
                f"  AC {sname}: OUT_10M Av@1k={m['av_1k_db']:.2f}dB BW_hi={m['f_hi_mhz']}MHz "
                f"10M={m['err_10m_db']:+.2f}dB pk={m['pk_100k_20m_db']:+.2f}dB | "
                f"AMP pk={m_amp['pk_100k_20m_db']:+.2f}dB"
            )
        else:
            sres["ac_error"] = err
            print(f"  [FAIL] AC {sname}: {err}")

        # Step transient with fallback solver ladder
        step_ok = False
        for idx, (opt_ln, tran_ln) in enumerate(solver_ladder):
            st_net = build_netlist(
                analysis_lines=tran_ln,
                options_line=opt_ln,
                v2_line="V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)",
                load_lines=llines,
                save_nodes=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "V(OUT_10M_AMP)"],
            )
            st_data, err, dt = run_ltspice(f"g3b_{sname}_s{idx}", st_net, is_complex=False, timeout_s=90)
            if st_data is not None:
                t = st_data["time"]
                v10 = st_data["v(out_10m)"]
                v_base = interp_log_or_lin(t, v10, 0.45e-6, log_x=False)
                v_fin = interp_log_or_lin(t, v10, 2.4e-6, log_x=False)
                dv_fin = v_fin - v_base
                post = [(ti, vi - v_base) for ti, vi in zip(t, v10) if ti >= 0.5e-6]
                dv_pk = max(y for _, y in post)
                overshoot_pct = (dv_pk / dv_fin - 1.0) * 100.0 if abs(dv_fin) > 1e-6 else float("nan")
                # 10% - 90% rise time
                t10 = t90 = None
                for ti, y in post:
                    if t10 is None and y >= 0.1 * dv_fin:
                        t10 = ti
                    if t90 is None and y >= 0.9 * dv_fin:
                        t90 = ti
                        break
                tr_ns = (t90 - t10) * 1e9 if (t10 is not None and t90 is not None) else float("nan")
                # Ringing check: count extrema after t90
                ring_rebounds_mv = 0.0
                ring_cnt = 0
                if t90 is not None:
                    tail = [y for ti, y in post if ti >= t90]
                    if len(tail) >= 4:
                        pd = None
                        ext = [tail[0]]
                        for k in range(1, len(tail)):
                            d = tail[k] - tail[k - 1]
                            if abs(d) < 1e-5:
                                continue
                            s = 1 if d > 0 else -1
                            if pd is not None and s != pd:
                                ring_cnt += 1
                                ext.append(tail[k - 1])
                            pd = s
                        ext.append(tail[-1])
                        if len(ext) >= 3:
                            ring_rebounds_mv = max(abs(ext[k] - ext[k - 1]) * 1e3 for k in range(2, len(ext)))

                sres["step"] = {
                    "options": opt_ln,
                    "tran": tran_ln,
                    "elapsed_s": round(dt, 2),
                    "npts": len(t),
                    "v_base_mv": round(v_base * 1e3, 3),
                    "v_fin_mv": round(v_fin * 1e3, 3),
                    "dv_fin_mv": round(dv_fin * 1e3, 3),
                    "dv_pk_mv": round(dv_pk * 1e3, 3),
                    "overshoot_pct": round(overshoot_pct, 2),
                    "tr_10_90_ns": round(tr_ns, 2),
                    "tail_reversals": ring_cnt,
                    "tail_max_rebound_mv": round(ring_rebounds_mv, 3),
                }
                print(
                    f"  [OK] STEP {sname} ({dt:.2f}s, {opt_ln}): "
                    f"dV_fin={dv_fin*1e3:.2f}mV  dV_pk={dv_pk*1e3:.2f}mV  OS={overshoot_pct:+.1f}%  "
                    f"tr={tr_ns:.1f}ns  rev={ring_cnt} reb={ring_rebounds_mv:.2f}mV"
                )
                step_ok = True
                break
            else:
                print(f"  [RETRY] STEP {sname} attempt {idx} ({opt_ln}) failed ({dt:.2f}s): {err[:160]}")
        if not step_ok:
            sres["step"] = {"error": "All solver ladder attempts failed"}
        step_res[sname] = sres

    return {"temp_sweep": temp_res, "out10m_step": step_res}


def main():
    t0 = time.monotonic()
    summary = {}
    try:
        summary["group1"] = run_group1()
        summary["group2"] = run_group2()
        summary["group3"] = run_group3()
    finally:
        # Persist JSON in scratch or THIS_DIR? Write JSON next to script?
        # Plan says git status should only show run_signoff_v8.py and SIGNOFF_V8_RESULTS.md!
        # Write raw JSON into _tmp_summary.json then report & delete it after saving? Wait — better write to artifact scratch!
        out_json = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch\signoff_v8_summary.json")
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        cleanup_tmp()
    print(f"\nALL DONE in {time.monotonic() - t0:.1f}s. Saved summary to {out_json}")


if __name__ == "__main__":
    main()
