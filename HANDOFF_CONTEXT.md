# JFE2140 超低噪声前置放大器 — 跨电脑/跨智能体交接文档（`v14` 封板基线）

> **更新日期**：2026-12-25
> **当前分支 / 里程碑**：`main` 已演进至 **`v14` 封板基线（含单管 `BC847` 尾流环方案 A 加固）**（历史基线 `b606650` 为 `v13-r3`、`d8af4bd` 为 `sim-v13-signoff`）。
> **重大状态变更（`v13-r3 → v14`）**：
> - ✅ **输入端全面升级（`5×470 nF 50 V 1206 C0G + 1 MΩ MELF + onsemi S1M`）**：彻底消灭 `CL23B`（PET）介质吸收回弹与高温漏电饱和；全频段底噪优于 `v13-r3`（`DS KF=2.6e-18`：`10 Hz = 2.703`、`100 kHz = 1.285 nV/√Hz`，`RMS 10 Hz–100 kHz = 0.406 µVrms`）；`|Z_in| @ 10 Hz = 905.0 kΩ`（`4.2×` 提升）；`+12 V` 浪涌能量降 **`2.3×`**（`0.085 mJ`、`2.31 A`）。
> - ✅ **全自动毫秒级过载恢复闭环落地**：`Csum1/2` 减至 `10 µF BP`；新增 `STM32G071` 内置 `COMP1/COMP2` 窗口检测（`PB2`）+ **`2× SUPSiC GAQY221S`（`SOP-4` PhotoMOS，`R110/R420 = 100 Ω`，`PB4/PB5` 经 `R606/R607 300 Ω` 直驱）**；删除 `U604 (116B)`、`C609`、`C610` 及面板按键 `SW101`、`R104`（手动归零改由固件复用 `SW601` 脉冲触发）。`OUT_10M` 过载恢复从 `5.42 s` 缩至 **`2.1–15.2 ms`**（最高 **`530×`**）。
> - ✅ **尾电流源单管化与全工艺角加固（方案 A）**：`Q204/Q304` 由难布线的 `BCM847BS (SOT-363)` 换为单管 **`BC847C (SOT-23)`**（`BC847B/C` 通用），并在 `U201B/U301B` 尾流伺服环补 **`R213/R313 (1 kΩ 0603)` + `C213/C313 (47 pF C0G 0402)`** 局部高频反馈；修复 `Simulation/models/BC847.txt` 子电路引脚映射与 `BC847.asy`；全工艺角（`-20~+85 °C`、`BF=110~800`、`RB≤300 Ω`、`TF≤1.5 ns`、`C_em≤10 pF`）下 `U1 PM ≥ 80.45°`，`-6V_FE` `10 MHz` PSRR 提升至 **`98.6 dB`**。
> - ✅ **仿真 ↔ KiCad 10 原理图全绿签核**：`.cir ↔ .asc` 在 `1 Hz – 100 MHz` 801 点精确等价（`max |ΔdB| = 5.758e-13 dB`）；`Hardware/LNA_v13/` 7 张分层图纸 **`kicad_sch_erc` `0` error**（228 器件）。
> - ➡️ **当前所处阶段**：**用户正在手动进行 4 层 PCB Layout**（切勿擅自覆盖 `LNA_v13.kicad_pcb`；在 Eeschema 重载图纸后，于 PCBnew 按 `F8` 即可将 `Q204/Q304` 原位换为 `SOT-23` 并导入 `R213/R313`、`C213/C313`）。
> **首选入口**：先读本文件，再读 [V14_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V14_Freeze_Report.md)。

---

## 0. 快速恢复指南

- **唯一活 KiCad 工程**：`Hardware/LNA_v13/`（`rev v14`，7 张分层图纸，**ERC `0` error / `0` warning**）。旧版 `LNA`/`LNA_Test` 已归档至 `Hardware/archive/`（v10 之前拓扑，**勿用**）。
- **唯一共享模型库**：`<仓库根>\Simulation\models`（LTspice GUI `Settings → Search Paths` 同时填 Symbol 与 Library 搜索路径）。
- **批处理命令**：无头运行务必加 `-b`（`-ascii` 输出可解析 raw）。
- **文件编码（易错）**：LTspice `.cir` = **UTF-8**（保留 `X§`）；LTspice `.asc` = **UTF-16-LE 无 BOM**、单位写 ASCII `u`；**KiCad `.kicad_sch`/`.kicad_pcb` = UTF-8**；LTspice 24 导出的 `.net` 为 **UTF-8**（含 `µ`，解析须按 UTF-8 读取并替换 `µ → u`）。
- **关键标签**：`sim-v13-signoff`（`d8af4bd`）、`sim-v12-signoff`、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
- **`.gitignore`**：忽略 `*.raw/*.op.raw/*.log/*.plt/*.db/*.net/__pycache__/*.pyc/.history/` 及 **`.claude/`**（探针 scratch 工作区）。

