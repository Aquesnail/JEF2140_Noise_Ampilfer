# 新方案 `v11`（封版）：`±6.0 V FE + ±5.0 V Post` + `2.2 Ω + S1M + BAV199` + 去 `C10/C16` 重调补偿

> **当前分支**：`main`（封版标签 **`sim-v11-signoff`**）  
> **额定输入保护范围**：`12 V` 全工况可靠防护（含 `RUN` 态掉电反冲）+ `24 V` 偶发热插拔裕量（`R_lim_in` 用 1206，`R_run_sw` 用 `G6KU-2` 双触点并联，`Cin` 用 50/63 V 薄膜 + 50 V C0G）  
> **`v11` 封版与进度总报告**：[docs/V11_Freeze_Report.md](docs/V11_Freeze_Report.md)  
> **`v11` 两级输入钳位对比报告**：[tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md](tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md)  
> **`v11` 补偿重调与 Tian 稳定性报告**：[tests/comp_v11/COMP_V11_RESULTS.md](tests/comp_v11/COMP_V11_RESULTS.md)  
> **`v10` 双域供电验证报告**：[tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md](tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md)  
> **`v8/v9` 终检验收报告**：[tests/signoff_v8/SIGNOFF_V8_RESULTS.md](tests/signoff_v8/SIGNOFF_V8_RESULTS.md)  
> **目录与共享库**：唯一共享模型库位于 `Simulation/models/`；废弃旧工程归档于 `Simulation/archive/LTspice_deprecated_20261219.zip`。  
> **历史演进**：`v1–v5` → `v6` → `v7` → `v8` (`sim-v8-baseline`) → `v9` (`sim-v9-signoff`) → `v10` (`sim-v10-dual-rail`) → **`v11` (`sim-v11-signoff`)**

---

## 本次 `v11` 相对 `v10` 的改动
1. **合入两级输入钳位保护 `C2_2R2_S1M_BAV199`**：
   - 输入端永久串入 `R_lim_in = 2.2R`（`VIN → VIN_LIM`，位于 `R_pre / R_run_sw` 之前）。
   - `VIN_AC` 对地新增反并联 `S1M / 1N4007`（`D_s1p VIN_AC 0 S1M`, `D_s1n 0 VIN_AC S1M`，`.model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)`，`I_FSM = 30 A`，零偏动态电阻 `~201 MΩ`）。
   - `ES1D` 因 `Is = 0.5 µA` 致 `|Z_in|` 崩至 `49.0 kΩ`、`1 Hz` 底噪飙升 `3.4×` 被淘汰。
2. **移除虚假正反馈占位电容 `C10/C16 (2 pF)` 并重调补偿**：
   - 删除 `C10 (VO1+ → OUT1, 2 pF)` 和 `C16 (VO2+ → OUT2, 2 pF)`。
   - 密勒补偿电容 `C2/C14` 由 `6 pF` 重调至 **`3.9 pF`**（标准 E12 NP0/C0G）；通道 1 前馈电容 `C§1pF`（实际值 `10 pF`）同步重命名为 **`C55`**，与通道 2 的 **`C56 (10 pF)`** 对称。
   - 经 `(C2/C14 × C55/C56)` 二维联合扫频确认：`3.9 pF / 10 pF` 在无 `C10/C16` 的 `f_hi–PM` 帕累托前沿上取得最高相位裕度（**`PM = 48.99°`**，比 `v10_ref` 的 `42.62°` 提升 **`+6.37°`**）、最低阶跃过冲（**`6.99%`** vs `8.26%`）且不改 `C55/C56` BOM。
3. **主 `.cir` 与 `.asc` 完全同步**：已通过 `LTspice -netlist` 导出校验并对比 `.meas` 精确一致（10 位小数）。

---

## `v11` 实测核心指标（LTspice 24.1.0，`solver=alt`，真实负载）
- **`.cir` 与 `.asc → .net` 增益完全一致**（默认 `Rs = 0 Ω`）：
  - `OUT_100K`：`70.0016 dB`（`f_hi = 98.0 kHz`）
  - `OUT_1M`：`69.9997 dB`（`f_hi = 0.901 MHz`）
  - `OUT_10M`（`50 Ω` 端接）：`52.3654 dB`，`f_hi = 11.737 MHz`（`Rs = 50 Ω`：**`11.554 MHz`**），`10 MHz = 50.8856 dB / -1.480 dB`（`Rs = 50 Ω`：`-1.552 dB`），`pk[100k–30M] = +0.005 dB`，`pk[30–300M] = -28.04 dB`。
