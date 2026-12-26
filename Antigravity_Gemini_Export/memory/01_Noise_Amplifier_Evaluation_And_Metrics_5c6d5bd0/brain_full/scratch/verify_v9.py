import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
NVG = REPO / "Simulation" / "No_Virtual_GND"
MODELS = REPO / "Simulation" / "models"
SCRATCH = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
STG = SCRATCH / "verify_v9"
BIAS_NAME = "3V_VGND_3Branch_bias_named.txt"
BIAS_PATH = NVG / BIAS_NAME
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
PSRR_CIR = NVG / "New_3Branch_with_7V_RC_Filter.cir"
NOISE_CIR = NVG / "New_3Branch_Noise_Breakdown.cir"
SRC_ASC = NVG / "New_3Branch_100k_1M_10M.asc"

NFREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]
NLBL = ["1Hz", "10Hz", "100Hz", "1kHz", "100kHz", "1MHz", "10MHz"]
PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]

REAL_LOADS = [
    "Rscope_100k OUT_100K 0 1Meg",
    "Cscope_100k OUT_100K 0 115pF",
    "Rscope_1m OUT_1M 0 1Meg",
    "Cscope_1m OUT_1M 0 115pF",
    "Rload_10m OUT_10M 0 50R",
]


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


def interp_xy(xs, ys, xt, log_x=True):
    if xt <= xs[0]:
        return ys[0]
    if xt >= xs[-1]:
        return ys[-1]
    for j in range(len(xs) - 1):
        x0, x1 = xs[j], xs[j + 1]
        if x0 <= xt <= x1:
            if log_x and x0 > 0 and x1 > 0:
                t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0))
            else:
                t = (xt - x0) / (x1 - x0) if x1 != x0 else 0.0
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(freqs, mags):
    m1k = interp_xy(freqs, mags, 1e3, True)
    av1k = 20.0 * math.log10(max(m1k, 1e-30))
    m10m = interp_xy(freqs, mags, 10e6, True)
    err10m = 20.0 * math.log10(max(m10m, 1e-30)) - av1k
    hi = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 20e6]
    pk = 20.0 * math.log10(max(max(hi), 1e-30)) - av1k if hi else float("nan")
    thr = m1k / math.sqrt(2.0)
    f_hi = freqs[-1]
    for j in range(len(freqs) - 1):
        if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
            t = (thr - mags[j]) / (mags[j + 1] - mags[j])
            f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
            break
    f_lo = freqs[0]
    for j in range(len(freqs) - 1, 0, -1):
        if freqs[j] <= 1e3 and mags[j] >= thr and mags[j - 1] < thr:
            t = (thr - mags[j]) / (mags[j - 1] - mags[j])
            f_lo = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j - 1]) - math.log(freqs[j])))
            break
    return {
        "av_1k_db": round(av1k, 3),
        "f_lo_hz": round(f_lo, 3),
        "f_hi_mhz": round(f_hi / 1e6, 4),
        "err_10m_db": round(err10m, 3),
        "pk_100k_20m_db": round(pk, 3),
    }


def stage_dir():
    if STG.exists():
        shutil.rmtree(STG)
    STG.mkdir(parents=True)
    for f in MODELS.iterdir():
        if f.is_file() and f.suffix.lower() in (".lib", ".asy", ".mdl", ".txt"):
            shutil.copy2(f, STG / f.name)
    shutil.copy2(SRC_ASC, STG / SRC_ASC.name)
    shutil.copy2(BIAS_PATH, STG / BIAS_NAME)


def adapt_cir(src_path: Path, *, analysis_lines, v2_line=None, options_line=".options solver=alt",
              load_lines=None, save_nodes=None):
    out = []
    for l in src_path.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".lib {nm}")
        elif l.startswith(".loadbias "):
            out.append(f".loadbias {BIAS_NAME}")
        elif l.startswith(".meas AC "):
            continue
        elif l.startswith(".ac ") or l.startswith(".noise "):
            continue
        elif l.startswith(".options "):
            out.append(options_line)
        elif l.startswith("V2 VIN 0 ") and v2_line is not None:
            out.append(v2_line)
        elif l.strip() == ".end":
            continue
        else:
            out.append(l)
    if load_lines is not None:
        out.extend(load_lines)
    if save_nodes:
        out.append(".save " + " ".join(save_nodes))
    out.extend(analysis_lines if isinstance(analysis_lines, list) else [analysis_lines])
    out.append(".end")
    return "\n".join(out) + "\n"