---

## 1. 仓库核心文件索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档（`v14` 封板基线） |
| `Hardware/LNA_v13/` | **唯一活 KiCad 10 工程**（`rev v14`：`C102–C106` `5×470nF C0G`、`R105=1M`、`Q204/Q304=BC847C SOT-23`、`R213/R313=1K 0402`、`C213/C313=47pF C0G 0402`、`C207/C307=22uF 10V Tant 3216-18`、47R+20C 已缩 `0402`、`C401/403=10uF BP`、`K103/K401=GAQY221S`；ERC `0` error，226 器件） |
| `Hardware/LNA_v13/libs/project/lna_v13_parts.kicad_sym` | 项目自定义符号库（已含 `GAQY221S`、`Omron_G6KU-2` 等） |
| `Hardware/archive/LNA_pre_v10/`、`LNA_Test_pre_v10/` | 归档旧版（v10 前拓扑，勿用） |
| `Simulation/models/` | 唯一共享模型库（`BAV199/BC847(已修子电路引脚)/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v14` 终版仿真图形与主网表**（`.asc ↔ .cir` `1 Hz – 100 MHz` 801 点 `max \|ΔdB\| = 5.758e-13 dB`） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | 具名节点偏置文件（加速 `.op` 收敛） |
| `Simulation/No_Virtual_GND/docs/V14_Freeze_Report.md` | **`v14` 封板报告（首选入口：全量签核指标、BOM 变更、KiCad 签核、Layout 铁律）** |
| `Simulation/No_Virtual_GND/tests/signoff_v14/verify_v14.py` | **`v14` 终版一键可复现校验脚本**（自动定位 LTspice，零污染） |
| `Simulation/No_Virtual_GND/tests/bjt_corner_v14/` | **`v14` 单管 `BC847` 全工艺角验证脚本与报告**（`run_bjt_corner_v14.py` + `BJT_CORNER_V14_RESULTS.md`） |
| `Simulation/No_Virtual_GND/docs/V14_Layout_Passives_And_TailServo_Notes.md` | **`v14` 尾流环方案 A 详析 + 全板阻容 `0402` 瘦身与 `VG` 贴片钽电容记录**（47 颗 `0603` 电阻 + 20 颗电容已缩 `0402`，`C207/C307` 已换 `22 µF 10 V` `3216` 钽电容） |
| `Simulation/No_Virtual_GND/docs/V13_R3_Final_Freeze_Report.md` | `v13-r3` 历史封板报告（`D402` + BOM 瘦身 + 精简纠偏） |
| `Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md` | `v13` 原始 5 P0 + 2 P1 加固报告 |

---

## 2. `v14` 定版架构与核心实测指标

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 4 颗独立 LDO + 对称阻尼磁珠）
- **前端 `±6.0 V` + 后级 `±5.0 V`**：`TPS7A49/TPS7A30`（或 `TPS7A47/TPS7A33`），4 轨磁珠统一 **`BLM18PG601SN1D`**，出口 **`2× 0805 10 µF 25 V X7R` + `1× 0603 0.47 Ω` 串联阻尼（`R512–R515`）** 接地，并联 **`100 nF // 10 nF` C0G 直接接地**。
  - 四轨传递峰化 `≤ 0.000 dB`；`10 MHz` PSRR = **`94.8 / 98.6 / 108.7 / 111.0 dB`**；`100 kHz–1 MHz` = `81.6–95.8 dB`。
