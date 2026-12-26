import math
import re
import subprocess
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
BASE_DIR = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\新方案_三路分级后级_100k_1M_10M")
SRC_CIR = BASE_DIR / "New_3Branch_100k_1M_10M.cir"
OUT_CIR = BASE_DIR / "New_3Branch_Noise_Breakdown.cir"

TARGET_FREQS = [1, 10, 100, 1e3, 1e4, 1e5, 1e6, 3e6, 1e7]


def make_noise_cir(node: str, out_path: Path, dec_pts: int = 20):
    text = SRC_CIR.read_text(encoding="utf-8")
    lines = []
    for line in text.splitlines():
        if line.startswith(".lib C:\\Users\\16879\\"):
            lines.append("* removed hardcoded user-specific standard.jft path (MMBFJ309 is defined inline)")
        elif line.startswith(".ac "):
            lines.append(f".noise V({node}) V2 dec {dec_pts} 1 20Meg")
        elif line.startswith(".meas AC "):
            continue
        elif line.startswith(".options solver=alt"):
            lines.append(".options solver=alt")
        else:
            lines.append(line)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_ascii_raw(raw_path: Path):
    text = raw_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    nvars = 0
    npts = 0
    var_names = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if line.startswith("No. Variables:"):
            nvars = int(line.split(":", 1)[1].strip())
        elif line.startswith("No. Points:"):
            npts = int(line.split(":", 1)[1].strip())
        elif line.startswith("Variables:"):
            idx += 1
            for _ in range(nvars):
                parts = lines[idx].strip().split()
                var_names.append(parts[1])
                idx += 1
            continue
        elif line.startswith("Values:"):
            idx += 1
            break
        idx += 1

    data = {name: [] for name in var_names}
    for _ in range(npts):
        # First line has point index and frequency
        first = lines[idx].strip().split()
        data[var_names[0]].append(float(first[1]))
        idx += 1
        for v in range(1, nvars):
            val_str = lines[idx].strip().split()[0]
            data[var_names[v]].append(float(val_str))
            idx += 1
    return var_names, data


def nearest_idx(freqs, target):
    return min(range(len(freqs)), key=lambda i: abs(math.log10(freqs[i]) - math.log10(target)))


def group_label(name: str) -> str:
    n = name.lower()
    # Map raw LTspice noise trace names into meaningful circuit blocks
    # Strip V(...)
    if n.startswith("v(") and n.endswith(")"):
        inner = n[2:-1]
    else:
        return n
    if inner in ("inoise", "onoise", "gain"):
        return inner
    # Top-level resistors
    if re.fullmatch(r"r\d+|rsum\d+|rsum_gnd|rf_b\d+|rg_b\d+|rlp_b\d+", inner):
        mapping = {
            "r12": "Input R (R12/R22 10R)",
            "r22": "Input R (R12/R22 10R)",
            "r1": "FB Shunt R (R1/R23 10R)",
            "r23": "FB Shunt R (R1/R23 10R)",
            "r2": "FB R (R2/R24 390R)",
            "r24": "FB R (R2/R24 390R)",
            "r6": "JFET Drain Rd (R6/R7/R14/R17 1.8k)",
            "r7": "JFET Drain Rd (R6/R7/R14/R17 1.8k)",
            "r14": "JFET Drain Rd (R6/R7/R14/R17 1.8k)",
            "r17": "JFET Drain Rd (R6/R7/R14/R17 1.8k)",
            "r8": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r9": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r10": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r11": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r18": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r19": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r20": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r21": "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
            "r3": "Cascode Bias (R3/R4/R39/R40)",
            "r4": "Cascode Bias (R3/R4/R39/R40)",
            "r39": "Cascode Bias (R3/R4/R39/R40)",
            "r40": "Cascode Bias (R3/R4/R39/R40)",
            "rsum1": "Summing Bus (Rsum1/Rsum2 220R, Rsum_gnd 10k)",
            "rsum2": "Summing Bus (Rsum1/Rsum2 220R, Rsum_gnd 10k)",
            "rsum_gnd": "Summing Bus (Rsum1/Rsum2 220R, Rsum_gnd 10k)",
            "rf_b1": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rg_b1": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rlp_b1": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rf_b2": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rg_b2": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rlp_b2": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rf_b3": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
            "rg_b3": "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
        }
        return mapping.get(inner, f"R:{inner}")
    if inner.startswith("jf"):
        return "Cascode JFET (JF1-JF4 MMBFJ309)"
    # Subcircuits
    if inner.startswith(("u2.", "u3.", "u6.", "u7.")):
        return "Input JFET (U2/U3/U6/U7 JFE2140)"
    if inner.startswith(("u5.", "u14.")):
        return "Stage-1 OpAmp (U5/U14 OPA161x)"
    if inner.startswith(("u1.", "u15.", "u4.", "u11.")):
        return "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)"
    if inner.startswith("u_b1."):
        return "Post-stage B1 (OPA161x 100kHz)"
    if inner.startswith("u_b2."):
        return "Post-stage B2 (OPA843 1MHz)"
    if inner.startswith("u_b3."):
        return "Post-stage B3 (OPA843 10MHz)"
    if inner.startswith("rsum"):
        return "Summing Bus (Rsum1/Rsum2 220R, Rsum_gnd 10k)"
    return f"Other:{inner}"


