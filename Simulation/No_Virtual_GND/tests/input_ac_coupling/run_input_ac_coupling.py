import math
import re
import subprocess
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
THIS_DIR = Path(__file__).resolve().parent
NVG = THIS_DIR.parent.parent
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
REL_MODELS = r"..\..\..\models"
REL_BIAS = r"..\.."

NFREQS = [1, 10, 100, 1e3, 100e3, 1e6, 10e6]
NFLBL = ["1", "10", "100", "1k", "100k", "1M", "10M"]

TOPOLOGIES = [
    ("00_Direct_v7", dict(direct=True)),
    (
        "01_Film_4u7_1M",
        dict(
            caps=[("Cin1", "4.7uF Rser=20m Lser=10nH"), ("Cin2", "100nF Rser=10m Lser=1nH"), ("Cin3", "10nF Rser=10m Lser=0.8nH")],
            rbias="1Meg",
            rsurge=None,
            c_eq=4.81e-6,
            r_eq=1e6,
            leak_ua=0.01,
        ),
    ),
    (
        "02_Film_22u_1M",
        dict(
            caps=[
                ("Cin1", "22uF Rser=15m Lser=12nH"),
                ("Cin2", "1uF Rser=15m Lser=2nH"),
                ("Cin3", "100nF Rser=10m Lser=1nH"),
                ("Cin4", "10nF Rser=10m Lser=0.8nH"),
            ],
            rbias="1Meg",
            rsurge=None,
            c_eq=23.11e-6,
            r_eq=1e6,
            leak_ua=0.02,
        ),
    ),
    (
        "03_Film_22u_100k",
        dict(
            caps=[
                ("Cin1", "22uF Rser=15m Lser=12nH"),
                ("Cin2", "1uF Rser=15m Lser=2nH"),
                ("Cin3", "100nF Rser=10m Lser=1nH"),
                ("Cin4", "10nF Rser=10m Lser=0.8nH"),
            ],
            rbias="100K",
            rsurge=None,
            c_eq=23.11e-6,
            r_eq=1e5,
            leak_ua=0.02,
        ),
    ),
    (
        "04_LowFreq_220u_100k",
        dict(
            caps=[
                ("Cin1", "220uF Rser=0.1 Lser=20nH"),
                ("Cin2", "1uF Rser=15m Lser=2nH"),
                ("Cin3", "100nF Rser=10m Lser=1nH"),
            ],
            rbias="100K",
            rsurge=None,
            c_eq=221.1e-6,
            r_eq=1e5,
            leak_ua=1.0,
        ),
    ),
    (
        "05_Film_4u7_1M_Rsurge2R",
        dict(
            caps=[("Cin1", "4.7uF Rser=20m Lser=10nH"), ("Cin2", "100nF Rser=10m Lser=1nH"), ("Cin3", "10nF Rser=10m Lser=0.8nH")],
            rbias="1Meg",
            rsurge="2R",
            c_eq=4.81e-6,
            r_eq=1e6,
            leak_ua=0.01,
        ),
    ),
]


def load_v7_base():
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


def build_full_cir(cfg, *, rs=0.0, ac=False, noise_node=None):
    lines = load_v7_base()
    direct = cfg.get("direct", False)
    extra = [
        f".lib {REL_MODELS}\\BAV199.lib",
        "Rscope_100k OUT_100K 0 1Meg",
        "Cscope_100k OUT_100K 0 115pF",
        "Rscope_1m OUT_1M 0 1Meg",
        "Cscope_1m OUT_1M 0 115pF",
        "Rload_10m OUT_10M 0 50R",
    ]
    if not direct:
        # Source impedance between V2 and VIN_EXT
        if rs > 0:
            extra.append(f"Rs_ext VIN VIN_EXT {rs}")
            in_node = "VIN_EXT"
        else:
            in_node = "VIN"
        if cfg["rsurge"]:
            extra.append(f"Rsurge_in {in_node} CIN_L {cfg['rsurge']}")
            cin_l = "CIN_L"
        else:
            cin_l = in_node
        for cname, cspec in cfg["caps"]:
            extra.append(f"{cname} {cin_l} VIN_INT {cspec}")
        extra.append(f"Rbias_in VIN_INT 0 {cfg['rbias']}")
        extra.append("X_Dprot 0 0 VIN_INT BAV199")
        gate_node = "VIN_INT"
    else:
        if rs > 0:
            extra.append(f"Rs_ext VIN VIN_INT {rs}")
            gate_node = "VIN_INT"
        else:
            gate_node = "VIN"

    out = []
    for l in lines:
        if l.startswith("R12 N013 VIN "):
            l = f"R12 N013 {gate_node} 10R"
        elif l.startswith("R22 N027 VIN "):
            l = f"R22 N027 {gate_node} 10R"
        elif l.startswith(".ac "):
            if ac:
                out.append(".ac dec 60 0.01 30Meg")
            elif noise_node:
                out.append(f".noise V({noise_node}) V2 dec 20 1 20Meg")
            else:
                out.append(l)
            continue
        elif l.startswith(".end"):
            out.extend(extra)
            if ac:
                out.append(".save V(OUT_100K) V(OUT_1M) V(OUT_10M)")
            elif noise_node:
                for lbl, fv in zip(NFLBL, NFREQS):
                    out.append(f".meas NOISE en_{lbl} FIND V(inoise) AT={fv}")
            out.append(l)
            continue
        out.append(l)
    return out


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
        tok0 = lines[i].strip().split()[1]
        data[names[0]].append(float(tok0.split(",")[0] if is_complex else tok0))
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