- **`6V_JFET`**：`+6V_FE_FILT` 经 `15 Ω` + `2× 10 µF 25 V X7R // 100 nF // 10 nF` 至 `5.86034 V`。
- **接地与充电边界**：**MCU + 模拟中点 GND + 金属屏蔽机壳在输入 SMA/BNC 外壳单点共地**；采用可拆卸外置双 2S 平衡充电（严禁非隔离板载 4S USB 充电地直连 GND）；测量期 `STM32G071` 进 `STOP`（`< 10 µA`）。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + BC847C + OPA1612`）
- `Rd = 1.3 kΩ`（0.1% 薄膜/MELF），尾电流管 **`Q204/Q304 = BC847C`（`SOT-23` 单管，`BC847B/C` 通用）** + `R9/R19 = 1.15 kΩ` + 尾流环局部高频反馈 **`R213/R313 = 1 kΩ (0603)` + `C213/C313 = 47 pF C0G (0402)`**（`-20~+85 °C` 最坏 BJT 角 + `10 pF` 寄生下 `U1 PM ≥ 80.45°`）；`N_TB` 旁路 `0805 10 µF 25 V X7R`；**`VG` 旁路 `C207–208 / C307–308` 保留钽电容**；**`C206/C306`（`10 nF C0G` 接 `-6V_FE_FILT`）严禁改动**。
- `C2/C14 = 3.9 pF`、`C55/C56 = 10 pF` 出厂；**SHG 极端批次兜底**：若首板 `100 µV` 阶跃过冲 `> 15%`，按批次选贴 **`C55/C56 = 22 pF` (0402 C0G)**（实测 `SHG 0 °C U5 PM = 45.49°`）。

### 2.3 输入保护、自动快放与三路后级（`v14` 终版参数）
- **输入与自动快放**：
  - `R101 = 2.2 Ω`（1206 抗浪涌）+ `R103 = 100 Ω // K101`（预充/运行）+ **`C102–C106 = 5× 470 nF 50 V 1206 C0G`**（总 `2.35 µF`）+ **`R105 = 1 MΩ MELF`** + 反并联 **onsemi `S1M`**（`I_R ≤ 1 µA`）+ `K102`（常开硬件互锁）+ `4.7 Ω` + `BAV199`。
  - **过载检测**：`OUT1 → R421 (330 kΩ)` 与 `3.3 V → R604 (78.7 kΩ)`、`R605 (33 kΩ) → GND`、`C608 (47 nF)` 至 `STM32G071 PB2`（`COMP1/COMP2` 窗口比较，静态 `0.9108 V`，`|OUT1| > 4.5 V` 触发唤醒）。
  - **双路 `GAQY221S` 快放**：`VIN_AC → R110 (100 Ω) → K103 (GAQY221S) → GND`、`VSUM → R420 (100 Ω) → K401 (GAQY221S) → GND`，由 `PB4/PB5` 经 `R606/R607 (300 Ω)` 直驱 `40–50 ms`（`~7 mA`）；手动强制归零复用 `SW601 (MODE_BTN)`。
- **合路与三路后级**：
  - `Csum1/2 (C401/C403)` = **`10 µF BP`** + `100 nF C0G`；
  - `OUT_100K`：`69.995 dB` / **`3.78 Hz – 102.3 kHz`**（`Cg = 2×220 µF BP + 100 nF`，`10 Hz = -0.559 dB`）；
  - `OUT_1M`：`69.974 dB` / **`11.18 Hz – 0.9827 MHz`**（每级 `Cg = 1×220 µF BP + 100 nF`，`100 Hz = -0.044 dB`）；
  - `OUT_10M`（`50 Ω`）：`52.334 dB` / **`1.579 kHz – 11.9063 MHz`**（`Cg = 2×470 nF 1206 C0G`，`10 kHz = -0.075 dB`，`10 MHz = -1.324 dB`）；
  - **`OPA843` 双重钳位**：`R_in_b3 = 220 Ω` + 对地 `D401 (BAV99)` + 跨输入 `D402 (BAV99)`，`-20 °C` 极性翻转 `|V_id| = 0.6926 V`（裕量 **`+507.4 mV`**）。