def run_lt(tag: str, netlist: str, is_complex: bool, ascii_mode: bool = True, timeout_s: int = 90):
    cir = STG / f"{tag}.cir"
    cir.write_text(netlist, encoding="utf-8")
    cmd = [LTSPICE, "-b"] + (["-ascii"] if ascii_mode else []) + [str(cir)]
    t0 = time.monotonic()
    r = subprocess.run(cmd, cwd=str(STG), capture_output=True, text=True, timeout=timeout_s)
    dt = time.monotonic() - t0
    log_p = cir.with_suffix(".log")
    raw_p = cir.with_suffix(".raw")
    log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
    assert r.returncode == 0, f"{tag} rc={r.returncode}\n{log_txt[-600:]}"
    for kw in ("Fatal Error", "Trouble releasing nodesets", "Simulation Failed"):
        assert kw not in log_txt, f"{tag} error {kw}\n{log_txt[-600:]}"
    data = parse_raw_ascii(raw_p, is_complex=is_complex) if ascii_mode else None
    return data, log_txt, dt


def regenerate_bias():
    print("\n=== 1. REGENERATE NAMED-ONLY BIAS FILE ===")
    raw_bias = STG / "_raw_v9_bias.txt"
    net = adapt_cir(
        SRC_CIR,
        analysis_lines=[f".savebias {raw_bias.name} internal", ".op"],
        v2_line="V2 VIN 0 0",
    )
    _, _, dt = run_lt("gen_bias_v9", net, is_complex=False, ascii_mode=False)
    assert raw_bias.exists(), "savebias file not generated!"
    raw_txt = raw_bias.read_text(encoding="utf-8", errors="replace")
    # Flatten continuation lines (+)
    flat = []
    for l in raw_txt.splitlines():
        if l.startswith("*"):
            continue
        if l.startswith("+"):
            flat[-1] += " " + l[1:].strip()
        elif l.strip():
            flat.append(l.strip())
    all_toks = []
    for l in flat:
        if l.lower().startswith(".nodeset "):
            all_toks.extend(l.split()[1:])
        else:
            all_toks.extend(l.split())
    # Filter out auto-generated V(n\d+)=... tokens
    kept = []
    v_7v_jfet = None
    for tok in all_toks:
        m = re.match(r"^V\(([^)]+)\)=(.+)$", tok, re.IGNORECASE)
        if not m:
            continue
        node = m.group(1)
        val = m.group(2)
        if re.match(r"^n\d+$", node, re.IGNORECASE):
            continue
        if node.lower() == "7v_jfet":
            v_7v_jfet = val
        kept.append(tok)
    assert len(kept) > 800, f"Too few kept nodes: {len(kept)}"
    assert v_7v_jfet is not None, "V(7v_jfet) missing from bias file!"

    # Write clean wrapped .nodeset file
    out_lines = [
        "* Named-only DC operating point bias file for v9 (New_3Branch_100k_1M_10M.asc / .cir)",
        f"* Kept {len(kept)}/{len(all_toks)} nodes (auto-named V(n0xx) stripped); V(7v_jfet)={v_7v_jfet}V",
    ]
    chunk = 6
    for i in range(0, len(kept), chunk):
        out_lines.append(".nodeset " + " ".join(kept[i:i + chunk]))
    new_bias_txt = "\n".join(out_lines) + "\n"
    BIAS_PATH.write_text(new_bias_txt, encoding="utf-8")
    shutil.copy2(BIAS_PATH, STG / BIAS_NAME)
    print(f"  [OK] Regenerated {BIAS_NAME} in {dt:.2f}s: kept {len(kept)}/{len(all_toks)} nodes, V(7v_jfet)={v_7v_jfet} V")
    return {"kept": len(kept), "total": len(all_toks), "v_7v_jfet": v_7v_jfet, "elapsed_s": round(dt, 2)}


