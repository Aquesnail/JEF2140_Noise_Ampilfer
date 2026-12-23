# JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v13` 定版基线 `sim-v13-signoff`）

> **更新日期**：2026-12-23  
> **当前分支 / 标签**：`main`（已升级至 **`v13`** 并通过全量 Signoff，封版标签 **`sim-v13-signoff`**；封版后新增上板准备验证，见 [V13_PostSignoff_BoardPrep_Report.md](Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md)）  
> **当前里程碑**：`v13` 完成 5 项 P0 加固 + 2 项 P1 打磨优化——`R_in_u1/u15 = 1 kΩ + C_u1/u15_inp = 10 nF`（`±6V_FE` 掉电倒灌 `105.61 → 4.00 mA`，`U1 PM = 87.53°`）、`R_in_b1/b2/b2b = 680 Ω`（`Csum` 饱充翻转 `≤ 8.92 mA`）、`R_in_b3 = 220 Ω + BAV99`（`1 Vpk` `|V_id(OPA843)| ≤ 0.8859 V`）、环内有源滤波（`Cf_B1=120pF / Cf_B2a=82pF / Cf_B2b=100pF`）、四轨对称阻尼铁氧体磁珠（`±6V_FE` + `±5V_POST`，`10 MHz PSRR = 94.7 / 96.6 / 108.5 / 110.8 dB`），`.asc ↔ .cir` 最大差异 **`0.000e+00 dB`**。  
> **用途**：在新电脑拉取仓库后先读本文件与 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md)，即可无缝衔接全部参数、实测数据、P1 BOM 红线与 KiCad 同步清单。

---

## 0. 快速恢复指南
- **唯一共享模型库**：`<仓库根目录>\Simulation\models`（在 LTspice GUI `Settings → Search Paths` 中同时填入 Symbol 与 Library 搜索路径）。
- **批处理命令**：无头运行务必加 `-b`；`.cir` 使用 **UTF-8**（保留 `X§`），`.asc` 使用 **UTF-16-LE（无 BOM）** 且单位写 ASCII `u`。
- **关键标签/分支**：`sim-v13-signoff`（当前 `main` 本地封版基线，待推送）、`sim-v12-signoff`、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
- **`.gitignore`**：已忽略 `*.raw`、`*.op.raw`、`*.log`、`*.plt`、`*.db`、`*.net`、`__pycache__/`、`*.pyc`。

---