def cleanup(cir: Path):
    for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):
        p = cir.with_suffix(ext)
        if p.exists():
            p.unlink()


def db(x):
    return 20.0 * math.log10(max(x, 1e-18))


def run_ac(name, cfg):
    cir = THIS_DIR / f"_tmp_ac_{name}.cir"
    cir.write_text("\n".join(build_full_cir(cfg, rs=0.0, ac=True)) + "\n", encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True)
    if r.returncode != 0:
        cleanup(cir)
        return None
    d = parse_raw_ascii(cir.with_suffix(".raw"), is_complex=True)
    cleanup(cir)
    f = d["frequency"]
    ys = [db(v) for v in d["v(out_10m)"]]
    # Find midband gain at 10 kHz
    i10k = min(range(len(f)), key=lambda i: abs(f[i] - 1e4))
    g_mid = ys[i10k]
    def at_f(ft):
        idx = min(range(len(f)), key=lambda i: abs(math.log10(f[i]) - math.log10(ft)))
        return ys[idx] - g_mid
    # Lower -3dB corner from 10 kHz downward
    f_lo = float("nan")
    for i in range(i10k, -1, -1):
        if ys[i] <= g_mid - 3.0:
            f_lo = f[i]
            break
    # Max peaking & dip in [100k, 20M] relative to 10 kHz
    hi_vals = [ys[i] - g_mid for i in range(len(f)) if 1e5 <= f[i] <= 2e7]
    hi_10m = [ys[i] - g_mid for i in range(len(f)) if 1e5 <= f[i] <= 1e7]
    return dict(
        g_mid=g_mid,
        f_lo=f_lo,
        d_1=at_f(1),
        d_10=at_f(10),
        d_100=at_f(100),
        d_1m=at_f(1e6),
        d_10m=at_f(1e7),
        pk_20m=max(hi_vals),
        pk_10m=max(hi_10m),
        dip_10m=min(hi_10m),
    )


def run_noise(name, cfg, node, rs):
    cir = THIS_DIR / f"_tmp_n_{name}_{node}_{int(rs)}.cir"
    cir.write_text("\n".join(build_full_cir(cfg, rs=rs, noise_node=node)) + "\n", encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True)
    if r.returncode != 0:
        cleanup(cir)
        return None
    log = cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    vs = {}
    for lbl in NFLBL:
        m = re.search(rf"^en_{lbl}\s*:\s*[^=]+=\s*([0-9eE+\-\.]+)", log, re.IGNORECASE | re.MULTILINE)
        vs[lbl] = float(m.group(1)) * 1e9 if m else float("nan")
    cleanup(cir)
    return vs


