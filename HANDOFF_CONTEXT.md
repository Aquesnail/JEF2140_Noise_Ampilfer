# JFE2140 超低噪声前置放大器 — 跨电脑/跨智能体交接文档（`v13` 终版基线 `v13-r3`）

> **更新日期**：2026-12-25
> **当前分支 / 里程碑**：`main` 本地已封定 **`v13` 终版基线（`v13-r3`）**；历史标签 `sim-v13-signoff` 仍锚定原始封版 `d8af4bd`。
> **重大状态变更（相对旧版 HANDOFF）**：
> - ✅ **原 🔴 阻塞项已彻底闭环并合入原理图与主网表**：跨 `OPA843` 输入端反并联 `BAV99`（`D402` / `D_clp, D_cln`）已落地，`-20 °C` 极性翻转 `|V_id| = 0.745 V`（距 `±1.2 V` 裕量 **`+455 mV`**）。
> - ✅ **BOM 瘦身 + 精简复核裁决已全绿验通并同步至 `Hardware/LNA_v13/`（ERC 0 error）与主网表**：钽电容 `32 → 4` 颗（仅留 `VG` 旁路），直插 BP 电解 `14 → 6` 颗（消灭全部无料号 `100 µF BP`），删输入 `C104/C105` 消除 `7.82 MHz` 反谐振，`OUT_10M` 换 `2×470 nF C0G` 带宽反升至 **`11.952 MHz`**，板-仿不一致项（磁珠 `BLM18PG601SN1D`、`C102/C103` 5 mm `CL23B` 封装与 `LCSC=C5372007`）全部闭合。
> - ➡️ **下一版本（`v14`）明确目标**：**过载恢复专项优化**（见第 4 节与 [V13_R3_Final_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_R3_Final_Freeze_Report.md) 第五节）。
> **首选入口**：先读本文件（尤其第 5–8 节操作陷阱与红线），再读 [V13_R3_Final_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_R3_Final_Freeze_Report.md)。

---

## 0. 快速恢复指南

- **唯一活 KiCad 工程**：`Hardware/LNA_v13/`（rev **`v13-r3`**，7 张分层图纸，**ERC 0 error**）。旧版 `LNA`/`LNA_Test` 已归档至 `Hardware/archive/`（v10 之前拓扑，**勿用**）。
- **唯一共享模型库**：`<仓库根>\Simulation\models`（LTspice GUI `Settings → Search Paths` 同时填 Symbol 与 Library 搜索路径）。
- **批处理命令**：无头运行务必加 `-b`（`-ascii` 输出可解析 raw）。
- **文件编码（易错）**：LTspice `.cir` = **UTF-8**（保留 `X§`）；LTspice `.asc` = **UTF-16-LE 无 BOM**、单位写 ASCII `u`；**KiCad `.kicad_sch`/`.kicad_pcb` = UTF-8**。
- **关键标签**：`sim-v13-signoff`（原始 v13 封版 `d8af4bd`）、`sim-v12-signoff`、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
- **`.gitignore`**：忽略 `*.raw/*.op.raw/*.log/*.plt/*.db/*.net/__pycache__/*.pyc/.history/` 及 **`.claude/`**（探针 scratch 工作区）。

---

