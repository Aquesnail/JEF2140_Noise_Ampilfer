# JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v10` 双域对称供电基线）

> **更新日期**：2026-12-20  
> **当前基线**：`main`（标签 **`sim-v10-dual-rail`**）  
> **当前里程碑**：完成 `v10`（`4S` 居中抽头 → `±6.0 V` 前端 + `±5.0 V` 后级 + 手筛 `MMBFJ309`）定版验证；下一步在分支 `sim/v11-input-clamp` 推进 **两级输入钳位保护（`2.2 Ω + ES1D + BAV199`）** 与 **去 `C10/C16` 后重调 `C2/C14`**。  
> **用途**：在新电脑拉取仓库后先读本文件，即可无缝衔接全部参数、实测数据与待办清单。

---

## 0. 快速恢复指南
- **唯一共享模型库**：`<仓库根目录>\Simulation\models`（在 LTspice GUI `Settings → Search Paths` 中同时填入 Symbol 与 Library 搜索路径）。
- **批处理命令**：无头运行务必加 `-b`；`.cir` 使用 **UTF-8**（保留 `X§`），`.asc` 使用 **UTF-16-LE（无 BOM）** 且单位写 ASCII `u`。
- **关键标签**：`sim-v10-dual-rail`（当前基线）、`sim-v9-signoff`（`+7V/-3V` 旧封版）、`sim-v8-baseline`、`backup-pre-reorg-20261219`。
- **`.gitignore`**：已忽略 `*.raw`、`*.op.raw`、`*.log`、`*.plt`、`*.db`、`*.net`、`__pycache__/`、`*.pyc`。

---

## 1. 仓库核心文件索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档 |
| `Simulation/models/` | 唯一共享模型库（`BAV199/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v10` 主原理图与主网表**（含 `Rload_10M = 50R`） |
| `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v10` `+6V_FE` `PSRR+` 测试网表 |
| `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v10` 噪声拆解网表（默认 `OUT_10M`） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v10` 具名节点偏置文件** |
| `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | `v9` 历史偏置文件 |
| `Simulation/No_Virtual_GND/README.md` | `v10` 改动与实测摘要 |
| `Simulation/No_Virtual_GND/tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md` | **`v10` 双域供电全套 6 组验证报告** |
| `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8/v9` 终检报告 |
| `Hardware/LNA_Test/` | 进行中的 KiCad 工程（同步目标，尚未合入 `v10`） |

---

## 2. `v10` 电路架构与关键参数

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO）
- **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`+6V_FE` 经 `Rfilt_6V = 15 Ω` + `22 µF (Rser=20 mΩ, Lser=2 nH) // 100 nF // 10 nF` 至 `6V_JFET`（`5.8665 V`）。
- **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，`OPA843` 总压差 `10.0 V` 对称留 `2.0 V` 裕量，真实对称摆幅 **`±1.525 Vpk`**（`50 Ω` 负载）。
- **静态功耗与平衡度**：`FE = 0.297 W`（`+25.32 / -24.25 mA`）、`Post = 0.346 W`（`+34.79 / -34.35 mA`），合计 **`0.643 W`**，净地电流仅 **`+1.51 mA`**。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
- `Rd` (`R6/R7/R14/R17`) = **`1.3 kΩ`**（`VO1± = 3.321 V`，`U5` 共模裕量 `+0.679 V`）。
- 尾电流源：`R9/R19 = 1.15 kΩ`、`R10/R20 = 7.5 kΩ`、`R11/R21 = 4.53 kΩ`、`C3/C11 = 22 µF (Rser=20 mΩ, Lser=2 nH)` 接 `-6V_FE`；`N016 = -1.482 V`（**`U1/U15` 共模下限裕量 `2.519 V`**，`Vce(U4) = 2.073 V`）。
- Cascode 栅偏置：`R40/R4 = 10 kΩ`（接 `6V_JFET`）、`R39/R3 = 1 kΩ`（接 `GND`）、**`C24/C1 = 15 µF` 改接 `GND (0)`**；标称 `VG = +0.533 V`，`Vds(U2) = 1.375 V`、`Vds(JF1) = 1.355 V`。**量产按手筛 `MMBFJ309` 实测均值选贴 `R39/R40`**（PCB 预留 `R40` 接正/负轨三焊盘跳线）。

### 2.3 输入网络与三路后级
- 输入端：`R_pre = 100 Ω // R_run_sw` + `4×2.2 µF` 隔直 + `Rbias_ac = 1 MΩ` + `R_relay` + `BAV199`（**`v11` 待验证升级为 `2.2 Ω + ES1D + BAV199` 两级钳位**）。
- 无源合路 `VSUM`：`Csum1/2 = 220 µF (Rser=50 mΩ, Lser=20 nH) // 100 nF (Rser=20 mΩ, Lser=1 nH) + 220 Ω`（对地 `10 kΩ`）。
- 后级（2× `OPA1612` + 1× `OPA843`）：`OUT_100K`（`70.00 dB`, `97.8 kHz`）、`OUT_1M`（`70.00 dB`, `0.898 MHz`）、`OUT_10M`（`U_BUF + OPA843 21× + 50 Ω`, 端接 `52.37 dB`, `12.44 MHz`, `pk=+0.00 dB`）。

---

## 3. 待收口事项（进入 KiCad PCB 之前）
1. **`v11` 两级输入钳位验证**：`2.2 Ω` 永久限流 + `VIN_AC` 反并联 `ES1D`（对比 `S1M/MURS120/MURS320`）+ `VIN_INT` `BAV199` 精细钳位（重点核查低频输入阻抗、`1 Hz` 噪声代价与 `RUN` 态掉电浪涌分流）。
2. **移除假占位电容 `C10/C16 (2 pF)` 后重调 `C2/C14`**：当前去除 `C10/C16`（改 `0.2 pF`）后 `OUT_10M` 带宽降至 `8.35 MHz`（`10 MHz = -3.84 dB`），需调小 `C2/C14` 至 `~4.0–4.7 pF` 并补跑 Tian 环路相位裕度（扫至 `300 MHz`）。
3. **其余硬件选型约束**：
   - `Csum1/2` 与 `Cg_B*` 必须使用 **无极性（BP/NP）电容**（防反压损坏）；
   - `Cin` 如需低介质吸收与低 `1 Hz` 损耗，优先选 **PP/MKP**（大脚距）而非 `5 mm` PET；
   - `OUT_10M` 输出评估可切换隔直/保护，防开机或过载直流打坏 `50 Ω` 频谱仪；
   - 测量期间 `STM32G071` 进 `STOP` 停振，快充复位经继电器/干簧管隔离；
   - `jfex140.lib` 的 `KF` 在评估真实 `10 Hz` 噪声时应按 TI `SLPS730` 取 `2.6e-18`（预期 `10 Hz ≈ 2.50–2.56 nV/√Hz`）。