## 1. 仓库核心文件索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档 |
| `Simulation/models/` | 唯一共享模型库（`BAV199/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v13` 主原理图与主网表**（四轨对称阻尼磁珠、`R_in_u1/u15=1k+10nF`、`R_in_b1/b2/b2b=680R`、`R_in_buf=470R`、`R_in_b3=220R+BAV99`、`Cf_B1/B2a/B2b`、无 `C10/C16`、`C2/C14=3.9pF`） |
| `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v13` `+6V_FE` `PSRR+` 测试网表（沿用旧文件名） |
| `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v13` 噪声拆解网表（默认 `OUT_10M`） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v13` 具名节点偏置文件** |
| `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | `v9` 历史偏置文件 |
| `Simulation/No_Virtual_GND/README.md` | `v13` 改动与实测摘要 |
| `Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md` | **`v13` 加固与封版总报告（首选入口）** |
| `Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md` | **`v13` 封版后上板准备报告（SHG 补偿闭环 + BOM 瘦身 P0/P1 + 签核口径瑕疵）** |
| `Simulation/No_Virtual_GND/tests/shg_c55_v13/` | SHG 极端批次补偿扫参 + C55=22p 兜底闭环（可复现脚本与数据） |
| `Simulation/No_Virtual_GND/tests/bom_slim_v13/` | BOM 瘦身 P0（Csum 47µF）/ P1（钽→X7R+0.47Ω）改前后对照（可复现脚本与数据） |
| `Simulation/No_Virtual_GND/docs/Iteration_Summary_v1_to_v13.md` | **`v1 → v13` 迭代汇总、外部审查校准与项目进度报告** |
| `Simulation/No_Virtual_GND/tests/signoff_v13/SIGNOFF_V13_RESULTS.md` | **`v13` 自包含全量 Signoff 报告（含 7 环 Tian / 四轨 PSRR / OOB / THD / `ol_flip` / 全工况掉电）** |
| `Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md` | **`v13` P1 包络仿真与 BOM 选型红线报告** |
| `Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md` | `v12` 历史封版报告 |
| `Simulation/No_Virtual_GND/tests/audit_v12/AUDIT_V12_RESULTS.md` | `v12` 前置核查（`#2` 输入盲区 + `#3` 上电斜坡/灌流） |
| `Simulation/No_Virtual_GND/tests/signoff_v12/SIGNOFF_V12_RESULTS.md` | `v12` 自包含全量 Signoff 报告（可直接复现） |
| `Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md` | **`v12` P0 盲区核查（高 `gm`/开路/副环路/`Direct PTC`）** |
| `Simulation/No_Virtual_GND/docs/V11_Freeze_Report.md` | `v11` 历史封版报告 |
| `Simulation/No_Virtual_GND/tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md` | `v11` 两级输入钳位 5 方案对比报告 |
| `Simulation/No_Virtual_GND/tests/comp_v11/COMP_V11_RESULTS.md` | `v11` 补偿重调与 Tian 稳定性报告 |
| `Simulation/No_Virtual_GND/tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md` | `v10` 双域供电验证报告 |
| `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8/v9` 终检报告 |
| `Hardware/LNA_Test/` | 进行中的 KiCad 工程（同步目标，尚未合入 `v10–v12`） |

---

## 2. `v13` 电路架构与定版参数

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO + 四轨对称阻尼磁珠）
- **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`±6V_FE` 经对称阻尼铁氧体磁珠（`BLM18PG601SN1` / `MPZ1608S601A` 级 + `22 µF ESR=0.3 Ω // 100 nF // 10 nF`）得 `±6V_FE_FILT`（`5.99365 / -5.99391 V`，压降 `6.35 / 6.09 mV`）；`+6V_FE_FILT` 经 `Rfilt_6V = 15 Ω` + `22 µF // 100 nF // 10 nF` 至 `6V_JFET`（`5.86029 V`）。
- **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，同步加装同款对称阻尼铁氧体磁珠得 `±5V_POST_FILT`（`4.99127 / -4.99137 V`，压降 `8.73 / 8.63 mV`）；`OPA843` 总压差 `~10.0 V` 对称留 `2.0 V` 裕量。
- **接地与供电架构（已定案）**：**`STM32G071`（MCU）+ 模拟前端（`4S 2S+2S` 居中抽头 `GND = 0 V`）+ 金属屏蔽机壳三者共地**（在输入 BNC 外壳单点连接，数字/模拟分区星形汇合）。
  - **SWD + BNC 共地安全**：可直接共接 ST-Link 与示波器/频谱仪 BNC 地，不会短路电池。
  - **充电防短路铁律**：严禁将接在电池总负极的非隔离板载 `4S` USB 充电器地直接连到 `GND`/机壳；采用**可拆卸外置双 `2S` 平衡充电**（或彻底电气隔离方案）。
  - **MCU `3.3 V` 与 `7.0 V` 检测**：MCU 从上半组 `2S` 经独立微安级 `3.3 V` LDO（如 `TPS7A0233`）取电，测量期进 `STOP`（`< 10 µA`）；上半组 `2S` 经 MOS 选通高阻分压做 `7.0 V` 低电报警。