## 1. 仓库核心文件索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档（`v13-r3` 终版 + `v14` 路线图） |
| `Hardware/LNA_v13/` | **唯一活 KiCad 10 工程**（`rev v13-r3`，已合入 `D402`、P0/P1、删 `C104/C105`、`Cg=440u/220u/2x470nF`、`FB=BLM18PG601SN1D`、`C102/C103` 5mm `C5372007`；ERC `0` error） |
| `Hardware/archive/LNA_pre_v10/`、`LNA_Test_pre_v10/` | 归档旧版（v10 前拓扑，勿用） |
| `Simulation/models/` | 唯一共享模型库（`BAV199/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v13-r3` 终版仿真图形与主网表**（`.asc` ↔ `.cir` 已在 `1 Hz – 100 MHz` 801 点全频段验证完全等价，`max \|ΔdB\| ≤ 6.1e-13 dB`，并与 `Hardware/LNA_v13/` 对齐） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | `v13` 具名节点偏置文件 |
| `Simulation/No_Virtual_GND/docs/V13_R3_Final_Freeze_Report.md` | **`v13` 终版封板报告（首选入口：全量复测 + 精简纠偏 + KiCad/BOM 签核 + `v14` 路线图）** |
| `Simulation/No_Virtual_GND/tests/combo_v13r3/verify_v13r3.py` | **`v13-r3` 终版可复现校验脚本**（跨电脑自动定位 LTspice，零污染） |
| `Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md` | `v13` 原始加固与封版报告（5 P0 + 2 P1） |
| `Simulation/No_Virtual_GND/docs/V13_ColdTemp_AbsMax_Hazard.md` | OPA843 低温 `\|V_id\|` 隐患分析与跨输入 `BAV99` 机理（**已在 `v13-r3` 解决**） |
| `Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md` | SHG `C55=22p` 兜底闭环 + BOM 瘦身 P0/P1 原始对照 |
| `Simulation/No_Virtual_GND/docs/V13_Simplification_Review.md` | 反向精简初审（**须对照 `V13_R3_Final_Freeze_Report.md` 第二节纠偏阅读**） |
| `Simulation/No_Virtual_GND/tests/{signoff_v13,p1_envelope_v13,shg_c55_v13,bom_slim_v13,p3_fix_v13,simplify_v13}/` | `v13` 全周期可复现验证脚本与数据归档 |

---

## 2. `v13-r3` 定版架构与核心实测指标

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 4 颗独立 LDO + 对称阻尼磁珠）
- **前端 `±6.0 V` + 后级 `±5.0 V`**：`TPS7A49/TPS7A30`（或 `TPS7A47/TPS7A33`），4 轨磁珠统一 **`BLM18PG601SN1D`**，出口采用 **`2× 0805 10 µF 25 V X7R` + `1× 0603 0.47 Ω` 串联阻尼（`R512–R515`）** 接地，并联 **`100 nF // 10 nF` C0G 直接接地**。
  - 四轨传递峰化 `≤ 0.000 dB`；`10 MHz` PSRR = **`94.8 / 96.8 / 108.7 / 111.0 dB`**；`100 kHz–1 MHz` = `81.6–95.8 dB`。
- **`6V_JFET`**：`+6V_FE_FILT` 经 `15 Ω` + `2× 10 µF 25 V X7R // 100 nF // 10 nF` 至 `5.86029 V`。
- **接地与充电边界（已定案）**：**MCU + 模拟中点 GND + 金属屏蔽机壳在输入 SMA/BNC 外壳单点共地**；**严禁非隔离板载 4S USB 充电器地直连 GND/机壳**，采用可拆卸外置双 2S 平衡充电；测量期 `STM32G071` 进 `STOP`（`< 10 µA`）。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
- `Rd = 1.3 kΩ`（0.1% 薄膜/MELF），尾电流 `R9/R19 = 1.15 kΩ`，`N_TB` 旁路 `C203–205 / C303–305` 已换 `0805 10 µF 25 V X7R`；**`VG` 旁路 `C207–208 / C307–308` 保留钽电容**；**`C206/C306`（`10 nF C0G` 接 `-6V_FE_FILT`）严禁改动**。
- `C2/C14 = 3.9 pF`、`C55/C56 = 10 pF` 出厂；**SHG 极端批次兜底**：若首板 `100 µV` 阶跃过冲 `> 15%`，按批次选贴 **`C55/C56 = 22 pF` (0402 C0G)**（实测 `SHG 0 °C U5 PM: 37.11° → 45.93°`）。

