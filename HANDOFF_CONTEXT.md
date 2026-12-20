# JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v9` 仿真已封版）

> **更新日期**：2026-12-20  
> **当前基线**：`main`（与 `sim/v9-signoff` 一致，commit `8849169`，标签 **`sim-v9-signoff`**）  
> **当前里程碑**：**LTspice 仿真侧 100% 签字封版**；下一阶段为 **KiCad 原理图同步与 4 层 PCB 布局**。  
> **用途**：在新电脑拉取仓库后，只需打开本文件（或让 AI 先读本文件），即可无缝衔接全部参数、实测数据、设计决策与待办清单。

---

## 0. 新电脑 5 分钟恢复指南

### 0.1 拉取仓库与核对分支/标签
```powershell
git clone git@github.com:Aquesnail/JEF2140_Noise_Ampilfer.git
cd JEF2140_Noise_Ampilfer
git fetch --all --tags
git status -sb          # 应显示 ## main...origin/main
git log -n 4 --oneline --decorate
```
- **远端仓库**：`git@github.com:Aquesnail/JEF2140_Noise_Ampilfer.git`
- **关键标签**：
  - `sim-v9-signoff`（`8849169`）：当前封版基线
  - `sim-v8-baseline`（`71d9106`）：终检前 `v8` 基线
  - `backup-pre-reorg-20261219`（`0d86696`）：仓库重构前安全快照
- **历史分支演进**：`backup/pre-reorg-20261219` → `sim/v1-supply-change` → `sim/v2-no-out4` → `sim/v3-low-id-high-rd` → `sim/v4-psrr-measure` → `sim/v5-3branch` → `sim/v6-rd1k5-opa1612buf` → `sim/v7-real-loads` → `sim/v8-input-ac-coupling` → **`sim/v9-signoff`**（已合入 `main`）

### 0.2 LTspice 环境配置（无需复制任何模型）
- **版本**：LTspice 24.1.x（`v9` 使用 LTspice 24.1.10 验证）
- **唯一共享模型库**：`<仓库根目录>\Simulation\models`
- **GUI 首次打开前设置**：在 LTspice → `Settings` → `Search Paths` 中，将 `<仓库根目录>\Simulation\models` 同时填入 **Symbol Search Path** 与 **Library Search Path**。
- **直接运行主原理图**：打开 `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc`，点 Run 即可在约 `4.8 s` 内收敛（已内置 `.options solver=alt` 和 `.loadbias 3V_VGND_3Branch_bias_named.txt`）。

### 0.3 自动化脚本与文件编码约定（防踩坑）
- **批处理命令**：无头导出网表/仿真务必加 `-b`（如 `LTspice.exe -b -netlist ...` 或 `LTspice.exe -b -ascii ...`），否则缺符号时会弹模态窗卡死。
- **文件编码**：
  - `.cir` 网表：必须使用 **UTF-8** 读写（保留 `X§U2` 等 `§` 字符）。
  - `.asc` 原理图：必须使用 **UTF-16-LE（无 BOM）**，且单位写 ASCII `u`（如 `10uF`、`470uF`），避免 LTspice 二次编码乱码。
- **防爆盘**：`.tran` 仿真务必加 `.save <所需节点>`，否则大时间窗会产生数百 MB `.raw`。
- **Python 环境**：Python 3（仓库中图表/预览脚本依赖 `Pillow`，无 `numpy`/`matplotlib` 硬依赖）。
- **`.gitignore`**：已忽略 `*.raw`、`*.op.raw`、`*.log`、`*.plt`、`*.db`、`*.net`、`__pycache__/`、`*.pyc`（保留 `Simulation/archive/*.zip`）。

### 0.4 新电脑开新会话可复制的开场白
> 请先阅读仓库根目录的 `HANDOFF_CONTEXT.md` 和 `Simulation/No_Virtual_GND/README.md`。目前 LTspice 仿真已在 `main`（标签 `sim-v9-signoff`）正式封版，接下来我们准备开始推进 KiCad 原理图同步与 4 层 PCB 布局。

---