- **静态功耗（`v12` 参考）**：LDO 后负载 `0.643 W`（净地电流 `+1.51 mA`）；计入 `2S` 满电 `8.4 V` 下 4 颗 LDO 压损后整机真实静态发热约 `~1.0 W`。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
- `Rd` (`R6/R7/R14/R17`) = **`1.3 kΩ`**（`U5 CM` 裕量 `+0.6828 V`）；尾电流源 `R9/R19 = 1.15 kΩ`（`U1 CM` 裕量 **`+2.5199 V`**）；`Vds(U2) = 1.3740 V`、`Vds(JF1) = 1.3516 V`。
- **关机防倒灌与补偿网络**：**`R_in_u1/u15 = 1 kΩ` + `C_u1_inp/u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`**；无 `C10/C16`；**`C2/C14 = 3.9 pF`**（NP0/C0G），**`C55/C56 = 10 pF`**。Tian **`U5 = 49.34°`、`U1 = 87.53°`**（均无 `-180°` 穿越），`100 µV` 阶跃 `OS = 5.76%`、`t_r = 31.72 ns`。

### 2.3 输入保护与三路后级
- **输入网络（`12 V` 全工况 + `24 V` 偶发裕量）**：`R_lim_in = 2.2 Ω`（**1206 抗浪涌**）+ **`VIN_LIM → GND` 预留默认 DNP 的 `0603` 串联 RC 阻尼焊盘（`50 Ω + 220/470 pF C0G`）** + `R_pre = 100 Ω // R_run_sw`（`G6KU-2` 双触点并联）+ **`2× 2.2 µF`**（法拉 `CL23B 63V` `C241J225J2SC000`）`+ 100 nF + 10 nF` + **`Rbias_ac = 220 kΩ`** + **反并联低漏电 `S1M/1N4007`** + **`R_relay`（常开硬件互锁，开机延时 `≥ 100 ms` 再吸合，掉电立即断开）** + **`R_iso_in = 4.7 Ω`** + **`BAV199`**。
  - `|Z_in| @ 10 Hz = 215.07 kΩ`；热态 `55°C / 5 Ω` ESD 下 `12V/24V RUN UNPWR` `I_JFE = 23.69 / 31.54 mA`（证明 `G6KU-2` 必须常开硬件互锁），`PRE UNPWR` 仅 `12.83 / 14.50 mA`。
- **无源合路、环内有源滤波与后级保护**：`Csum1/2 = 220 µF // 100 nF + 220 Ω` → **`R_in_b1/b2 = 680 Ω`**、`R_in_buf = 470 Ω`、`R_in_b2b = 680 Ω`、`R_in_b3 = 220 Ω + 反并联 BAV99`；`Cf_B1 = 120 pF / Clp_B1 = 5.6 nF`；`Cf_B2a = 82 pF / Cf_B2b = 100 pF / Clp_B2 = 390 pF`。
  - `OUT_100K`：`70.0002 dB` / `3.39 Hz – 103.00 kHz` / `100 kHz = 1.277 nV/√Hz`（DS `KF=2.6e-18` 下 `10 Hz = 2.697`）。
  - `OUT_1M`：`69.9981 dB` / `5.21 Hz – 0.986 MHz`。
  - `OUT_10M`（`50 Ω` 端接）：`52.3639 / 52.3618 dB` / `f_hi = 11.947 / 11.727 MHz`（`Rs=0 / 50 Ω`, `10 MHz = -1.416 / -1.489 dB`）/ `100 kHz = 1.278 nV/√Hz`（DS `10 Hz = 2.910`）/ `3.5 mVpk` 摆幅 `[-1.4336, +1.4715] V`（`THD = 0.000000%`）/ `1 Vpk` 过载 `I_b2b = 5.97 mA`、`I_b3 = 10.41 mA`、`|V_id(OPA843)| = 0.8859 V`；`B1–B7` 全部 `≤ 6.78 mA`（`I_U1/U15 ≤ 4.00 mA`）；`ol_flip` `I_b1 = 8.36 mA`、`I_b2 = 8.92 mA`、`I_buf = 4.32 mA`、`I_b2b = 7.70 mA`、`|V_id(OPA843)| = 1.1871 V`。