### 2.3 输入保护与三路后级（`v13-r3` 终版参数）
- **输入网络**：`R_lim_in = 2.2 Ω (1206 抗浪涌)` + `R103 = 100 Ω // K101`（预充/运行）+ **`2×2.2 µF 63 V CL23B`（5 mm 脚距，`LCSC=C5372007`；已删 `C104/C105` 消 `7.82 MHz` 反谐振）** + `Rbias_ac = 220 kΩ` + 反并联 `S1M` + `SW101 (RESET_1K)` + `K102 (常开硬件互锁)` + `4.7 Ω` + `BAV199`。
- **合路与三路后级**：
  - `Csum1/2 (C401/C403)` = **`47 µF BP`** + `100 nF C0G`；
  - `OUT_100K`：`70.00 dB` / **`3.64 Hz – 102 kHz`**（`Cg = 2×220 µF BP + 100 nF`，`10 Hz = -0.535 dB`）；
  - `OUT_1M`：`69.97 dB` / **`11.14 Hz – 0.983 MHz`**（每级 `Cg = 1×220 µF BP + 100 nF`，`100 Hz = -0.044 dB`，`1 kHz = 0.000 dB`）；
  - `OUT_10M`（`50 Ω` 端接）：`52.33 dB` / **`1.58 kHz – 11.952 MHz`**（`Cg = 2×470 nF 1206 C0G`，`10–100 kHz` 拼接区 `< 0.08 dB` 平坦，`err@10M = -1.289 dB`）；
  - **`OPA843` 双重钳位**：`R_in_b3 = 220 Ω` + 对地 `D401 (BAV99)` + **跨输入 `D402 (BAV99)`**（Pin 1+2 短接 `B3_FB`，Pin 3 接 `B3_INP`），`-20 °C` 极性翻转 `|V_id| = 0.745 V`（裕量 `+455 mV`）。
- **稳定性（7 环 Tian, `Rs=0`）**：`U5 = 49.34°`、`U1 = 87.53°`、**`U_BUF = 44.96°`（最低，布局严守 `BUF_OUT → OPA843 < 5 mm`）**、`U_B1 = 68.57°`、`U_B2a = 71.33°`、`U_B2b = 71.60°`、`U_B3 = 74.77°`。
- **过载恢复（`+1 V/2 ms`）**：`OUT_100K = 7.15 / 9.77 s`、`OUT_1M = 5.86 / 8.44 s`、`OUT_10M = 5.42 / 8.07 s`（`t_100mV / t_10mV`）。

---

## 3. PCB 布局与首板必测红线（`v13-r3` 进板直接执行）

- **布局铁律**：
  1. `U_B1` 与 `U_BUF` 严禁共用同一颗双运放 `OPA1612`（当前原理图已分拆至 `U401`/`U403`）；
  2. **`BUF_OUT → R416 → U404 (OPA843)` 走线 `< 5 mm` 且底层挖空**，`D401/D402` 紧贴 `U404` Pin 2/3（保 `U_BUF PM = 44.96°`）；
  3. `VO1±/VO2±` 远离 `OUT1/OUT2` 且底层挖空（每减少 `3 pF` 漏极对地寄生可赚 `+2.5°` `U5 PM`，正反馈耦合 `< 0.2 pF`）；
  4. `VIN_AC/VIN_INT` 加 GND Guard Ring，焊后彻底洗板；`OUT_10M` 丝印标注含直流偏置（接无隔直频谱仪须外接 50 Ω DC Block）。
- **首板必测**：真实 `HD2/HD3`（宏模型 THD 不可信）；`1–10 Hz` 实板噪底与热电势漂移；`100 µV` 阶跃过冲（`> 15%` 即换 `C55/C56 = 22 pF`）；低温 `|V_id(OPA843)|` 实测；`CL23B` 介质吸收拖尾。

---

## 4. 项目进度与 `v14` 下一步计划