def run_surge(name, cfg):
    if cfg.get("direct"):
        return None
    # Standalone input network + equivalent JFE2140 gate load (26 pF + 2x 10R/clamp)
    # 0 -> 12 V hot-plug in 1 us through 0.5 ohm LDO/cable source impedance
    lines = [
        f"* Hot-plug +12V surge test for {name}",
        f".lib {REL_MODELS}\\BAV199.lib",
        "Vsrc IN_SRC 0 PULSE(0 12 1u 1u 1u 50m 100m)",
        "Rsrc IN_SRC IN_PORT 0.5",
    ]
    if cfg["rsurge"]:
        lines.append(f"Rsurge_in IN_PORT CIN_L {cfg['rsurge']}")
        cin_l = "CIN_L"
    else:
        cin_l = "IN_PORT"
    for cname, cspec in cfg["caps"]:
        lines.append(f"{cname} {cin_l} VIN_INT {cspec}")
    lines.extend([
        f"Rbias_in VIN_INT 0 {cfg['rbias']}",
        "Vprot_sens VIN_INT PROT_N 0",
        "X_Dprot 0 0 PROT_N BAV199",
        "Rgate VIN_INT GATE_EQ 5",
        "Ciss GATE_EQ 0 26pF",
        ".tran 0 10m 0 0.5u",
        ".save V(VIN_INT) I(Vprot_sens)",
        ".meas TRAN v_pk MAX V(VIN_INT) FROM=0 TO=10m",
        ".meas TRAN i_pk MAX abs(I(Vprot_sens)) FROM=0 TO=10m",
        ".meas TRAN v_1m FIND V(VIN_INT) AT=1m",
        ".meas TRAN v_10m FIND V(VIN_INT) AT=10m",
        ".end",
    ])
    cir = THIS_DIR / f"_tmp_surge_{name}.cir"
    cir.write_text("\n".join(lines) + "\n", encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True)
    if r.returncode != 0:
        cleanup(cir)
        return None
    log = cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    out = {}
    for k in ("v_pk", "i_pk", "v_1m", "v_10m"):
        m = re.search(rf"^{k}\s*:\s*[^=]+=\s*([0-9eE+\-\.]+)", log, re.IGNORECASE | re.MULTILINE)
        out[k] = float(m.group(1)) if m else float("nan")
    cleanup(cir)
    return out