---

## 3. 尚未解决 / 待收口问题清单（详表见 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) 与 [P1_ENVELOPE_V13_RESULTS.md](Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)）

### 已定案 / 已加注释（原 P0-1 & P0-2）
- **`U_B1` / `U_BUF` 拆分注释**：已在 `.cir` 与 `.asc` 标明**严禁共封装**及预留 `Cf // Rf_B1/Rf_B2` 焊盘，待 KiCad 原理图落地。
- **`4S (2S+2S)` 共地与供电方案**：已定案 **MCU + 模拟前端 + 机壳共地**、可拆卸外置双 `2S` 充电、上组 `2S` 微安 `3.3 V` LDO 取电与 MOS 选通 `7.0 V` 报警。

### 已闭环 P0（原 P0-3 & P0-4，详表见 [P0_CHECKS_RESULTS.md](Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md)）
- **稳定性盲区核查 ✅**：高 `gm (25 mA)` + `0 °C` + `C2 -0.25 pF` + `C10=0.2 pF` 最坏 `PM = 40.99°`（`3.9 pF`），无自激/无 `-180°` 穿越（高 `I_DSS` 批次可微调至 `4.3–4.7 pF`）；拔线开路 `Rs=∞`（`49.92°`）与 `100 pF` 开路同轴（`49.28°`）均稳定；尾电流环 `U1+U4`（`R8=10 Ω`）`PM = 87.54°`；`U_BUF` 在 `0/5/15 pF` 负载下 `PM = 47.49°/44.76°/39.73°` → **新增布局硬约束：`BUF_OUT → OPA843` 走线 `< 5 mm`（`< 3 pF`）**。
- **`Direct` 直通防护 ✅**：严禁 `VIN → VIN_INT`（`I_BAV=16.69 A`）；若保留直通模式，必须走 `VIN_LIM → VIN_AC` 且支路串联小 **`PTC`**（冷阻 `~4.7 Ω`），或首版直接取消直通继电器。

### P1 硬件 / BOM / 控制硬约束（详规见 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) 第三节）
- **BOM**：四轨统一对称阻尼磁珠 **`BLM18PG601SN1` / `MPZ1608S601A` + `22 µF`（`ESR ≈ 0.2–0.5 Ω`）`// 100 nF // 10 nF C0G`**；`R_in_u1/u15 = 1 kΩ` + **`C_u1_inp/u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`**；**`R_in_b1/b2/b2b = 680 Ω`**、`R_in_buf = 470 Ω`、`R_in_b3 = 220 Ω + BAV99`；`R_lim_in = 2.2 Ω` **1206 抗浪涌**；`VIN_LIM → GND` 预留默认 DNP **`0603` `50 Ω + 220/470 pF C0G`** 阻尼焊盘；`Rd = 1.3 kΩ` **`0.1%` 薄膜/MELF**；`S1M` 抽检低漏电（禁 `ES1D`/`MURS120`）；`Cfilt/C3/C11` 用 1210/1812 高耐压 X7R 或固态/钽（防偏压降容与微音）；`Csum/Cg` 普通音频无极性 BP/NP 电解（如 Nichicon `UES/UMW`）；保留 **`1 kΩ` 快充归零复位按键**。
- **控制与布局**：`R_relay` **常开** `G6KU-2` 必须硬件互锁（上电延时 **`≥ 100 ms`** 吸合，掉电立即断开）；`R_run_sw` 双触点并联；禁挂 ADC 测 `VIN_AC`；测量期 `STM32G071` 进 `STOP`；`VO1+/VO2+` 远离 `OUT1/OUT2`；`R40/R4` 预留三焊盘跳线；`OUT_10M` 标注含直流偏置（接无隔直频谱仪须外接商用 `50 Ω` DC Block）。
- **已入网表环内滤波**：`Cf_B1 = 120 pF / Clp_B1 = 5.6 nF`、`Cf_B2a = 82 pF / Cf_B2b = 100 pF / Clp_B2 = 390 pF`（对齐 `115 pF` 线缆 `0.986 MHz`）。

