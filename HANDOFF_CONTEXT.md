# JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v12` 封版基线）

> **更新日期**：2026-12-20  
> **当前分支 / 标签**：`main`（封版标签 **`sim-v12-signoff`**）  
> **当前里程碑**：`v12` 仿真正式封版——在 `v11` 基础上合入 4 项审查加固（`2×2.2 µF` 法拉 `CL23B 63V`、`Rbias_ac=220 kΩ`、`R_iso_in=4.7 Ω`、`R_in_b1/b2/buf=470 Ω`），并通过 `.cir/.asc` 精确一致校验、自包含全量 Signoff（含无 `.loadbias` 上/掉电灌流 `≤ 6.16 mA`）。  
> **用途**：在新电脑拉取仓库后先读本文件与 [V12_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md)，即可无缝衔接全部参数、实测数据与 KiCad 同步清单。

---

## 0. 快速恢复指南
- **唯一共享模型库**：`<仓库根目录>\Simulation\models`（在 LTspice GUI `Settings → Search Paths` 中同时填入 Symbol 与 Library 搜索路径）。
- **批处理命令**：无头运行务必加 `-b`；`.cir` 使用 **UTF-8**（保留 `X§`），`.asc` 使用 **UTF-16-LE（无 BOM）** 且单位写 ASCII `u`。
- **关键标签/分支**：`sim-v12-signoff`（当前 `main` 封版基线）、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
- **`.gitignore`**：已忽略 `*.raw`、`*.op.raw`、`*.log`、`*.plt`、`*.db`、`*.net`、`__pycache__/`、`*.pyc`。

---

## 1. 仓库核心文件索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档 |
| `Simulation/models/` | 唯一共享模型库（`BAV199/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v11` 主原理图与主网表**（含 `2.2R+S1M+BAV199`、无 `C10/C16`、`C2/C14=3.9pF`、`C55/C56=10pF`、`Rload_10M=50R`） |
| `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v11` `+6V_FE` `PSRR+` 测试网表 |
| `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v11` 噪声拆解网表（默认 `OUT_10M`） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v10/v11` 具名节点偏置文件** |
| `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | `v9` 历史偏置文件 |
| `Simulation/No_Virtual_GND/README.md` | `v11` 改动与实测摘要 |
| `Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md` | **`v12` 封版总报告（首选入口，含 `v11→v12` 变化与 KiCad 清单）** |
| `Simulation/No_Virtual_GND/tests/audit_v12/AUDIT_V12_RESULTS.md` | `v12` 前置核查（`#2` 输入盲区 + `#3` 上电斜坡/灌流） |
| `Simulation/No_Virtual_GND/tests/signoff_v12/SIGNOFF_V12_RESULTS.md` | `v12` 自包含全量 Signoff 报告 |
| `Simulation/No_Virtual_GND/docs/V11_Freeze_Report.md` | `v11` 历史封版报告 |
| `Simulation/No_Virtual_GND/tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md` | `v11` 两级输入钳位 5 方案对比报告 |
| `Simulation/No_Virtual_GND/tests/comp_v11/COMP_V11_RESULTS.md` | **`v11` 补偿重调、Tian 稳定性与全量 Signoff 报告** |
| `Simulation/No_Virtual_GND/tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md` | `v10` 双域供电全套 6 组验证报告 |
| `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8/v9` 终检报告 |
| `Hardware/LNA_Test/` | 进行中的 KiCad 工程（同步目标，尚未合入 `v10/v11`） |

---

## 2. `v11` 电路架构与关键参数

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO，同 `v10`）
- **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`+6V_FE` 经 `Rfilt_6V = 15 Ω` + `22 µF (Rser=20 mΩ, Lser=2 nH) // 100 nF // 10 nF` 至 `6V_JFET`（`5.8665 V`）。
- **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，`OPA843` 总压差 `10.0 V` 对称留 `2.0 V` 裕量。
- **静态功耗与平衡度**：`FE = 0.297 W`、`Post = 0.346 W`，合计 **`0.643 W`**，净地电流仅 **`+1.51 mA`**。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
- `Rd` (`R6/R7/R14/R17`) = **`1.3 kΩ`**（`VO1± = 3.321 V`，`U5` 共模裕量 `+0.679 V`）。
- 尾电流源：`R9/R19 = 1.15 kΩ`、`R10/R20 = 7.5 kΩ`、`R11/R21 = 4.53 kΩ`、`C3/C11 = 22 µF` 接 `-6V_FE`；`N016 = -1.482 V`（`U1/U15` 共模下限裕量 **`2.519 V`**，`Vce(U4) = 2.073 V`）。
- Cascode 栅偏置：`R40/R4 = 10 kΩ`（接 `6V_JFET`）、`R39/R3 = 1 kΩ`（接 `GND`）、`C24/C1 = 15 µF` 接 `GND`；标称 `VG = +0.533 V`，`Vds(U2) = 1.375 V`、`Vds(JF1) = 1.355 V`。量产按手筛 `MMBFJ309` 实测均值选贴 `R39/R40`。
- **补偿网络（`v11` 定版）**：移除虚假正反馈占位电容 `C10/C16 (2 pF)`；**`C2/C14 = 3.9 pF`**（NP0/C0G），**`C55`（原 `C§1pF`）/`C56 = 10 pF`**。Tian `PM = 48.99°`（`+6.37°` vs `v10_ref`），全程至 `300 MHz` 无 `-180°` 穿越，`100 µV` 阶跃过冲 `6.99%`（vs `8.26%`），中频峰化 `+0.005 dB`。

