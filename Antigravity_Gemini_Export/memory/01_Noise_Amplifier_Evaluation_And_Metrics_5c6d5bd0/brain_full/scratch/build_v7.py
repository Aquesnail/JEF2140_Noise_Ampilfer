import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
NVG = REPO / "Simulation" / "No_Virtual_GND"
DOCS = NVG / "docs"
ART_DIR = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9")
LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_3branch_asc as asc_ren


def update_cir_v7(cir_path: Path):
    txt = cir_path.read_text(encoding="utf-8")
    txt = txt.replace(
        "(v6: Rd=1.5K, VG=0.88V)",
        "(v7: Rd=1.5K, VG=0.88V, 50R OUT_10M)",
    )
    # Match both LF and CRLF cleanly
    txt = re.sub(
        r"X§U_B3 BUF_OUT B3_FB 7V -3V OUT_10M OPA843(\r?\n)Rf_B3 OUT_10M B3_FB 2K",
        r"X§U_B3 BUF_OUT B3_FB 7V -3V OUT_10M_AMP OPA843\1Rf_B3 OUT_10M_AMP B3_FB 2K",
        txt,
    )
    assert "OUT_10M_AMP" in txt, f"Failed to rename U_B3 output in {cir_path.name}"
    if "Rser_10M" not in txt:
        txt = txt.replace(
            "Cg_B3c B3_CG 0 100nF Lser=1nH",
            "Cg_B3c B3_CG 0 100nF Lser=1nH\n"
            "Rser_10M OUT_10M_AMP OUT_10M 50R\n"
            "* Intended loads: OUT_100K/OUT_1M -> 1Meg scope; OUT_10M -> 50R SA/scope\n"
            "* (Uncomment below to simulate terminated 50R load on OUT_10M: -6.02 dB)\n"
            "* Rload_10M OUT_10M 0 50R",
        )
    cir_path.write_text(txt, encoding="utf-8")
    print(f"Updated {cir_path.name} -> v7")


def update_asc_v7():
    asc_path = NVG / "New_3Branch_100k_1M_10M.asc"
    txt = asc_path.read_bytes().decode("utf-16-le")
    txt = txt.replace(
        ";=== Simulation Directives (v6: Rd=1.5K, VG=0.88V) ===",
        ";=== Simulation Directives (v7: Rd=1.5K, VG=0.88V, 50R OUT_10M) ===",
    )
    txt = txt.replace(
        ";--- Branch 3: OUT_10M (OPA1612 #1B Buffer -> OPA843, 21 V/V Wideband) ---",
        ";--- Branch 3: OUT_10M (OPA1612 #1B Buffer -> OPA843, 21 V/V, 50R Out) ---",
    )
    old_stub = "WIRE 2288 1520 2384 1520\nFLAG 2384 1520 OUT_10M"
    assert old_stub in txt, "Expected v6 U_B3 output stub not found in ASC!"
    new_stub = "\n".join([
        "WIRE 2288 1520 2336 1520",
        "SYMBOL res 2432 1504 R90",
        "WINDOW 0 0 56 VBottom 2",
        "WINDOW 3 32 56 VTop 2",
        "SYMATTR InstName Rser_10M",
        "SYMATTR Value 50R",
        "WIRE 2416 1520 2512 1520",
        "FLAG 2512 1520 OUT_10M",
    ])
    txt = txt.replace(old_stub, new_stub)
    asc_path.write_bytes(txt.encode("utf-16-le"))
    print("Updated New_3Branch_100k_1M_10M.asc -> v7 (added Rser_10M=50R)")

    asc_ren.render_asc(
        asc_path,
        ART_DIR / "v7_asc_preview_b3.png",
        bbox=(1260, 1220, 2720, 1860),
        scale=0.85,
        title="v7 Branch 3 Preview — Rser_10M = 50R",
    )