| 阶段 | 状态 | 说明 |
| :--- | :---: | :--- |
| 仿真 `v1 → v13-r3`（含 Blocker 闭环 + BOM/精简裁决） | ✅ 已封版 | `New_3Branch_100k_1M_10M.cir` + [V13_R3_Final_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_R3_Final_Freeze_Report.md) |
| `Hardware/LNA_v13/` 原理图同步与 ERC 校验 | ✅ 已完成 | `rev v13-r3`，ERC `0` error，213 器件（4 钽 + 6 直插 BP） |
| **`v14` 过载恢复专项优化** | ⏭️ **下一阶段** | 见下表（已有前期预研仿真基线） |
| 4 层 PCB 布局布线 → DRC → 打样首测 | ⏳ 待启动 | 可基于 `v13-r3` 直接进板，或在 `v14` 过载恢复定案后进板 |

### `v14` 过载恢复优化预研基线（`+1 V/2 ms`，已预跑 LTspice）
1. **无痛方案（`Csum1/2` `47 µF → 10 µF` BP/薄膜，`Rbias = 220 kΩ` 不动）**：`OUT_100K` `4.42 / 6.60 s`、`OUT_1M` `3.03 / 5.21 s`、`OUT_10M` `2.77 / 4.95 s`，`10 Hz` 噪底几乎零增（`+0.3%`），`-20 °C` 3C `|V_id|` 反降至 `0.693 V`。
2. **自然快恢复方案（叠加 `Rbias_ac` `220 kΩ → 100 kΩ`）**：`OUT_100K` `3.02 / 4.03 s`、`OUT_1M` `1.64 / 2.64 s`、`OUT_10M` `1.80 / 2.82 s`（代价：`|Z_in| = 100 kΩ`，`10 Hz` 噪底在 `DS KF=2.6e-18` 下约 `+7%`，`100 Hz` 以上无感）。
3. **瞬时复位（`< 100 ms`、零噪底代价）**：① `SW101` 换 DPST 双刀按键同步放空 `VIN_AC`（`1 kΩ`）+ `VSUM`（`100 Ω`）；② 进阶自动版：窗口比较器监测 `|OUT1| > 4.5 V` → 低漏电干簧/光电继电器闭合 `R104` `50 ms`（禁用 CMOS 模拟开关）。

---

## 5. 已知陷阱与复现口径（操作级，写探针必读）

1. **Rs 口径混用**：原 `run_signoff_v13.py` AC 列 `rs=50`，Tian 列默认 `rs=0`（SHG 37.11°@Rs0 vs 36.01°@Rs50；NOM 49.34°@Rs0 vs 48.87°@Rs50）。
2. **`.asc` 已同步 `v13-r3`**：`1 Hz – 100 MHz` 801 点全频段与 `.cir` 一致（`max |ΔdB| ≤ 6.1e-13 dB`），LTspice GUI 打开即可直接运行。
3. **KF 口径差异**：出厂 `jfex140.lib` 为 `KF=0.04e-18`；数据手册校准 `1/10 Hz` 头条噪声用 `KF=2.6e-18`，两者不可混比。
4. **三个网表变换暗坑**：Tian 须改运放输出引脚名 `*_DRV`；`Rs>0` 须将 `R_lim_in` 上端改接 `VIN_SRC`；`f_hi` 取通带参考以上**第一个**下穿 `-3 dB` 点。
5. **恢复测试口径**：激励 `PULSE(0 1 2m 10u 10u 2m 100)` + `.tran 0 15 0 1m`，须从末尾**反向**扫描找最后超阈时刻。
6. **通带参考**：`OUT_10M`（`f_lo = 1.58 kHz`）必须用 **`1 MHz`** 通带参考，严禁用 `1 kHz` 参考（否则滚降区伪影导致 `pkMid` 虚高）。
7. **abs-max 必须全温度扫描**：凡余量 `< 100 mV` 的额定值，至少扫 `27 / 0 / -20 °C`；`s.build` 默认 `shg=True`，跑 NOM 务必显式传 `shg=False`。
8. **LTspice 24 `.four` 崩溃坑**：在含非线性钳位的大网表上直接加 `.four` 可能触发 Windows `0xC0000409`；推荐 `.options plotwinsize=0` 导出 `.tran` 后用 Python 精确整周期 DFT 算 THD。