- **稳定性（7 环 Tian, `Rs=0`）**：`U5 = 49.11°`、`U1 = 83.17°`（最坏慢角 `-20 °C + 10 pF` = `80.45°`）、**`U_BUF = 45.70°`**、`U_B1 = 69.10°`、`U_B2a = 71.92°`、`U_B2b = 71.61°`、`U_B3 = 74.78°`。
- **噪声（`DS KF=2.6e-18`, `Rs=0`）**：`27 °C`: `1 Hz = 12.38`、`10 Hz = 2.703`、`100 Hz = 1.462`、`1 kHz = 1.302`、`100 kHz = 1.285`、`10 MHz = 1.302 nV/√Hz`，`RMS (10 Hz–100 kHz) = 0.406 µVrms`；`55 °C` 高温 `S1M` 角（`r₀=500 kΩ`）：`10 Hz = 2.972`，`RMS = 0.407 µVrms`。
- **闭环自动恢复（`GAQY221S`, `40 ms` 脉冲）**：
  - `+1 V / 2 ms`：`OUT_100K = 128.9 / 322.2 ms`、`OUT_1M = 100.3 / 166.4 ms`、**`OUT_10M = 2.1 / 3.7 ms`**；
  - `+12 V` 热插拔：`OUT_100K = 38.6 / 287.3 ms`、`OUT_1M = 101.0 / 174.3 ms`、**`OUT_10M = 5.9 / 15.2 ms`**（`I_k103 ≤ 4.95 mA`）。
- **`+12 V` 热插拔浪涌**：`I_pk = 2.31 A`（`1.15 A`/触点）、`P_pk(R101) = 11.7 W`、`E(R101) = 0.085 mJ`、`max V(VIN_INT) = 0.890 V`。

---

## 3. PCB 手工布局与首板必测红线（`v14` 直接执行）

- **布局铁律**：
  1. **`C102–C106`（`5× 1206 C0G`）防弯裂**：远离 SMA 拧紧扭矩区与机壳固定孔，长轴垂直弯矩方向；额定安全输入 `≤ 12 V`（`24 V` 偶发，严禁 `48 V`）。
  2. **`onsemi S1M` 冷区布置**：`D101/D102` 远离四颗 LDO 热源（控温 `< 45 °C`），保 `1 MΩ` 输入端极低漏电。
  3. **`VIN_AC / VIN_INT` 洁净区**：全程 GND Guard Ring 包围，**焊后彻底洗板除助焊剂**。
  4. **`GAQY221S` 串联顺序**：严格按 **`VIN_AC → R110 (100 Ω) → K103`** 与 **`VSUM → R420 (100 Ω) → K401`** 布线，把 `6 pF` 关断电容隔在 `100 Ω` 之后；`K103` 与 `K401` 物理分离，数字线 `K103_LED/K401_LED` 远离模拟前级。
  5. **`U_B1` 与 `U_BUF` 禁共封装**（已分拆至 `U401/U403`）；**`BUF_OUT → R416 → U404 (OPA843)` `< 5 mm` 且 `In1.Cu` 挖空**（保 `U_BUF PM = 45.70°`），`D401/D402` 紧贴 `U404` Pin 2/3。
  6. **`VO1±/VO2±` 远离 `OUT1/OUT2` 且底层挖空**；`OUT_10M` 丝印标注含直流偏置（接无隔直频谱仪须外接 50 Ω DC Block）。
  7. **阻容 `0402` 瘦身与 `VG` 钽电容（已同步原理图）**：详见 [V14_Layout_Passives_And_TailServo_Notes.md](Simulation/No_Virtual_GND/docs/V14_Layout_Passives_And_TailServo_Notes.md)——47 颗电阻（Zone B 14 颗推荐采购 `0402` 薄膜，`R210/310` 保留 `0603`，16 颗 `MELF` 与 12 颗高功率/脉冲 `0603` 不动）+ 20 颗电容（含 17 颗电源/数字 `100 nF 25V X7R`、`C201/301`、`C608`）已批量改为 `0402`；`VG` 旁路已合并为每路 1 颗 `C207/C307`（`22 µF 10 V` 贴片钽电容 `CP_EIA-3216-18_Kemet-A`，Pin 1 `+` 接 `VG`、Pin 2 `-` 接 `GND`）。
- **首板必测**：真实 `HD2/HD3`；`1–10 Hz` 实板噪底与热电势漂移；`100 µV` 阶跃过冲（`> 15%` 换 `C55/C56 = 22 pF`）；`COMP1/2 + GAQY221S` 实板触发阈值与防抖时序；低温 `|V_id(OPA843)|`。