## 1. 仓库目录与文件总索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档（跨电脑/跨会话总入口） |
| `Simulation/models/` | **唯一共享模型库**（26 个 `.lib/.asy/.mdl/.txt` + `README.md`；含已修正相对路径的 `BAV199.asy` 等） |
| `Simulation/archive/LTspice_deprecated_20261219.zip` | 已废弃旧版 `Simulation/LTspice/` 的完整归档备份 |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` | **`v9` 封版主原理图**（LTspice GUI 直接打开） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.cir` | **`v9` 封版主网表**（与 `.asc` 拓扑及参数完全一致） |
| `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v9` 专用 `+7V` `PSRR+` AC 测试网表（`V3=7V AC 1, V2=0`） |
| `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v9` 噪声拆解网表（默认观察 `OUT_10M`） |
| `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | **`v9` 专用具名节点偏置文件**（`880/900` 节点，剔除了易重编号的 `V(n0xx)`，含 `V(7v_jfet)=6.8277 V`） |
| `Simulation/No_Virtual_GND/3V_VGND_JFET_FILTER_BJT.txt` | 保留的 `v5` 旧偏置文件，仅用于历史 `tests/` 复现 |
| `Simulation/No_Virtual_GND/README.md` | `v9` 改动与实测摘要 |
| `Simulation/No_Virtual_GND/docs/LNA_Evaluation_Report.md` | 完整噪声/PSRR/失配评估报告（含 `fig1`–`fig4` 实跑曲线图） |
| `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8` 三组终检验收报告（及 `run_signoff_v8.py`） |
| `Simulation/No_Virtual_GND/tests/input_ac_coupling/INPUT_AC_COUPLING_RESULTS.md` | 输入隔直/浪涌方案对比报告（及 `run_input_ac_coupling.py`） |
| `Simulation/No_Virtual_GND/tests/psrr_jfet_mismatch/` | `JFE2140` 失配与 `PSRR` 敏感度扫描（`v5` 基线） |
| `Simulation/No_Virtual_GND/tests/mmbfj309_mismatch/` | `MMBFJ309` Cascode 失配与 `10 MHz` 峰化根因分析（`v5` 基线） |
| `Hardware/LNA_Test/` | **待同步的 KiCad 工程**（仍为旧单电源虚地拓扑：97 项 ERC 错误、17 处缺失封装、`LNA.kicad_pcb` 为空） |

---

## 2. `v9` 封版电路架构与完整参数表

### 2.1 供电与 `+7V` 漏极 RC 退耦
- **主电源**：电池供电 / 低噪 LDO 稳压输出 **`+7V`** (`V3`) 与 **`-3V`** (`V4`)。
- **`+7V` JFET 漏极 RC 退耦（已合入主图）**：
  - `Rfilt_7V = 22 Ω`（`7V → 7V_JFET`）+ `Cfilt_10u (10 µF, Rser=20 mΩ)` // `Cfilt_100n (100 nF, Rser=20 mΩ, Lser=1 nH)` // `Cfilt_10n (10 nF, Rser=20 mΩ, Lser=0.6 nH)`。
  - 统一给 `R6/R7/R14/R17` 以及 `X§U2/U3/U6/U7` 的 `VCH` 引脚供电（压降仅 `0.172 V`，`V(7V_JFET) = 6.8277 V`）。

### 2.2 输入隔直、预充保护、继电器与钳位
- **预充/运行开关**：`R_pre = 100 Ω` 与 `R_run_sw`（`0.05 Ω` 等效）并联。热插拔时断开 `R_run_sw` 仅走 `R_pre` 限流；稳态闭合零噪声代价。
- **隔直电容阵**：`4 × 2.2 µF / 63 V`（`5 mm` 脚距薄膜电容并联，`Rser=25 mΩ, Lser=6 nH`）`// 100 nF (Rser=10 mΩ, Lser=1 nH) // 10 nF (Rser=10 mΩ, Lser=0.8 nH)`，总计 `8.91 µF`。
- **偏置与信号继电器扩展口**：`Rbias_ac = 1 MΩ` → `R_relay = 0.1 Ω`（`G6KU-2` 等效，预留 `R_direct_sw` 切换直通或外接超大电容超低频级）→ `VIN_INT`（含 `C_relay = 2 pF`、`R_bleed = 10 MΩ`）。
- **输入钳位**：`X§D_prot 0 0 VIN_INT BAV199`（反并联对地钳位；注意 `BAV199.lib` 引脚顺序为 `P1_A1 P2_K2 P3_COM`）。