- **Tian 环路稳定性（通道 1，`100 Hz – 300 MHz`）**：
  - `1 kHz` 自检：`T = 88.98 dB` vs `|V(U5_OUT)/V(OUT1)| = 89.18 dB`（差值 **`-0.206 dB`**），`arg(T) = -73.73°`。
  - 标称：**`UGF = 11.383 MHz`**，**`PM = 48.99°`**，全程至 `300 MHz` 无 `-180°` 穿越（`GM = 无穿越`）。
  - 寄生压力（`C10/C16=0.2 pF` / `0.5 pF`、`C5/C6=1–5 pF`）：`PM` 维持 **`44.79°–50.56°`**，中频峰化 `≤ +0.30 dB`。
  - 工艺角（`NOM / M1 / M2 / M3`）：`Vds ≥ 1.131 V`，`U5 CM ≥ +0.663 V`，`U1 CM = +2.519 V`，`PM = 48.17°–54.21°`。
- **输入阻抗与浪涌保护**（`C2_2R2_S1M_BAV199`，`R_src = 0.5 Ω`）：
  - `|Z_in| @ 10 Hz = 905.0 kΩ`（`v10` 为 `909.1 kΩ`）。
  - `RUN` 态 `12 V` 掉电反冲：`I_S1 = 3.834 A`，`I_BAV = 0.112 A`（较 `v10` 的 `14.195 A` 下降 **`127×`**），`I_JFE = 4 mA`，`E_pulse ≈ 0.64 mJ`。
  - `24 V` 偶发热插拔裕量：`I_S1 = 7.519 A`，`I_BAV = 0.626 A`，`I_JFE = 1 mA`（`48 V` 硬热插拔超出本版设计范围）。
- **输入等效噪声 `e_n,in`（`nV/√Hz`, `R_s = 0 Ω`）**：
  - 仓内 `KF = 0.04e-18`：`OUT_100K` `1 Hz = 3.157` | `10 Hz = 1.362` | `100 kHz = 1.243`（`+0.015` vs `v10`）| `10 MHz = 1.261`；`OUT_10M` `1 Hz = 5.191` | `10 Hz = 1.464` | `100 kHz = 1.243` | `10 MHz = 1.263`。
  - 手册 `KF = 2.6e-18`（TI `SLPS730`）：`OUT_100K` `10 Hz = 2.506`、`OUT_10M` `10 Hz = 2.563`（白噪平台不变）。
- **四轨输入参考 `PSRR`（`OUT_10M`, `dB`）**：

| 电源轨 | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`+6V_FE`** | `128.2` | `113.5` | `96.9` | `76.9` | `56.9` | `36.7` |
| **`-6V_FE`** | `139.7` | `120.2` | `100.2` | `80.2` | `60.1` | `38.7` |
| **`+5V_POST`** | `117.4` | `116.9` | `106.2` | `86.5` | `66.6` | `51.5` |
| **`-5V_POST`** | `146.9` | `130.5` | `110.6` | `90.6` | `70.6` | `53.6` |

- **瞬态阶跃 / 摆幅 / 过载**（`Rs = 50 Ω`）：
  - `100 µV` 阶跃：`OUT_10M` **`OS = 6.99%`**、`t_r = 32.48 ns`、`tail = 0.0668 mV`。
  - `3.5 mVpk @ 10 kHz` 摆幅：`OUT_10M ∈ [-1.4317, +1.4746] V`（无削波）。
  - `1 Vpk @ 10 kHz` 过载：`VSUM ∈ [-2.303, +2.271] V`（安全落在 `±5 V` 后级电源轨内）。

---

## 文件说明
- `New_3Branch_100k_1M_10M.asc` / `.cir`：`v11` 主原理图与主网表（含 `R_lim_in + S1M + BAV199`、无 `C10/C16`、`C2/C14 = 3.9 pF`、`C55/C56 = 10 pF`、`Rload_10M = 50R`）。
- `New_3Branch_with_7V_RC_Filter.cir`：`v11` `+6V_FE` `PSRR+` 测试网表（沿用原文件名保持兼容性）。
- `New_3Branch_Noise_Breakdown.cir`：`v11` 噪声拆解网表（默认观察 `OUT_10M`）。
- `pm6_pm5_bias_named.txt`：`v10/v11` 通用具名节点偏置文件（`3V_VGND_3Branch_bias_named.txt` 仅留作 `v9` 历史复现）。
- `tests/input_clamp_v11/`：`v11` 两级输入钳位对比脚本与完整报告。
- `tests/comp_v11/`：`v11` 补偿重调、Tian 稳定性与全量 Signoff 脚本及报告。
- `tests/rail_pm6_pm5/`：`v10` 双域供电验证脚本与完整报告。
