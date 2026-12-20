# JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v12` 封版基线）

> **更新日期**：2026-12-20  
> **当前分支 / 标签**：`main`（封版标签 **`sim-v12-signoff`**）  
> **当前里程碑**：`v12` 仿真正式封版——在 `v11` 基础上合入 4 项审查加固（`2×2.2 µF` 法拉 `CL23B 63V`、`Rbias_ac=220 kΩ`、`R_iso_in=4.7 Ω`、`R_in_b1/b2/buf=470 Ω`），并通过 `.cir/.asc` 精确一致校验与自包含全量 Signoff（含无 `.loadbias` 上/掉电灌流 `≤ 6.16 mA`）。  
> **用途**：在新电脑拉取仓库后先读本文件与 [V12_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md)，即可无缝衔接全部参数、实测数据、未决问题与 KiCad 同步清单。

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
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v12` 主原理图与主网表**（`2×2.2 µF`、`Rbias=220k`、`2.2R+S1M+4.7R+BAV199`、`R_in_post=470R`、无 `C10/C16`、`C2/C14=3.9pF`） |
| `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v12` `+6V_FE` `PSRR+` 测试网表（沿用旧文件名） |
| `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v12` 噪声拆解网表（默认 `OUT_10M`） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v10–v12` 通用具名节点偏置文件** |
| `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | `v9` 历史偏置文件 |
| `Simulation/No_Virtual_GND/README.md` | `v12` 改动与实测摘要 |
| `Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md` | **`v12` 封版与未决问题总报告（首选入口）** |
| `Simulation/No_Virtual_GND/tests/audit_v12/AUDIT_V12_RESULTS.md` | `v12` 前置核查（`#2` 输入盲区 + `#3` 上电斜坡/灌流） |
| `Simulation/No_Virtual_GND/tests/signoff_v12/SIGNOFF_V12_RESULTS.md` | `v12` 自包含全量 Signoff 报告（可直接复现） |
| `Simulation/No_Virtual_GND/docs/V11_Freeze_Report.md` | `v11` 历史封版报告 |
| `Simulation/No_Virtual_GND/tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md` | `v11` 两级输入钳位 5 方案对比报告 |
| `Simulation/No_Virtual_GND/tests/comp_v11/COMP_V11_RESULTS.md` | `v11` 补偿重调与 Tian 稳定性报告 |
| `Simulation/No_Virtual_GND/tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md` | `v10` 双域供电验证报告 |
| `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8/v9` 终检报告 |
| `Hardware/LNA_Test/` | 进行中的 KiCad 工程（同步目标，尚未合入 `v10–v12`） |

---

## 2. `v12` 电路架构与定版参数

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO）
- **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`+6V_FE` 经 `Rfilt_6V = 15 Ω` + `22 µF // 100 nF // 10 nF` 至 `6V_JFET`（`5.8665 V`）。
- **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，`OPA843` 总压差 `10.0 V` 对称留 `2.0 V` 裕量。
- **静态功耗**：LDO 后负载 **`0.643 W`**（净地电流 `+1.51 mA`）；计入 `2S` 满电 `8.4 V` 下 4 颗 LDO 压损后整机真实静态发热约 **`~1.0 W`**。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
- `Rd` (`R6/R7/R14/R17`) = **`1.3 kΩ`**（`VO1± = 3.321 V`，`U5 CM` 裕量 `+0.679 V`）；尾电流源 `R9/R19 = 1.15 kΩ`、`N016 = -1.482 V`（`U1 CM` 裕量 **`+2.519 V`**）；`VG = +0.533 V`（`C24/C1 = 15 µF` 接 `GND`），`Vds(U2) = 1.375 V`、`Vds(JF1) = 1.355 V`。
- **补偿网络**：无 `C10/C16`；**`C2/C14 = 3.9 pF`**（NP0/C0G），**`C55/C56 = 10 pF`**。Tian **`PM = 48.80°`**（无 `-180°` 穿越），`100 µV` 阶跃 `OS = 7.14%`。