### 2.3 两级输入钳位保护与三路后级
- **输入网络（`v11` 定版 `C2_2R2_S1M_BAV199`，`12 V` 全工况 + `24 V` 偶发裕量）**：`R_lim_in = 2.2 Ω`（**1206 封装**）+ `R_pre = 100 Ω // R_run_sw`（**`G6KU-2` 双触点并联**）+ `4×2.2 µF` 隔直（50/63 V 薄膜 + 50 V C0G）+ `Rbias_ac = 1 MΩ` + **一级反并联 `S1M/1N4007`（`I_FSM = 30 A`, `|Z_in| @ 10 Hz = 905 kΩ`）** + `R_relay` + **二级 `BAV199`**。
  - `12 V` `RUN` 态掉电反冲：`I_S1 = 3.834 A`，`I_BAV = 0.112 A`（下降 `127×`），`I_JFE = 4 mA`，`E_pulse ≈ 0.64 mJ`。
  - `24 V` 偶发热插拔裕量：`I_S1 = 7.519 A`，`I_BAV = 0.626 A`，`I_JFE = 1 mA`（`48 V` 硬热插拔超出本版设计范围，暂不引入背靠背 MOS 光伏驱动）。
- **无源合路 `VSUM`**：`Csum1/2 = 220 µF (Rser=50 mΩ, Lser=20 nH) // 100 nF + 220 Ω`（对地 `10 kΩ`）。
- **三路后级（2× `OPA1612` + 1× `OPA843`）**：
  - `OUT_100K`：`70.00 dB`，`98.0 kHz`，`100 kHz e_n,in = 1.243 nV/√Hz`（DS `KF=2.6e-18` 下 `10 Hz = 2.506 nV/√Hz`）。
  - `OUT_1M`：`70.00 dB`，`0.901 MHz`。
  - `OUT_10M`（`50 Ω` 端接）：`52.37 dB`，`f_hi = 11.74 MHz`（`Rs=50 Ω` 为 `11.55 MHz`，`10 MHz = -1.55 dB`），`100 kHz e_n,in = 1.243 nV/√Hz`，`3.5 mVpk` 摆幅 `[-1.432, +1.475] V`，`1 Vpk` 过载 `VSUM ∈ [-2.303, +2.271] V`。

---

## 3. 进入 KiCad PCB 前待收口事项
1. **同步 `v11` 至 `Hardware/LNA_Test/`**：双域电源（`±6.0 V FE + ±5.0 V Post`）、`R_lim_in = 2.2 Ω`（1206）+ `R_run_sw`（`G6KU-2` 双触点并联）+ 反并联 `S1M` + `BAV199`、移除 `C10/C16`（PCB 走线务必将 `VO1+/VO2+` 远离 `OUT1/OUT2`）、`C2/C14 = 3.9 pF` NP0/C0G、`C55/C56 = 10 pF` NP0/C0G、预留 `R40` 接正/负轨三焊盘跳线。
2. **器件选型约束**：
   - `S1M`（或低漏电 `1N4007` 级硅管）实测确认室温低漏电；**禁用 `ES1D` / `MURS120`**（`Is` 过大破坏低频阻抗与 `1 Hz` 噪声）；
   - `Cin`（`12 V` / `24 V` 范围）：`4×2.2 µF` 选 **50/63 V** 薄膜（优先 PP/MKP），`100 nF / 10 nF` 选 **50 V C0G/NP0**；
   - `Csum1/2` 与 `Cg_B*` 必须使用 **无极性（BP/NP）电容**（防反压损坏）；
   - `OUT_10M` 输出评估可切换隔直/保护，防开机或过载直流打坏 `50 Ω` 频谱仪；
   - 测量期间 `STM32G071` 进 `STOP` 停振，快充复位经继电器/干簧管隔离；
   - `jfex140.lib` 的 `KF` 评估真实 `10 Hz` 噪声时按 TI `SLPS730` 取 `2.6e-18`（预期 `10 Hz ≈ 2.506–2.563 nV/√Hz`）。