### 2.3 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA161x`）
- **对称 Cascode 偏置（根治 `MMBFJ309` 失配坍塌与峰化）**：
  - 漏极电阻 `R6 / R7 / R14 / R17 (Rd)` = **`1.5 kΩ`**
  - Cascode 栅分压：`R39 / R3` = **`3.92 kΩ`**、`R40 / R4` = **`6.19 kΩ`**（`VG = 0.8773 V`）
  - 尾电流参考电容统一：`C3 = C11 = 22 µF`
  - 标称管压降：`Vds(U2) = 1.7188 V`、`Vds(JF1) = 1.5799 V`、`OUT1 = +0.0012 V`
- **无源隔直平均合路母线 `VSUM`**：彻底移除旧版单端射随 `U17/U18`，两路 `OUT1/OUT2` 各经 `220 µF // 100 nF + 220 Ω` 汇至 `VSUM`（对地 `10 kΩ`，等效增益 `~39.6×`，保留双路 `√2` 降噪）。

### 2.4 三路分级后级（共 **2 × `OPA1612` + 1 × `OPA843`**）
- **`OUT_100K`（接高阻示波器）**：`U_B1 (OPA1612 #1A)` 同相 `80×`（`7.9 kΩ / 100 Ω`）+ `160 Ω / 10 nF` RC 低通。
- **`OUT_1M`（接高阻示波器）**：`U_B2a (OPA1612 #2A)` `10×`（`900 Ω / 100 Ω`）级联 `U_B2b (OPA1612 #2B)` `8×`（`700 Ω / 100 Ω`）+ `160 Ω / 1 nF` RC 低通。
- **`OUT_10M`（接 `50 Ω` 频谱仪 / 示波器）**：`U_BUF (OPA1612 #1B)` 单位增益缓冲隔离 `VSUM` 与 `OPA843` → `U_B3 (OPA843)` 同相 `21×`（`2 kΩ / 100 Ω`）+ `Rser_10M = 50 Ω` 源端匹配。
- **`Cg_B*` 真实 ESR 建模**：4 支路 `Cg_B1/B2a/B2b/B3` 为 `470 µF, Rser=50 mΩ, Lser=25 nH`；对应 `100 nF` 并联旁路为 `Rser=20 mΩ, Lser=1 nH`。

---

## 3. `v9` 实测封版指标与关键设计决策

### 3.1 `v9` 端到端实测性能（LTspice 24.1.10，真实负载：`OUT_100K/1M → 1 MΩ // 115 pF`，`OUT_10M → 50 Ω`）
- **`.asc → .net` 导出与收敛**：网表连通性与 ESR 断言全通过，**`4.839 s`** 收敛，空载增益 **`70.00 / 70.00 / 58.39 dB`**。
- **幅频与输入等效噪声 `e_n,in` (`R_s = 0 Ω`, `nV/√Hz`)**：

| 支路 | `1 kHz` 增益 | `-3 dB` 带宽 | `10 MHz` / 峰化 | `1 Hz` | `10 Hz` | `100 Hz` | `1 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`OUT_100K`** | **`70.00 dB`** (`~3162×`) | `3.38 Hz – 97.8 kHz` | `-62.98 / -3.21 dB` | `3.135` | **`1.339`** | `1.230` | `1.220` | **`1.219`** | `1.220` | `1.238` |
| **`OUT_1M`** | **`70.00 dB`** (`~3162×`) | `5.21 Hz – 0.898 MHz` | `-27.07 / -0.06 dB` | `3.135` | **`1.339`** | `1.230` | `1.220` | **`1.219`** | `1.219` | `1.238` |
| **`OUT_10M`** | **`52.37 dB`** (`~415×`) | `3.38 Hz – 12.92 MHz` | **`-0.06 / +0.17 dB`** | `5.100` | **`1.438`** | `1.241` | `1.222` | **`1.220`** | `1.220` | `1.239` |

*(注：`OUT_10M` 接 `50 Ω` 负载输出底噪为 **`-112.9 dBm/Hz`**，未端接高阻时高 `+6.02 dB` 为 `58.39 dB`；`R_s = 50 Ω` 源阻下 `v8` 实测 `OUT_100K/10M` `100 kHz = 1.522 nV/√Hz`。)*

- **`PSRR+`（`v9` 含 `22 Ω` RC 退耦，`dB`）与 `PSRR-`（`v8` 标称 `C0` / 失配 `C2`，`dB`）**：

| 指标 | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PSRR+` `OUT_100K` (`v9`)** | `127.3` | `111.0` | `95.4` | `78.5` | `77.7` | `97.2` |
| **`PSRR+` `OUT_10M` (`v9`)** | `118.5` | `111.9` | **`95.3`** | **`75.4`** | **`55.4`** | **`34.3`** |
| `PSRR-` `OUT_10M` (`v8` `C0` / `C2`) | `125.7 / 95.9` | `118.1 / 97.0` | `98.9 / 94.9` | `78.9 / 79.0` | `58.9 / 59.1` | `38.6 / 38.9` |

