import math
import re
import subprocess
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
BASE_DIR = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\新方案_三路分级后级_100k_1M_10M")
SRC_CIR = BASE_DIR / "New_3Branch_100k_1M_10M.cir"
TARGET_FREQS = [1, 10, 100, 1e3, 1e4, 1e5, 1e6, 3e6, 1e7]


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
                var_names.append(lines[idx].strip().split()[1])
                idx += 1
            continue
        elif line.startswith("Values:"):
            idx += 1
            break
        idx += 1

    data = {name: [] for name in var_names}
    for _ in range(npts):
        data[var_names[0]].append(float(lines[idx].strip().split()[1]))
        idx += 1
        for v in range(1, nvars):
            data[var_names[v]].append(float(lines[idx].strip().split()[0]))
            idx += 1
    return var_names, data


def nearest_idx(freqs, target):
    return min(range(len(freqs)), key=lambda i: abs(math.log10(freqs[i]) - math.log10(target)))


def classify_device(vname: str) -> str:
    inner = vname[2:-1].lower()
    # Skip sub-components (contain '.' after instance name)
    if "." in inner:
        return None
    if inner in ("inoise", "onoise", "gain"):
        return None
    # Top-level resistors
    res_map = {
        "r12": "输入串联电阻 R12/R22 (10Ω×2)",
        "r22": "输入串联电阻 R12/R22 (10Ω×2)",
        "r1": "反馈接地电阻 R1/R23 (10Ω×2)",
        "r23": "反馈接地电阻 R1/R23 (10Ω×2)",
        "r2": "反馈电阻 R2/R24 (390Ω×2)",
        "r24": "反馈电阻 R2/R24 (390Ω×2)",
        "r6": "JFET漏极负载 R6/R7/R14/R17 (1.8kΩ×4)",
        "r7": "JFET漏极负载 R6/R7/R14/R17 (1.8kΩ×4)",
        "r14": "JFET漏极负载 R6/R7/R14/R17 (1.8kΩ×4)",
        "r17": "JFET漏极负载 R6/R7/R14/R17 (1.8kΩ×4)",
        "rsum1": "合路总线电阻 Rsum1/2 (220Ω), Rsum_gnd (10kΩ)",
        "rsum2": "合路总线电阻 Rsum1/2 (220Ω), Rsum_gnd (10kΩ)",
        "rsum_gnd": "合路总线电阻 Rsum1/2 (220Ω), Rsum_gnd (10kΩ)",
    }
    if inner in res_map:
        return res_map[inner]
    if re.fullmatch(r"r(8|9|10|11|18|19|20|21)", inner):
        return "尾电流伺服电路 (U1/U15/U4/U11 + R8-R21)"
    if re.fullmatch(r"r(3|4|39|40)", inner):
        return "Cascode 偏置电阻 (R3/R4/R39/R40)"
    if re.fullmatch(r"(rf|rg|rlp)_b[123]", inner):
        return "后级外围电阻 (Rf/Rg/Rlp)"
    if inner.startswith("jf"):
        return "Cascode JFET (JF1-JF4 MMBFJ309)"
    # Subcircuits use ':' in LTspice 24.1!
    if inner.startswith(("u2:", "u3:", "u6:", "u7:")):
        return "输入差分对 JFE2140 (U2/U3/U6/U7)"
    if inner.startswith(("u5:", "u14:")):
        return "前级复合运放 OPA161x (U5/U14)"
    if inner.startswith(("u1:", "u15:", "u4:", "u11:")):
        return "尾电流伺服电路 (U1/U15/U4/U11 + R8-R21)"
    if inner.startswith("u_b1:"):
        return "后级 B1 OPA161x (100kHz)"
    if inner.startswith("u_b2:"):
        return "后级 B2 OPA843 (1MHz)"
    if inner.startswith("u_b3:"):
        return "后级 B3 OPA843 (10MHz)"
    return f"Other:{inner}"


def report_raw(label: str, raw_path: Path, show_sub: bool = False):
    var_names, data = parse_ascii_raw(raw_path)
    freqs = data["frequency"]
    dev_vars = [v for v in var_names if v.lower().startswith("v(") and classify_device(v) is not None]
    print(f"\n==================== {label} (unique device vars={len(dev_vars)}) ====================")
    for f_tgt in TARGET_FREQS:
        i = nearest_idx(freqs, f_tgt)
        f_act = freqs[i]
        inoise = data["V(inoise)"][i] if "V(inoise)" in data else data["v(inoise)"][i]
        onoise = data["V(onoise)"][i] if "V(onoise)" in data else data["v(onoise)"][i]
        gain = onoise / inoise
        tot_sq = onoise ** 2
        grp_sq = {}
        for v in dev_vars:
            g = classify_device(v)
            val = data[v][i]
            grp_sq[g] = grp_sq.get(g, 0.0) + val * val
        sum_sq = sum(grp_sq.values())
        print(f"\nf = {f_act:>8.3g} Hz | e_n,in = {inoise*1e9:6.4f} nV/√Hz | Gain = {gain:6.1f} V/V | Sum/Tot = {sum_sq/tot_sq:.4f}")
        for g, sq in sorted(grp_sq.items(), key=lambda x: -x[1]):
            pct = 100.0 * sq / tot_sq
            if pct >= 0.10:
                print(f"  {pct:6.2f}%  ({math.sqrt(sq)/gain*1e9:6.4f} nV/√Hz)  {g}")
        if show_sub and f_tgt in (1, 10, 1e4, 1e6, 1e7):
            # Show JFE2140 internal split (sid vs fid vs rs) and OPA843 fib
            for pat in ("u2:j_j1.sid", "u2:j_j1.fid", "u2:j_j1.rs", "u_b2:q_q1.fib", "u_b3:q_q1.fib", "u_b3:q_q2.fib"):
                key = f"v({pat})"
                if key in data:
                    val = data[key][i]
                    print(f"      sub {pat:<14}: {100*val*val/tot_sq:5.2f}%  ({val/gain*1e9:.4f} nV/√Hz)")


if __name__ == "__main__":
    scratch = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
    report_raw("OUT_10M", BASE_DIR / "New_3Branch_Noise_Breakdown.raw", show_sub=True)
    report_raw("OUT_1M", scratch / "noise_1M.raw", show_sub=False)
    report_raw("OUT_100K", scratch / "noise_100K.raw", show_sub=False)