def verify_asc_to_net():
    print("\n=== 2. END-TO-END .ASC -> .NET VERIFICATION ===")
    asc_p = STG / SRC_ASC.name
    r = subprocess.run([LTSPICE, "-b", "-netlist", str(asc_p)], cwd=str(STG), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, f"ASC netlist export failed: {r.stderr}"
    net_p = asc_p.with_suffix(".net")
    assert net_p.exists(), "Exported .net not found!"
    net_txt = net_p.read_text(encoding="utf-8", errors="replace")

    # Assertions on connectivity & ESR
    assert re.search(r"(?im)^Rfilt_7V\s+(7V\s+7V_JFET|7V_JFET\s+7V)\s+22R\b", net_txt), "Rfilt_7V mismatch!"
    assert re.search(r"(?im)^Cfilt_10u\s+7V_JFET\s+0\s+10[uµ]F\b.*Rser=20m", net_txt), "Cfilt_10u mismatch!"
    assert re.search(r"(?im)^Cfilt_100n\s+7V_JFET\s+0\s+100nF\b.*Rser=20m", net_txt), "Cfilt_100n mismatch!"
    assert re.search(r"(?im)^Cfilt_10n\s+7V_JFET\s+0\s+10nF\b.*Rser=20m", net_txt), "Cfilt_10n mismatch!"
    for rname in ("R6", "R7", "R14", "R17"):
        m = re.search(rf"(?im)^{rname}\s+(\S+)\s+(\S+)\s+1\.5K\b", net_txt)
        assert m and "7V_JFET" in (m.group(1), m.group(2)), f"{rname} not on 7V_JFET! got {m.group(0) if m else None}"
    for uname in ("U2", "U3", "U6", "U7"):
        m = re.search(rf"(?im)^X§{uname}\s+\S+\s+\S+\s+\S+\s+(\S+)\s+(\S+)\s+JFEx140\b", net_txt)
        assert m and m.group(1) == "7V_JFET", f"{uname} VCH not on 7V_JFET! got {m.group(0) if m else None}"
    for cname in ("Cg_B1", "Cg_B2a", "Cg_B2b", "Cg_B3"):
        assert re.search(rf"(?im)^{cname}\s+\S+\s+0\s+470[uµ]F\b.*Rser=50m\b.*Lser=25nH", net_txt), f"{cname} ESR mismatch!"
    for cname in ("Cg_B1c", "Cg_B2ac", "Cg_B2bc", "Cg_B3c"):
        assert re.search(rf"(?im)^{cname}\s+\S+\s+0\s+100nF\b.*Rser=20m\b.*Lser=1nH", net_txt), f"{cname} ESR mismatch!"
    print("  [OK] Exported .net passed all 7V_JFET, Rfilt_7V, Cfilt_*, and Cg_B* assertions!")

    # Run exported .net directly
    t0 = time.monotonic()
    r2 = subprocess.run([LTSPICE, "-b", str(net_p)], cwd=str(STG), capture_output=True, text=True, timeout=60)
    dt = time.monotonic() - t0
    log_txt = net_p.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    assert r2.returncode == 0, f"ASC .net run failed:\n{log_txt[-600:]}"
    for kw in ("Fatal Error", "Trouble releasing nodesets", "Simulation Failed"):
        assert kw not in log_txt, f"ASC .net error {kw}:\n{log_txt[-600:]}"

    gains = {}
    for k in ("gain_100k", "gain_1m", "gain_10m"):
        m = re.search(rf"(?im)^{k}:\s+mag\([^)]+\)=\(?([0-9.eE+-]+)dB", log_txt)
        if m:
            gains[k] = round(float(m.group(1)), 3)
        else:
            m2 = re.search(rf"(?im)^{k}:\s+[^=]+=\s*([0-9.eE+-]+)", log_txt)
            gains[k] = round(20.0 * math.log10(float(m2.group(1))), 3) if m2 else None
    print(f"  [OK] ASC .net converged in {dt:.2f}s | unterminated gains (dB): {gains}")
    return {"elapsed_s": round(dt, 2), "gains_unterm_db": gains}


def verify_cir_full():
    print("\n=== 3. FULL v9 CIRCUIT VERIFICATION (REAL LOADS) ===")
    res = {}
    # OP
    op_net = adapt_cir(
        SRC_CIR,
        analysis_lines=[".op"],
        v2_line="V2 VIN 0 0",
        load_lines=REAL_LOADS,
        save_nodes=["V(7V_JFET)", "V(N010)", "V(N011)", "V(N015)", "V(VO1-)", "V(OUT1)", "V(OUT2)", "V(OUT_10M)"],
    )
    op_d, _, dt = run_lt("v9_op", op_net, is_complex=False)
    def gv(k): return op_d[k][0]
    op_res = {
        "v_7v_jfet": round(gv("v(7v_jfet)"), 4),
        "v_vg": round(gv("v(n010)"), 4),
        "vds_u2": round(gv("v(n011)") - gv("v(n015)"), 4),
        "vds_jf1": round(gv("v(vo1-)") - gv("v(n011)"), 4),
        "v_out1": round(gv("v(out1)"), 4),
        "v_out2": round(gv("v(out2)"), 4),
        "v_out_10m": round(gv("v(out_10m)"), 4),
        "elapsed_s": round(dt, 2),
    }
    res["op"] = op_res
    print(f"  OP ({dt:.2f}s): 7V_JFET={op_res['v_7v_jfet']}V  VG={op_res['v_vg']}V  Vds(U2)={op_res['vds_u2']}V  Vds(JF1)={op_res['vds_jf1']}V  OUT1={op_res['v_out1']:+.4f}V  OUT_10M={op_res['v_out_10m']:+.4f}V")

    # AC
    ac_net = adapt_cir(
        SRC_CIR,
        analysis_lines=[".ac dec 100 1 30Meg"],
        v2_line="V2 VIN 0 AC 1",
        load_lines=REAL_LOADS,
        save_nodes=["V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
    )
    ac_d, _, dt = run_lt("v9_ac", ac_net, is_complex=True)
    f = ac_d["frequency"]
    res["ac"] = {"elapsed_s": round(dt, 2)}
    av1k = {}
    for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
        m = ac_metrics(f, ac_d[f"v({nd.lower()})"])
        res["ac"][nd] = m
        av1k[nd] = m["av_1k_db"]
        print(f"  AC {nd:8s}: Av@1k={m['av_1k_db']:.2f}dB  BW=[{m['f_lo_hz']}Hz, {m['f_hi_mhz']}MHz]  10M={m['err_10m_db']:+.2f}dB  pk={m['pk_100k_20m_db']:+.2f}dB")

    # Noise (Rs = 0)
    res["noise"] = {}
    for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
        n_net = adapt_cir(
            SRC_CIR,
            analysis_lines=[f".noise V({nd}) V2 dec 50 1 20Meg"],
            v2_line="V2 VIN 0 0",
            load_lines=REAL_LOADS,
            save_nodes=["V(inoise)", "V(onoise)"],
        )
        n_d, _, dt = run_lt(f"v9_n_{nd}", n_net, is_complex=False)
        fn = n_d["frequency"]
        inv = n_d["v(inoise)"]
        row = {lbl: round(interp_xy(fn, inv, fv, True) * 1e9, 3) for fv, lbl in zip(NFREQS, NLBL)}
        res["noise"][nd] = row
        print(f"  Noise {nd:8s} ({dt:.2f}s): " + "  ".join(f"{k}={v:.3f}" for k, v in row.items()))

    # PSRR+ from New_3Branch_with_7V_RC_Filter.cir + real loads
    p_net = adapt_cir(
        PSRR_CIR,
        analysis_lines=[".ac dec 50 10 20Meg"],
        load_lines=REAL_LOADS,
        save_nodes=["V(OUT_100K)", "V(OUT_10M)"],
    )
    p_d, _, dt = run_lt("v9_psrr_pos", p_net, is_complex=True)
    fp = p_d["frequency"]
    res["psrr_pos"] = {}
    for nd in ("OUT_100K", "OUT_10M"):
        mp = p_d[f"v({nd.lower()})"]
        row = {f"{int(fv)}Hz": round(av1k[nd] - 20.0 * math.log10(max(interp_xy(fp, mp, fv, True), 1e-30)), 2) for fv in PSRR_FREQS}
        res["psrr_pos"][nd] = row
        print(f"  PSRR+ {nd:8s} ({dt:.2f}s): " + "  ".join(f"{k}:{v:.1f}" for k, v in row.items()))

    # Step response (100uV, 1ns rise) on OUT_10M: 50R matched & 1Meg//115pF unterminated
    res["step"] = {}
    for sname, llines in [
        ("50R_Matched", REAL_LOADS),
        ("Unterm_115pF", [
            "Rscope_100k OUT_100K 0 1Meg", "Cscope_100k OUT_100K 0 115pF",
            "Rscope_1m OUT_1M 0 1Meg", "Cscope_1m OUT_1M 0 115pF",
            "Rload_10m OUT_10M 0 1Meg", "Cload_10m OUT_10M 0 115pF",
        ]),
    ]:
        st_net = adapt_cir(
            SRC_CIR,
            analysis_lines=[".tran 0 2.5u 0 1n"],
            options_line=".options solver=alt method=gear trtol=7",
            v2_line="V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)",
            load_lines=llines,
            save_nodes=["V(B3_CG)", "V(OUT_10M_AMP)", "V(OUT_10M)"],
        )
        sd, _, dt = run_lt(f"v9_step_{sname}", st_net, is_complex=False)
        t = sd["time"]
        v = sd["v(out_10m)"]
        vb = interp_xy(t, v, 0.45e-6, False)
        vf = interp_xy(t, v, 2.4e-6, False)
        dv = vf - vb
        post = [(ti, vi - vb) for ti, vi in zip(t, v) if ti >= 0.5e-6]
        dv_pk = max(y for _, y in post)
        os_pct = (dv_pk / dv - 1.0) * 100.0
        t10 = next(ti for ti, y in post if y >= 0.1 * dv)
        t90 = next(ti for ti, y in post if y >= 0.9 * dv)
        tr_ns = (t90 - t10) * 1e9
        t_10_24 = [interp_xy(t, v, 1.0e-6 + k * 5e-9, False) for k in range(281)]
        t_18_24 = [interp_xy(t, v, 1.8e-6 + k * 5e-9, False) for k in range(121)]
        p2p_10_24 = (max(t_10_24) - min(t_10_24)) * 1e3
        p2p_18_24 = (max(t_18_24) - min(t_18_24)) * 1e3
        res["step"][sname] = {
            "elapsed_s": round(dt, 2),
            "dv_fin_mv": round(dv * 1e3, 3),
            "dv_pk_mv": round(dv_pk * 1e3, 3),
            "overshoot_pct": round(os_pct, 2),
            "tr_10_90_ns": round(tr_ns, 2),
            "tail_10_24_p2p_mv": round(p2p_10_24, 4),
            "tail_18_24_p2p_mv": round(p2p_18_24, 4),
        }
        print(
            f"  STEP {sname:12s} ({dt:.2f}s): dV_fin={dv*1e3:.2f}mV  OS={os_pct:+.1f}%  tr={tr_ns:.1f}ns  "
            f"tail[1.0..2.4u]={p2p_10_24:.4f}mV  tail[1.8..2.4u]={p2p_18_24:.4f}mV"
        )

    # Also verify New_3Branch_Noise_Breakdown.cir runs cleanly directly in NVG (use temp copy in STG with adapted paths)
    nb_net = adapt_cir(
        NOISE_CIR,
        analysis_lines=[".noise V(OUT_10M) V2 dec 20 1 20Meg"],
        save_nodes=["V(inoise)", "V(onoise)"],
    )
    nb_d, _, dt = run_lt("v9_noise_breakdown", nb_net, is_complex=False)
    res["noise_breakdown_smoke"] = {
        "elapsed_s": round(dt, 2),
        "inoise_100k_nv": round(interp_xy(nb_d["frequency"], nb_d["v(inoise)"], 100e3, True) * 1e9, 3),
    }
    print(f"  NoiseBreakdown smoke ({dt:.2f}s): inoise@100k={res['noise_breakdown_smoke']['inoise_100k_nv']} nV/rtHz")

    return res


def main():
    stage_dir()
    summary = {}
    summary["bias"] = regenerate_bias()
    summary["asc_to_net"] = verify_asc_to_net()
    summary["cir_full"] = verify_cir_full()
    out_json = SCRATCH / "verify_v9_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nALL v9 CHECKS PASSED! Saved {out_json}")


if __name__ == "__main__":
    main()