- **`OUT_10M` 小信号 `100 µV` 阶跃（`v9`, `1 ns` 上升）**：
  - `50 Ω` 匹配：过冲 **`+9.8%`**，`tr = 30.0 ns`，尾部 `[1.8–2.4 µs]` p2p **`0.0504 mV`**（较 `v8` 下降 `6×`）
  - 误接 `1 MΩ // 115 pF`：过冲 **`+10.6%`**，`tr = 30.0 ns`，尾部 `[1.8–2.4 µs]` p2p **`0.1016 mV`**

### 3.2 终检验收要点（详见 `SIGNOFF_V8_RESULTS.md`）
- **大信号过载恢复**：无锁死、无自激。`10 mV` 脉冲下 `OUT_100K/1M` 分别 `0.009/0.008 ms` 退饱和、`162/285 ms` 回到 `±10 mV`。`±1 V` 脉冲触发 `BAV199` 钳位后，`Cin (8.91 µF)` 残留 `±266 mV`（经 `1 MΩ` 以 `τ ≈ 8.9 s` 单调泄放），`OUT1` 在 `5.67–12.76 s` 退饱和并归零；`VSUM < -1.0 V` 时 `OPA1612` 触及下限输入共模 `V- + 2 V = -1.0 V`，回升后自动退出。
- **`+12 V` 热插拔预充浪涌**（`R_run_sw` 断开）：`I_D_pk = 109.6 mA`（远低于 `BAV199` 直流额定 `215 mA`），`V_pk = 1.021 V`，`V@5 ms = 0.756 V`，`V@10 ms = 0.676 V`。
- **PCB `0.5 pF` 不对称 + 最恶劣同向失配角 (`C3`)**：`VO1-/VO2- +0.5 pF`、`R6/R14 +0.1%`、`JFE2140 Δβ=+2%/ΔVTO=+2 mV`、`MMBFJ309 ΔVto=+0.2 V` 叠加下，`OUT_10M` 峰化仅 **`+0.34 dB`**，`OUT_1M` 峰化 **`-0.06 dB`**，噪声不变（`1.217–1.237 nV/√Hz`）。
- **温度角扫描（`0 / 27 / 55 °C`）**：全温区 `Vds(U2) = 1.671–1.767 V`、`Vds(JF1) = 1.728–1.777 V`、`OUT1 = +1–5 mV`、`OUT_10M` 峰化 `+0.12–0.20 dB`。

### 3.3 已拍板的设计决策（后续不要重复返工）
1. **消除 `OPA843` 低频反向串扰**：`v5` 时 `OPA843` 的 `.fib` 电流噪声经共用 `VSUM` 灌入 `OUT_100K/1M`，导致 `1 Hz` 噪声飙到 `6.3–7.6 nV/√Hz`；`v6` 起改 `B2` 为 `2×OPA1612` 级联并在 `B3` 前加 `U_BUF (OPA1612)` 缓冲隔离，彻底解决。
2. **`Rd=1.5 kΩ + VG=0.88 V`**：同时保住 `JFE2140` 与 `MMBFJ309` 管压降，解决 `ΔVto = ±1.0 V` 极端失配导致的 `PSRR-` 坍塌或 Cascode 漏穿峰化（噪声代价仅 `+0.007 nV/√Hz`）。
3. **LDO 选型**：电池供电场景**不需要 `LT3042/LT3093`**；常规低噪 LDO（如 `TPS7A47` / `ADP7183` / `TPS7A33`）+ `+7V` `22 Ω` RC/MLCC 退耦性价比更高。
4. **`OUT_10M` 不做 `+6 dB` 增益补偿**：`52.37 dB`（`415×`）已把输出底噪抬至 `-112.9 dBm/Hz`（高出常规频谱仪 `-145 ~ -160 dBm/Hz` 达 `32–47 dB`），保住 `10 MHz` 平坦度（`-0.06 dB`）与 `-3 V` 轨动态余量更划算。