### P2（已知模型局限与二版可选）
- 模型局限：`OPA843` 无真实 PSRR/温漂；`BCM847` 无温漂；`jfex140.lib` 默认 `KF` 偏乐观（已用 `2.6e-18` 校准）；满电含 LDO 发热约 `~1.0 W`。
- 二版可选：`BCM847DS` 共基极 Cascode 对比、`DC Servo` 替代 4×`470 µF` 电解、`48 V` 背靠背 MOS 光伏驱动、`6S 4–5 mA` 白噪升级、重命名 `New_3Branch_with_7V_RC_Filter.cir`。

---

## 4. 项目进度与换电脑拉取步骤

| 阶段 | 状态 | 说明 |
| :--- | :---: | :--- |
| 仿真 `v1 → v13`（含 5 P0 + 2 P1 打磨 + P1 包络） | ✅ 已封版 | `sim-v13-signoff`（`d8af4bd`），`.asc ↔ .cir` `0.000e+00 dB` |
| 外部审查复核与客观口径校准 | ✅ 已归档 | 见 [Iteration_Summary_v1_to_v13.md](Simulation/No_Virtual_GND/docs/Iteration_Summary_v1_to_v13.md)（`THD` / `KF` / `Rbias` / `CBB/MKP` / 磁保持 `G6KU-2`） |
| 封版后 SHG 极端批次补偿闭环 | ✅ 已验证 | C55/C56=22p 按批次选贴替代未验证的"C2→4.7pF"；7 路 Tian+噪声+阶跃全过，见 [V13_PostSignoff_BoardPrep_Report.md](Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md) 第一节 |
| 封版后 BOM 瘦身 P0/P1 验证 | ✅ 已验证 | Csum 47µF + 钽→X7R+0.47Ω 阻尼，AC 零损失/恢复改善/PSRR 中段 −3.8dB 可接受；位号清单见报告 2.4 节 |
| BOM 瘦身 P2/P3/P4 | ⏳ 待开展 | P2（1M Cg→2.2µF）/ P3（10M Cg→100nF，须重扫 U_B3 Tian）/ P4（100k 挡，先定 3Hz 规格） |
| `Hardware/LNA_v13/` KiCad 同步 → DRC → 打样 → 首测 | ⏳ 进行中 | 按 `v13` 定版参数 + BOM/PCB 红线 + P0/P1 位号清单实施；磁珠 AG/PG 型号归属待核 |

1. 拉取最新提交与标签：`git pull origin main --tags`（确认 `main` 指向最新提交且 `sim-v13-signoff` 仍对齐 `d8af4bd`；当前提交与标签暂仅打在本地）。
2. 先读本文件、[Iteration_Summary_v1_to_v13.md](Simulation/No_Virtual_GND/docs/Iteration_Summary_v1_to_v13.md)、[V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) 与 [P1_ENVELOPE_V13_RESULTS.md](Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md) 即可掌握全部定版参数、BOM 硬约束与 PCB 布局红线。
3. 如需重跑仿真：在 LTspice GUI `Settings → Search Paths` 中将 Symbol 与 Library 搜索路径同时指向 `<仓库根目录>\Simulation\models`，直接运行 `Simulation/No_Virtual_GND/tests/signoff_v13/run_signoff_v13.py` 或 `tests/p1_envelope_v13/run_p1_envelope_v13.py`。
4. **下一步**：正式进入 `Hardware/LNA_Test/` KiCad 原理图与 4 层 PCB 同步（按 `v13` 定版参数与 BOM 红线合入）。