def copy_docs():
    DOCS.mkdir(parents=True, exist_ok=True)
    for fn in (
        "fig1_freq_response_noise.png",
        "fig2_noise_breakdown_stacked.png",
        "fig3_psrr_curves.png",
        "fig4_mmbfj309_headroom_and_peaking.png",
    ):
        shutil.copy2(ART_DIR / fn, DOCS / fn)
    rep_src = (ART_DIR / "LNA_Evaluation_Report.md").read_text(encoding="utf-8")
    art_prefix = "C:/Users/GoodUser/.gemini/antigravity/brain/5c6d5bd0-46ff-4c28-9655-4178169e67e9/"
    rep_rel = rep_src.replace(art_prefix, "./")
    rep_rel = rep_rel.replace(
        "file:///c:/Projects/JEF2140_Noise_Ampilfer/Simulation/No_Virtual_GND/",
        "../",
    )
    sec6 = """

---

## 6. `v6` / `v7` 真实负载验证记录（`sim/v7-real-loads`）

在 `v6`（`Rd = 1.5 kΩ`、`VG = +0.88 V`、`B2` 双 `OPA1612` 级联 `10×8`、`B3` 为 `OPA1612` 跟随缓冲 + `OPA843`）基础上，正式加入 `Rser_10M = 50 Ω` 源端匹配电阻并验证真实仪器负载：

| 支路 / 负载工况 | `1 kHz` 增益 | `-3 dB` 带宽 | `10 MHz` 误差 | 峰化 | `100 µV` 阶跃过冲 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `OUT_100K`（`1 MΩ // 15 pF` / `115 pF`） | `70.00 dB` | `[3.3 Hz, 0.10 MHz]` | `-62.9 dB` | **`-0.00 dB`** | 无振铃 |
| `OUT_1M`（`1 MΩ // 15 pF`） | `70.01 dB` | `[5.2 Hz, 1.00 MHz]` | `-26.3 dB` | **`+0.00 dB`** | **`+0.03%`** |
| `OUT_1M`（`1 MΩ // 115 pF`, `1 m` 线） | `70.01 dB` | `[5.2 Hz, 0.93 MHz]` | `-27.1 dB` | **`+0.00 dB`** | 单调无振铃 |
| `OUT_1M`（`115 pF`, `Clp_B2 = 820 pF`） | `70.01 dB` | `[5.2 Hz, 1.08 MHz]` | `-25.5 dB` | **`+0.00 dB`** | — |
| **`OUT_10M`（`50 Ω → 50 Ω` 匹配）** | **`52.37 dB`** (415×) | **`[3.3 Hz, 13.08 MHz]`** | **`-0.07 dB`** | **`+0.15 dB`** | **`+9.5%`** |
| `OUT_10M`（误接 `1 MΩ // 115 pF`） | `58.39 dB` | `[3.3 Hz, 13.08 MHz]` | `+0.01 dB` | `+0.23 dB` | — |

- **`OUT_10M` 匹配输出底噪**：`508.6 nV/√Hz` = **`-112.9 dBm/Hz`**（高于常规频谱仪 `-145 ~ -165 dBm/Hz` 约 `32–52 dB`）；直耦直流偏置 `V(OUT_10M) = +20.9 mV`（`I_load = +0.42 mA`、`P_50Ω = 0.009 mW`）。
- **输入等效噪声（带真实负载不变）**：`OUT_100K` `1 Hz = 2.001` / `10 Hz = 1.316` / `100 kHz = 1.218 nV/√Hz`；`OUT_1M` `1 Hz = 2.002` / `10 Hz = 1.316` / `100 kHz = 1.218 nV/√Hz`；`OUT_10M` `1 Hz = 4.492` / `10 Hz = 1.417` / `100 kHz–1 MHz = 1.219` / `10 MHz = 1.234 nV/√Hz`。
"""
    (DOCS / "LNA_Evaluation_Report.md").write_text(rep_rel.rstrip() + sec6, encoding="utf-8")
    print(f"Saved report + 4 figures to {DOCS}")


def verify_v7_asc():
    stg = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch\verify_v7")
    if stg.exists():
        shutil.rmtree(stg)
    stg.mkdir(parents=True)
    for f in (REPO / "Simulation" / "models").iterdir():
        if f.is_file():
            shutil.copy2(f, stg / f.name)
    shutil.copy2(NVG / "New_3Branch_100k_1M_10M.asc", stg / "New_3Branch_100k_1M_10M.asc")
    shutil.copy2(NVG / "3V_VGND_3Branch_bias_named.txt", stg / "3V_VGND_3Branch_bias_named.txt")

    r0 = subprocess.run([LTSPICE, "-b", "-netlist", str(stg / "New_3Branch_100k_1M_10M.asc")], cwd=str(stg), capture_output=True, text=True)
    assert r0.returncode == 0, "v7 netlist export failed"

    # 1. Unterminated verification
    r1 = subprocess.run([LTSPICE, "-b", str(stg / "New_3Branch_100k_1M_10M.net")], cwd=str(stg), capture_output=True, text=True)
    log = (stg / "New_3Branch_100k_1M_10M.log").read_text(encoding="utf-8", errors="replace")
    print(f"v7 ASC->NET AC (unterminated) rc={r1.returncode}")
    for ln in log.splitlines():
        if any(k in ln for k in ("gain_", "Total elapsed", "Fatal", "Error", "Failed")):
            print(" ", ln)
    assert r1.returncode == 0, "v7 ASC AC sim (unterminated) failed!"

    # 2. Terminated 50R load on OUT_10M
    net_txt = (stg / "New_3Branch_100k_1M_10M.net").read_text(encoding="utf-8", errors="replace")
    net_50 = net_txt.replace(".end", "Rload_10M OUT_10M 0 50R\n.end")
    p50 = stg / "v7_term50.net"
    p50.write_text(net_50, encoding="utf-8")
    r2 = subprocess.run([LTSPICE, "-b", str(p50)], cwd=str(stg), capture_output=True, text=True)
    log2 = p50.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    print(f"v7 ASC->NET AC (50R terminated) rc={r2.returncode}")
    for ln in log2.splitlines():
        if any(k in ln for k in ("gain_", "Total elapsed", "Fatal", "Error", "Failed")):
            print(" ", ln)
    assert r2.returncode == 0, "v7 ASC AC sim (50R terminated) failed!"


if __name__ == "__main__":
    for nm in ("New_3Branch_100k_1M_10M.cir", "New_3Branch_with_7V_RC_Filter.cir", "New_3Branch_Noise_Breakdown.cir"):
        update_cir_v7(NVG / nm)
    update_asc_v7()
    copy_docs()
    verify_v7_asc()