---

## 6. 带星号的数字（可信度标注）

| 数字 | 说明 |
| :--- | :--- |
| `THD < 0.03%`（宏模型） | OPA843/OPA161x 宏模型不预测真实谐波失真，仅证明 `D402` 在 `3.5 mVpk` 满量程完全截止（`max\|V_id\| = 1.47 mV`）；真实 HD2/HD3 须首板实测。 |
| `U_BUF PM = 44.96°` | 全板最低裕度，布局必须严守 `BUF_OUT → OPA843 < 5 mm`。 |
| `U_B3 Tian` 自检差 `-2.7~-3.2 dB` | 既有探针特性（不随本次改动变化），实测 `100 µV` 阶跃 `OS = 7.13%` 证实闭环高度阻尼。 |
| 低频噪声 `1/10 Hz` | 主网表直接跑出厂库为 `KF=0.04e-18` 乐观口径；头条口径需 `KF=2.6e-18`。 |

---

## 7. 板-仿一致性状态（`v13-r3` 已全部闭合）

| 项 | 原状态（`v13-r2`） | 现状态（`v13-r3`） |
| :--- | :--- | :--- |
| `OPA843` 低温 `\|V_id\|` Blocker | ❌ `< 20 °C` 超 `±1.2 V` | ✅ 已合入 `D402`（跨输入 `BAV99`），`-20 °C` 裕量 `+455 mV` |
| 磁珠 `FB501–504` | ⚠️ 板 `AG` vs 仿 `PG` | ✅ 统一为 `BLM18PG601SN1D`（`0603`） |
| `C102/C103` 封装矛盾 | ⚠️ 值 `CL23B` vs 封装 `P7.5 FKP3` | ✅ 对齐 `C_Rect_L7.2mm_W6.0mm_P5.00mm` + `LCSC=C5372007` |
| `100 µF BP` 缺料号 | ⚠️ `C408/414/418/424` 无料号 | ✅ 随 `Cg` 精简全部删除（0 颗） |
| `C5/C6/C12/C13` 3 pF 寄生占位 | 🔍 待查是否误贴 | ✅ 网表实查确认原理图未贴实物 |
| `R103` (`R_pre = 100 Ω`) | 🔍 精简审查误标脚手架 | ✅ 网表实查为 `K101` 真实预充电阻，已保留 |

---

## 8. 操作约束（机器可读，智能体必守）

```
PRINCIPLE: 探针/预研默认只读，不擅自改主网表 New_3Branch_100k_1M_10M.cir、模型库 Simulation/models/ 或 Hardware/LNA_v13/；
           正式合入改动须先验证并获用户批准，合入 KiCad 后必须通过 kicad_sch_erc (0 error) 与网表复核。
PROBE:     探针网表与临时产物落 .claude/scratch/（已 gitignore）；收编进 tests/ 的脚本须用仓库相对路径且无 unlink/rmtree。
FORBIDDEN: C206/C306（10nF C0G，U1/U15 环 PM 关键件）绝不动。
           C207/C208/C307/C308（VG 旁路钽）保留钽或换薄膜/C0G，不换 X7R（压电微音风险）。
           D401/D402（OPA843 对地+跨输入 BAV99）与 R512-R515（0.47R X7R 阻尼电阻）绝不可删。
           所有保留电解电容的支路（Csum/OUT_100K/OUT_1M）旁路 100nF 及电源去耦 100nF 绝不可删。
ARCHIVE:   Hardware/LNA_v13/ 是唯一活工程；Hardware/archive/ 是 v10 前旧版，勿用勿改。
NEXT:      下一阶段 v14 聚焦过载恢复优化（Csum=10uF / Rbias=100k / DPST 或自动干簧继电器快放）。
```