def run_and_report(node: str, out_cir: Path, show_details: bool = False):
    make_noise_cir(node, out_cir, dec_pts=20)
    cmd = [LTSPICE, "-b", "-ascii", str(out_cir)]
    res = subprocess.run(cmd, cwd=str(BASE_DIR), capture_output=True, text=True)
    log_path = out_cir.with_suffix(".log")
    raw_path = out_cir.with_suffix(".raw")
    if res.returncode != 0 or not raw_path.exists():
        print(f"FAILED {node} rc={res.returncode}")
        if log_path.exists():
            print(log_path.read_text(encoding="utf-8", errors="replace")[:2000])
        return

    var_names, data = parse_ascii_raw(raw_path)
    freqs = data["frequency"]
    contrib_vars = [v for v in var_names if v.lower().startswith("v(") and v.lower() not in ("v(inoise)", "v(onoise)", "v(gain)")]
    print(f"\n==================== {node} (vars={len(var_names)}, contrib={len(contrib_vars)}) ====================")
    if show_details:
        print("Sample contrib vars:", contrib_vars[:20])

    # Collect per-group at target freqs
    all_groups = set()
    for v in contrib_vars:
        all_groups.add(group_label(v))

    # Print summary table of % noise power
    rows = []
    for f_tgt in TARGET_FREQS:
        i = nearest_idx(freqs, f_tgt)
        f_act = freqs[i]
        inoise = data["V(inoise)"][i] if "V(inoise)" in data else data["v(inoise)"][i]
        onoise = data["V(onoise)"][i] if "V(onoise)" in data else data["v(onoise)"][i]
        gain = onoise / inoise
        tot_sq = onoise ** 2
        grp_sq = {}
        dev_sq = {}
        for v in contrib_vars:
            val = data[v][i]
            sq = val * val
            g = group_label(v)
            grp_sq[g] = grp_sq.get(g, 0.0) + sq
            dev_sq[v] = sq
        sum_sq = sum(grp_sq.values())
        rows.append((f_act, inoise, gain, tot_sq, sum_sq, grp_sq, dev_sq))

    # Header
    header = f"{'Freq':>8} | {'e_n(nV)':>7} | {'Sum/Tot':>7} | "
    ordered_groups = [
        "Input JFET (U2/U3/U6/U7 JFE2140)",
        "Input R (R12/R22 10R)",
        "FB Shunt R (R1/R23 10R)",
        "FB R (R2/R24 390R)",
        "JFET Drain Rd (R6/R7/R14/R17 1.8k)",
        "Cascode JFET (JF1-JF4 MMBFJ309)",
        "Cascode Bias (R3/R4/R39/R40)",
        "Stage-1 OpAmp (U5/U14 OPA161x)",
        "Tail Servo (U1/U15/U4/U11/R8-R11/R18-R21)",
        "Summing Bus (Rsum1/Rsum2 220R, Rsum_gnd 10k)",
        "Post-stage B1 (OPA161x 100kHz)",
        "Post-stage B2 (OPA843 1MHz)",
        "Post-stage B3 (OPA843 10MHz)",
        "Post-stage R (Rf/Rg/Rlp B1/B2/B3)",
    ]
    for g in sorted(all_groups):
        if g not in ordered_groups:
            ordered_groups.append(g)

    print(f"Summary (% of total noise power, and RTI nV/rtHz in parentheses):")
    for f_act, inoise, gain, tot_sq, sum_sq, grp_sq, dev_sq in rows:
        ratio = sum_sq / tot_sq if tot_sq > 0 else 0
        print(f"\n--- f = {f_act:.3g} Hz | e_n,in = {inoise*1e9:.4f} nV/rtHz | gain = {gain:.1f} V/V | sum/tot = {ratio:.4f} ---")
        top_g = sorted(grp_sq.items(), key=lambda x: -x[1])
        for g, sq in top_g:
            pct = 100.0 * sq / tot_sq if tot_sq > 0 else 0.0
            if pct >= 0.05:
                rti_nv = math.sqrt(sq) / gain * 1e9
                print(f"  {pct:6.2f}%  ({rti_nv:6.4f} nV/rtHz)  {g}")
        if show_details and f_act in (rows[1][0], rows[6][0], rows[8][0]):
            print("  Top 8 individual devices:")
            for v, sq in sorted(dev_sq.items(), key=lambda x: -x[1])[:8]:
                pct = 100.0 * sq / tot_sq
                print(f"    {pct:6.2f}%  {v}")


if __name__ == "__main__":
    # Run OUT_10M to the main file in the new-scheme folder, and OUT_100K/OUT_1M to scratch
    scratch = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    run_and_report("OUT_10M", OUT_CIR, show_details=True)
    run_and_report("OUT_1M", scratch / "noise_1M.cir", show_details=False)
    run_and_report("OUT_100K", scratch / "noise_100K.cir", show_details=False)