### 2.3 输入保护与三路后级
- **输入网络（`12 V` 全工况 + `24 V` 偶发裕量）**：`R_lim_in = 2.2 Ω`（**1206 抗浪涌**）+ `R_pre = 100 Ω // R_run_sw`（`G6KU-2` 双触点并联）+ **`2× 2.2 µF`**（法拉 `CL23B 63V` `C241J225J2SC000`）`+ 100 nF + 10 nF` + **`Rbias_ac = 220 kΩ`** + **反并联低漏电 `S1M/1N4007`** + **`R_relay`（常开，开机延时 `≥ 100 ms` 再吸合）** + **`R_iso_in = 4.7 Ω`** + **`BAV199`**。
  - `|Z_in| @ 10 Hz = 215.07 kΩ`；关机 `12 V RUN` `I_JFE = 14.38 mA`、`I_BAV = 0.012 A`；`S1M` $V_{fr}$ 尖峰 `I_BAV = 0.72 A`。
- **无源合路与后级保护**：`Csum1/2 = 220 µF // 100 nF + 220 Ω` → **`R_in_b1/b2/buf = 470 Ω`**（无初值上/掉电 `OPA1612` 灌流 **`≤ 6.16 mA`**）→ 2× `OPA1612` + 1× `OPA843`。
  - `OUT_100K`：`70.00 dB` / `98.0 kHz` / `100 kHz = 1.276 nV/√Hz`（DS `KF=2.6e-18` 下 `10 Hz = 2.696`）。
  - `OUT_1M`：`70.00 dB` / `0.901 MHz`。
  - `OUT_10M`（`50 Ω` 端接）：`52.37 dB` / `f_hi = 11.68 MHz`（`Rs=50 Ω` 为 `11.50 MHz`, `10 MHz = -1.56 dB`）/ `100 kHz = 1.277 nV/√Hz` / `3.5 mVpk` 摆幅 `[-1.431, +1.474] V` / `1 Vpk` 过载 `VSUM ∈ [-4.100, +4.063] V`。

---

## 3. 尚未解决 / 待收口问题清单（进 KiCad PCB 前必看）

### P0（进 4 层板前必须处理）
1. **拆分 `U_B1`（`80×`）与 `U_BUF`（`OUT_10M`）双运放封装**，并在 `Rf_B1/Rf_B2` 并联电容做有源主滤波。
2. **`4S (2S+2S)` 充电/SWD 防共地炸电池规范**：严禁 USB/SWD 负极地与示波器 BNC 居中模拟地同时直连；定死外置充电/隔离方案、`MCU 3.3 V` 取电与 `7.0 V` 低电报警。
3. **最坏稳定性补盲**：补测 `JFE2140` 高 `I_DSS/gm` + `0 °C` 低温 + `C2` 负容差角、拔线开路 `Rs = ∞` 双通道耦合、以及 `U1/U15+BCM847` 与 `U_BUF` 环路裕度。
4. **`Direct` 直通模式**严禁绕过 `R_lim_in` 限流保护。

### P1（画板与 BOM 顺手收口）
5. **BOM 硬约束与对称退耦**：`R_lim_in = 2.2 Ω` 1206 抗浪涌；`Rd = 1.3 kΩ` `0.1%` 薄膜/MELF；`S1M` 实测抽检低漏电（禁 `ES1D`/`MURS120`）；`Cfilt/C3/C11` 防偏压降容与压电微音；`Csum/Cg` 无极性 BP/NP；`-6V_FE` 补对称高频退耦。
6. **开机/预充控制**：`R_relay` 常开 `G6KU-2` 上电延时 **`≥ 100 ms`** 再吸合；`R_run_sw` 双触点并联；禁挂 ADC 测 `VIN_AC`；测量期间 `STM32G071` 进 `STOP` 停振；`R40/R4` 预留三焊盘跳线。
7. **`OUT_10M` 与 `Clp_B2`**：标注 `OUT_10M` 含直流偏置（接无隔直频谱仪须串商用 `50 Ω` DC Block）；`Clp_B2` 改 `820 pF`（对齐 `115 pF` 线缆 `1.0 MHz`）。

### P2（已知模型局限与二版可选）
8. 模型局限：`OPA843` 无真实 PSRR/温漂；`BCM847` 无温漂；`jfex140.lib` 默认 `KF` 偏乐观（已用 `2.6e-18` 校准）；满电含 LDO 发热约 `~1.0 W`。
9. 二版可选：`BCM847DS` 共基极 Cascode 对比、`DC Servo` 替代 4×`470 µF` 电解、`48 V` 背靠背 MOS 光伏驱动、`6S 4–5 mA` 白噪升级、重命名 `New_3Branch_with_7V_RC_Filter.cir`。