def main():
    ac_rows = []
    n_0_100k = []
    n_0_10m = []
    n_50_10m = []
    surge_rows = []

    for name, cfg in TOPOLOGIES:
        print(f"Testing {name} ...", flush=True)
        ac_rows.append((name, run_ac(name, cfg)))
        n_0_100k.append((name, run_noise(name, cfg, "OUT_100K", 0.0)))
        n_0_10m.append((name, run_noise(name, cfg, "OUT_10M", 0.0)))
        n_50_10m.append((name, run_noise(name, cfg, "OUT_10M", 50.0)))
        surge_rows.append((name, cfg, run_surge(name, cfg)))

    # Print quick stdout summary
    print("\n=== AC (OUT_10M, 50R load) ===")
    for nm, a in ac_rows:
        if a:
            print(f"  {nm:<24} f_lo={a['f_lo']:6.3f}Hz | 1Hz={a['d_1']:+6.2f} | 10Hz={a['d_10']:+5.2f} | 10M={a['d_10m']:+5.2f} | pk[100k-20M]={a['pk_20m']:+5.2f} | dip10M={a['dip_10m']:+5.2f}")

    print("\n=== SURGE (+12V hot-plug, 1us edge, 0.5R source) ===")
    for nm, cfg, s in surge_rows:
        if s:
            tau = cfg["r_eq"] * cfg["c_eq"]
            tau_fast = 1000.0 * cfg["c_eq"]
            v_leak_mv = cfg["leak_ua"] * 1e-6 * cfg["r_eq"] * 1e3
            print(f"  {nm:<24} V_pk={s['v_pk']:.2f}V | I_D_pk={s['i_pk']:.2f}A | V@1ms={s['v_1m']:.2f}V | tau={tau:.2f}s | tau_fast(1k)={tau_fast*1e3:.1f}ms | leak_os={v_leak_mv:.1f}mV")

    # Build Markdown report
    md = [
        "# `v7` 输入隔直电容与保护网络（`BAV199`）仿真评估报告",
        "",
        "测试基准：`New_3Branch_100k_1M_10M.cir`（`sim/v7-real-loads`，含 `OUT_100K/1M -> 1 MΩ // 115 pF`、`OUT_10M -> 50 Ω` 匹配负载）。",
        "所有方案直接引用 `..\\..\\..\\models\\`（含 `BAV199.lib`）与 `..\\..\\3V_VGND_3Branch_bias_named.txt`，**未修改 `v7` 主网表**。",
        "",
        "## 1. 交流通带与高频谐振检查（`OUT_10M`，`0.01 Hz – 30 MHz`，相对 `10 kHz`）",
        "",
        "| 方案 | `f_L` (-3 dB) [Hz] | `1 Hz` [dB] | `10 Hz` [dB] | `100 Hz` [dB] | `1 MHz` [dB] | `10 MHz` [dB] | `100k–20M` 峰化 [dB] | `100k–10M` 最小 [dB] |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for nm, a in ac_rows:
        if not a:
            md.append(f"| {nm} | FAIL | - | - | - | - | - | - | - |")
            continue
        flo_s = f"{a['f_lo']:.3f}" if not math.isnan(a["f_lo"]) else "N/A"
        md.append(
            f"| `{nm}` | {flo_s} | {a['d_1']:+.2f} | {a['d_10']:+.2f} | {a['d_100']:+.2f} | {a['d_1m']:+.2f} | {a['d_10m']:+.2f} | {a['pk_20m']:+.2f} | {a['dip_10m']:+.2f} |"
        )

    def append_noise_table(title, rows):
        md.extend([
            "",
            f"## {title}",
            "",
            "| 方案 | `1 Hz` | `10 Hz` | `100 Hz` | `1 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
        for nm, vs in rows:
            if not vs:
                md.append(f"| `{nm}` | FAIL | - | - | - | - | - | - |")
                continue
            md.append("| `" + nm + "` | " + " | ".join(f"{vs[l]:.3f}" for l in NFLBL) + " |")

    append_noise_table("2. 输入等效噪声 `OUT_100K`（`R_s = 0 Ω`，`nV/√Hz`）", n_0_100k)
    append_noise_table("3. 输入等效噪声 `OUT_10M`（`R_s = 0 Ω`，`nV/√Hz`）", n_0_10m)
    append_noise_table("4. 输入等效噪声 `OUT_10M`（`R_s = 50 Ω`，含源热噪声，`nV/√Hz`）", n_50_10m)

    md.extend([
        "",
        "## 5. `+12 V` 热插拔浪涌与建立时间（`0 → 12 V / 1 µs`，`R_src = 0.5 Ω`）",
        "",
        "| 方案 | `V(VIN_INT)` 峰值 [V] | `BAV199` 峰值电流 [A] | `1 ms` 时残压 [V] | `10 ms` 时残压 [V] | 自然 τ (`R_b·C`) | 快充 τ (`1 kΩ·C`) | `5τ` 快充等待 | 估算漏电失调 (前级×40) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for nm, cfg, s in surge_rows:
        if not s:
            continue
        tau = cfg["r_eq"] * cfg["c_eq"]
        tau_f = 1000.0 * cfg["c_eq"]
        v_lk_in = cfg["leak_ua"] * 1e-6 * cfg["r_eq"] * 1e3  # mV
        v_lk_out1 = v_lk_in * 40.0 / 1e3  # V
        md.append(
            f"| `{nm}` | {s['v_pk']:.2f} | {s['i_pk']:.2f} | {s['v_1m']:.2f} | {s['v_10m']:.2f} "
            f"| {tau:.2f} s | {tau_f*1e3:.1f} ms | {5*tau_f*1e3:.0f} ms | `{v_lk_in:.1f} mV` (`{v_lk_out1:.2f} V @OUT1`) |"
        )

    md.extend([
        "",
        "### 选型与保护说明",
        "- **`BAV199` 额定电流**：直流 `215 mA`，短脉冲峰值 `IFSM = 1 A (1 s)` / `4 A (1 µs)`（Nexperia BAV199 datasheet）。",
        "- **漏电失调警告**：铝电解（如 `220 µF`）在 `12 V` 直流偏置下漏电流可达 `~1 µA`（甚至更高），在 `R_bias = 100 kΩ` 上形成 `100 mV` 输入直流失调，经前级 `40×` 放大后在 `OUT1` 高达 `4 V` 直接饱和！故超低频电解输入端口**务必**选用超低漏电/钽/固态/薄膜电容并配合合适 `R_bias` 或加直流伺服/更大 `R_bias` 切换。",
        "- **快充按钮（`FAST-CHARGE`）**：接入高压直流电源（如 `+12 V` LDO）后，按住开关并联 `1 kΩ` 到 `R_bias` 两端，约 `5τ_fast`（`4.7 µF`: `24 ms`、`22 µF`: `116 ms`、`220 µF`: `1.1 s`）即可完成预充，松开即进入超低噪稳态。",
    ])

    (THIS_DIR / "INPUT_AC_COUPLING_RESULTS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\nSaved INPUT_AC_COUPLING_RESULTS.md", flush=True)


if __name__ == "__main__":
    main()