---

## 4. 项目进度

| 阶段 | 状态 | 说明 |
| :--- | :---: | :--- |
| 仿真 `v1 → v13-r3`（含 Blocker 闭环 + BOM/精简裁决） | ✅ 已封版 | 历史提交 `b606650` |
| **`v14` 升级（`5×470nF C0G + 1M + GAQY221S` + 单管 `BC847` 方案 A）仿真签核** | ✅ 已完成 | [V14_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V14_Freeze_Report.md) + [verify_v14.py](Simulation/No_Virtual_GND/tests/signoff_v14/verify_v14.py) + [BJT_CORNER_V14_RESULTS.md](Simulation/No_Virtual_GND/tests/bjt_corner_v14/BJT_CORNER_V14_RESULTS.md) |
| **`Hardware/LNA_v13/` 原理图 `v14` 同步与 ERC 签核** | ✅ 已完成 | 7 张图纸，**ERC `0` error**，228 器件（含 `Q204/Q304=BC847C`、`R213/R313`、`C213/C313`） |
| **4 层 PCB 手工布局布线 → DRC → 打样首测** | 🔄 **进行中** | **用户手工布板中**（切勿用自动布线器或覆盖 `.kicad_pcb`；在 PCBnew 按 `F8` 更新网表即可） |
| `STM32G071` 固件（`STOP` 休眠 + `COMP1/2` 唤醒 + `GAQY221S` `40–50 ms` 脉冲 + `SW601` 复位） | ⏳ 待开发 | 待首板打样后联调 |

---

## 5. 已知陷阱与复现口径（操作级，写探针必读）

1. **Rs 口径混用**：AC 签核 `rs=50`，Tian 签核 `rs=0`。
2. **LTspice 24 `.net` UTF-8 坑**：LTspice 24 导出的 `.net` 含 UTF-8 字符 `µ`（`\xc2\xb5`），按 `latin-1` 读取会变成 `Âµ` 导致法拉级解析错误，必须按 `utf-8` 读取并替换 `µ → u`；且等价性测试保留 `.loadbias` 防止 Gmin stepping 落入异构工作点。
3. **KF 口径差异**：出厂 `jfex140.lib` 为 `KF=0.04e-18`；数据手册校准 `1/10 Hz` 头条噪声用 `KF=2.6e-18`，两者不可混比。
4. **通带参考**：`OUT_10M`（`f_lo = 1.58 kHz`）必须用 **`1 MHz`** 通带参考，严禁用 `1 kHz` 参考。
5. **abs-max 必须全温度扫描**：凡余量 `< 100 mV` 的额定值，至少扫 `27 / 0 / -20 °C`。
6. **LTspice 24 `.four` 崩溃坑**：含非线性钳位大网表慎用 `.four`，推荐 `.options plotwinsize=0` 后用 Python 整周期 DFT。

---

## 6. 操作约束（机器可读，智能体必守）

```
PRINCIPLE: 探针/预研默认只读，不擅自改主网表 New_3Branch_100k_1M_10M.cir、模型库 Simulation/models/ 或 Hardware/LNA_v13/；
           正式合入改动须先验证并获用户批准，合入 KiCad 后必须通过 kicad_sch_erc (0 error) 与网表复核。
PCB_RULE:  严禁对超低噪声模拟 LNA 使用自动布线器；严禁未经用户明确要求覆盖 Hardware/LNA_v13/LNA_v13.kicad_pcb。
PROBE:     探针网表与临时产物落 .claude/scratch/（已 gitignore）；收编进 tests/ 的脚本须用仓库相对路径且无 unlink/rmtree。
FORBIDDEN: C206/C306（10nF C0G，U1/U15 环 PM 关键件）绝不动。
           C207/C208/C307/C308（VG 旁路钽）保留钽或换薄膜/C0G，不换 X7R（压电微音风险）。
           D401/D402（OPA843 对地+跨输入 BAV99）与 R512-R515（0.47R X7R 阻尼电阻）绝不可删。
           所有保留电解电容的支路（Csum/OUT_100K/OUT_1M）旁路 100nF 及电源去耦 100nF 绝不可删。
ARCHIVE:   Hardware/LNA_v13/ 是唯一活工程；Hardware/archive/ 是 v10 前旧版，勿用勿改。
```