---

## 4. 噪声指标横向对标与参考文档
- **等效热噪声电阻**：`1.219 nV/√Hz` ⇔ 约 **`89.7 Ω`** 电阻热噪声（低于 `100 Ω` 电阻）。
- **电流噪声 / 输入电容**：估算 `i_n ≈ 2.26 fA/√Hz`（两路 `JFE2140` 并联，未计 PCB 漏电与保护管），`C_iss ≈ 26 pF`。
- **对比商用标杆**：优于 `SRS SR560` / `AMETEK 5113`（`4 nV/√Hz`, 1 MHz）、`FEMTO DLPVA-100-F-S`（`5.5 nV/√Hz`, 100 kHz）及 `Picotest J2180A`（`~2.4 nV/√Hz`, 100 MHz）；距顶级单端 `NF SA-220F5`（`0.5 nV/√Hz`, 80 MHz）差约 `7.7 dB`。
- **常用参考**：TI `SBOA563`、`SLPS730` (`JFE2140`)、`SBOS450` (`OPA1612`)、`SBOS268` (`OPA843`)、`SLVA043`；ADI `MT-047`、`MT-048`、`AN124`、`AN83`。

---

## 5. 下一阶段交接清单（KiCad 原理图与 4 层 PCB）

### 5.1 原理图同步与 BOM 细节
- 将 `New_3Branch_100k_1M_10M.cir/.asc`（`v9`）完整同步到 `Hardware/LNA_Test/`，清理旧单电源虚地网络（`+10V/+12V/3V_BIAS/5V_BIAS`），补齐 17 个缺失封装并清零 ERC 错误。
- **过载/热插拔快速复位**：在 `Rbias_ac (1 MΩ)` 两端并联“归零按键 + `1 kΩ`”，可将 `±1 V` 过载或热插拔恢复时间从 `~9–39 s` 压到 `< 50 ms`。
- **防高 Q 反谐振选型**：`Cg_B1 / Cg_B2a / Cg_B2b / Cg_B3`（`470 µF`）选用普通铝电解/钽电容（保留真实 `~50–100 mΩ` ESR），避免超低 ESR 聚合物电容与 `100 nF` MLCC 构成 `3.12 MHz` 高 Q 振铃。
- **器件筛选**：贴片 `MMBFJ309` 建议上板前用 SOT-23 测试座筛选 `Vto / Idss` 配对；输入 `4 × 2.2 µF` `5 mm` 薄膜电容可布局在输入屏蔽盒内以压缩寄生环路与高度。

### 5.2 4 层 PCB 布局要点
- **严格对称**：严控 `VO1+/VO1-` 与 `VO2+/VO2-` 走线长度、宽度及对地参考面完全对称，目标寄生电容差 `< 0.2–0.5 pF`。
- **高频电源退耦**：`Rfilt_7V (22 Ω)` + `10 µF // 100 nF // 10 nF` 紧贴 `JFE2140` 漏极电阻摆放；`U5/U14/U_B1/U_B2/U_BUF/U_B3` 各芯片供电脚就近放低 ESL MLCC，隔离 `OPA843` 高频回流与前端敏感地。
- **输出端口与标注**：`OUT_100K/1M` 标明 `1 MΩ` 高阻输入；`OUT_10M` 经 `50 Ω` 源端匹配电阻输出并标明接 `50 Ω` 端接。

### 5.3 打板后实测清单
1. 输入端短路，分别实测三路增益曲线（`OUT_10M` 接 `50 Ω`）与输入等效底噪 `e_n(f)`，验证 `10 Hz / 100 kHz / 10 MHz` 数值与 `v9` 对齐。
2. 串联已知高阻验证电流噪声 `i_n` 与输入漏电；测试预充开关与复位按键动作。
3. 通过隔直电容 + 小电阻向 `+7V` / `-3V` 注入扫频纹波，实测 `PSRR(f)` 并与仿真曲线对比。
