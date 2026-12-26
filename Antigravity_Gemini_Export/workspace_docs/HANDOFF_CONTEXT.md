# JFE2140 超低噪声前置放大器 — 跨电脑/跨智能体交接文档（`v13` 定版基线 `sim-v13-signoff`）

> **更新日期**：2026-12-23
> **当前分支 / 标签**：`main`，**已推送远程** `origin/main`（HEAD `03a667a`）。封版标签 **`sim-v13-signoff`** 指向封版基线 `d8af4bd`；`main` 在其后另有封版后增量（`a4e6642` 原理图整理 + `03a667a` 上板准备验证）。**标签 ≠ main HEAD 是正常的**：标签冻结封版那一刻，main 继续演进。
> **当前里程碑**：`v13` 完成 5 项 P0 加固 + 2 项 P1 打磨（详见 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md)）；封版后新增 **SHG 极端批次补偿闭环**（C55/C56=22p 按批次选贴）与 **BOM 瘦身 P0/P1 验证**（Csum 47µF + 钽→X7R+0.47Ω 阻尼），详见 [V13_PostSignoff_BoardPrep_Report.md](Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md)。
>
> ## 🔴 阻塞画板：OPA843 差分输入低温超绝对最大值
> **`v13` 定版自带隐患，与 BOM 瘦身无关，保留原 BOM 也修不好。** 极性翻转工况下 `|V_id(OPA843)|` 在 **约 20°C 以下即超手册 ±1.2V**（10°C=1.2395V / 0°C=1.2702V / −20°C=1.3308V），签核只测了 27°C 单点（余量仅 12.9mV）。已用 20× 步长细化证实非数值伪影。失效机理为**发射结反向偏置导致的累积性 β 退化**——会悄悄抬高底噪与失调，不冒烟、不可逆。
> **必修方案（已全温度全工况验证）**：跨 `B3_INP`↔`B3_FB`（OPA843 同相端↔反相端）**反并联 2 颗 BAV99**，复用已有料号。噪声**零影响**、频响**零损失**、最坏余量 **+452mV**（提升 35×）。代价：`U_B3` PM 83.73→74.65°（充裕）、**`U_BUF` PM 46.36→44.96°（全设计最低，布局须留意）**。
> **详见 [V13_ColdTemp_AbsMax_Hazard.md](Simulation/No_Virtual_GND/docs/V13_ColdTemp_AbsMax_Hazard.md)（含机理、5 条修复路径对比、24 组应力数据）。画板前必须先加此钳位。**
> **用途**：新电脑/新智能体拉取仓库后**先读本文件**，再按第 1 节索引深入。本文件含操作级陷阱（第 5 节）、存疑数字（第 6 节）、板-仿偏差（第 7 节）、操作约束（第 8 节）——**这些是接手必读，不要跳过**。

---

## 0. 快速恢复指南

- **唯一活 KiCad 工程**：`Hardware/LNA_v13/`（rev `v13-r2`，五张分图 01–05）。旧版 `LNA`/`LNA_Test` 已归档至 `Hardware/archive/`（v10 之前拓扑，**勿用**）。
- **唯一共享模型库**：`<仓库根>\Simulation\models`（LTspice GUI `Settings → Search Paths` 同时填 Symbol 与 Library 搜索路径）。
- **批处理命令**：无头运行务必加 `-b`（`-ascii` 输出可解析 raw）。
- **文件编码（易错）**：LTspice `.cir` = **UTF-8**（保留 `X§`）；LTspice `.asc` = **UTF-16-LE 无 BOM**、单位写 ASCII `u`；**KiCad `.kicad_sch`/`.kicad_pcb` = UTF-8**（与 .asc 不同，别拿错编码写 KiCad 文件）。
- **关键标签**：`sim-v13-signoff`（封版基线 `d8af4bd`）、`sim-v12-signoff`、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
- **`.gitignore`**：忽略 `*.raw/*.op.raw/*.log/*.plt/*.db/*.net/__pycache__//*.pyc/.history/`，以及 **`.claude/`**（智能体 scratch 工作区，探针网表与临时产物落这里，不进版本库）。

---

## 1. 仓库核心文件索引

| 路径（相对仓库根） | 说明 |
| :--- | :--- |
| `HANDOFF_CONTEXT.md` | 本交接文档 |
| `Hardware/LNA_v13/` | **唯一活 KiCad 工程**（v13 拓扑，rev v13-r2；位号 C401/C403/C521-553/C203-208 等锚定于此） |
| `Hardware/archive/LNA_pre_v10/`、`LNA_Test_pre_v10/` | 归档旧版（v10 前单 7V 轨拓扑，无 v13 特征，仅历史参考） |
| `Simulation/models/` | 唯一共享模型库（`BAV199/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
| `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v13` 主原理图与主网表**（四轨对称阻尼磁珠、`R_in_u1/u15=1k+10nF`、`R_in_b1/b2/b2b=680R`、`R_in_buf=470R`、`R_in_b3=220R+BAV99`、`Cf_B1/B2a/B2b`、无 `C10/C16`、`C2/C14=3.9pF`、`C55/C56=10pF`） |
| `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v13` `+6V_FE` `PSRR+` 测试网表（沿用旧文件名） |
| `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v13` 噪声拆解网表（默认 `OUT_10M`；**出厂 KF=0.04e-18，见第 5 节**） |
| `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v13` 具名节点偏置文件** |
| `Simulation/No_Virtual_GND/README.md` | `v13` 改动与实测摘要 |
| `Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md` | **`v13` 加固与封版总报告（首选入口）** |
| `Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md` | **封版后上板准备报告（SHG 闭环 + BOM P0/P1 + 方法学瑕疵 + 位号清单）** |
| `Simulation/No_Virtual_GND/docs/V13_ColdTemp_AbsMax_Hazard.md` | **🔴 阻塞画板的安全隐患报告（OPA843 低温超 abs-max + 钳位修法 + 5 路径对比）** |
| `Simulation/No_Virtual_GND/tests/p3_fix_v13/` | **隐患复现与钳位修法全套可复现脚本与数据（含 P2/P3 验证、5 路径扫参、钳位全验证）** |
| `Simulation/No_Virtual_GND/docs/V13_Simplification_Review.md` | **精简审查报告（防御性堆料反向验证：10 颗可删 / 5 颗边际 / 3 类必留 / 4 颗寄生占位待查 KiCad）** |
| `Simulation/No_Virtual_GND/tests/simplify_v13/` | 精简审查可复现脚本与数据（14 删元件变体 + 去耦 PSRR 验证） |
| `Simulation/No_Virtual_GND/docs/Iteration_Summary_v1_to_v13.md` | `v1 → v13` 迭代汇总、外部审查校准与进度 |
| `Simulation/No_Virtual_GND/tests/signoff_v13/` | **v13 自包含全量 Signoff（脚本 + 7 环 Tian/四轨 PSRR/OOB/THD/ol_flip/掉电）** |
| `Simulation/No_Virtual_GND/tests/p1_envelope_v13/` | **v13 P1 包络仿真与 BOM 选型红线** |
| `Simulation/No_Virtual_GND/tests/shg_c55_v13/` | **SHG 补偿扫参 + C55=22p 兜底闭环（可复现脚本与数据）** |
| `Simulation/No_Virtual_GND/tests/bom_slim_v13/` | **BOM 瘦身 P0/P1 改前后对照（可复现脚本与数据）** |
| `Simulation/No_Virtual_GND/tests/p0_stability_direct/` | v12 P0 盲区核查（高 gm/开路/副环路/Direct PTC） |
| `Simulation/No_Virtual_GND/tests/{audit_v12,signoff_v12,comp_v11,input_clamp_v11,rail_pm6_pm5,signoff_v8}/` | 历史验证归档 |
| `Simulation/No_Virtual_GND/docs/{V11,V12}_Freeze_Report.md` | 历史封版报告 |

---

## 2. `v13` 电路架构与定版参数

### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO + 四轨对称阻尼磁珠）
- **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`±6V_FE` 经对称阻尼铁氧体磁珠（仿真注释 `BLM18PG601SN1`/`MPZ1608S601A` 级 + `22 µF ESR=0.3 Ω // 100 nF // 10 nF`；**板实际用 BLM18AG601SN1D，型号归属待核，见第 7 节**）得 `±6V_FE_FILT`（`5.99365 / -5.99391 V`，压降 `6.35 / 6.09 mV`）；`+6V_FE_FILT` 经 `Rfilt_6V = 15 Ω` + `22 µF // 100 nF // 10 nF` 至 `6V_JFET`（`5.86029 V`）。
- **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，同步加装同款对称阻尼磁珠得 `±5V_POST_FILT`（`4.99127 / -4.99137 V`，压降 `8.73 / 8.63 mV`）；`OPA843` 总压差 `~10.0 V` 对称留 `2.0 V` 裕量。
- **接地与供电架构（已定案）**：**MCU + 模拟前端（4S 2S+2S 居中抽头 GND=0V）+ 金属屏蔽机壳三者共地**（输入 BNC 外壳单点连接，数字/模拟分区星形汇合）。
  - SWD + BNC 共地安全：可直接共接 ST-Link 与示波器/频谱仪 BNC 地，不会短路电池。
  - **充电防短路铁律**：严禁将接电池总负极的非隔离板载 4S USB 充电器地直连 GND/机壳；采用**可拆卸外置双 2S 平衡充电**（或彻底电气隔离）。
  - MCU `3.3 V` 与 `7.0 V` 检测：MCU 从上半组 2S 经独立微安级 3.3V LDO（如 TPS7A0233）取电，测量期进 STOP（<10µA）；上半组 2S 经 MOS 选通高阻分压做 7.0V 低电报警。
- **静态功耗**：LDO 后负载 `0.643 W`（净地电流 `+1.51 mA`）；计入 2S 满电 8.4V 下 4 颗 LDO 压损后整机真实静态发热约 `~1.0 W`。

### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
- `Rd`（R6/R7/R14/R17）= **1.3 kΩ**（U5 CM 裕量 +0.6828V）；尾电流源 R9/R19 = 1.15 kΩ（U1 CM 裕量 +2.5199V）；Vds(U2)=1.3740V、Vds(JF1)=1.3516V。
- **关机防倒灌与补偿网络**：**R_in_u1/u15 = 1 kΩ + C_u1_inp/u15_inp = 10 nF C0G 接 -6V_FE_FILT**；无 C10/C16（板上无此料，仅脚本里作走线寄生占位）；**C2/C14 = 3.9 pF**（NP0/C0G），**C55/C56 = 10 pF 出厂**。
- **Tian（NOM 27°C）**：U5 = 49.34°、U1 = 87.53°（均无 -180° 穿越）；100µV 阶跃 OS=5.76%、t_r=31.72ns。
- **⚠ SHG 极端批次兜底（封版后验证，已闭环）**：浅夹断高 gm 角（BETA=55.6m/VTO=-600m/0°C）下 U5 PM 仅 **37.11°**（Rs=0 口径）、pkMid +2.585dB。**原报告"C2→4.7pF 微调"建议已证实不够（39.39°）**。正确兜底：**C55/C56 由 10p 换 22p**（U5 输出↔U3 栅极间、并在 R2=390Ω 反馈电阻上的电容；通道 2 镜像 U14↔U7/R24），U5 PM→45.92°、鼓包归零、噪声+0.3%、OS 23.27→8.04%，其余 6 路 Tian 变化≤0.12°。**按批次选贴**（首板阶跃过冲>15% 即换 22p），不可全批次统一贴大电容（NOM 会掉 3.2~6.1dB@10M）。详见 [BoardPrep 报告第一节](Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md) 与 [tests/shg_c55_v13/](Simulation/No_Virtual_GND/tests/shg_c55_v13/)。

### 2.3 输入保护与三路后级
- **输入网络（12V 全工况 + 24V 偶发裕量）**：R_lim_in=2.2Ω（**1206 抗浪涌**）+ **VIN_LIM→GND 预留默认 DNP 的 0603 串联 RC 阻尼焊盘（50Ω+220/470pF C0G）** + R_pre=100Ω//R_run_sw（G6KU-2 双触点并联）+ **2×2.2µF**（法拉 CL23B 63V C241J225J2SC000；**封装名 FKP3 与值 CL23B 矛盾，见第 7 节**）+100nF+10nF + **Rbias_ac=220kΩ** + **反并联低漏电 S1M/1N4007** + **R_relay（常开硬件互锁，开机延时≥100ms 吸合，掉电立即断开）** + **R_iso_in=4.7Ω** + **BAV199**。
  - |Z_in|@10Hz=215.07kΩ；热态 55°C/5Ω ESD 下 12V/24V RUN UNPWR I_JFE=23.69/31.54mA（证明 G6KU-2 必须常开硬件互锁），PRE UNPWR 仅 12.83/14.50mA。
- **无源合路、环内有源滤波与后级保护**：Csum1/2=220µF//100nF+220Ω → **R_in_b1/b2=680Ω**、R_in_buf=470Ω、R_in_b2b=680Ω、R_in_b3=220Ω+反并联 BAV99；Cf_B1=120pF/Clp_B1=5.6nF；Cf_B2a=82pF/Cf_B2b=100pF/Clp_B2=390pF。
  - OUT_100K：70.0002dB / 3.39Hz–103.00kHz / 100kHz=1.277nV/√Hz（DS KF=2.6e-18 下 10Hz=2.697）。
  - OUT_1M：69.9981dB / 5.21Hz–0.986MHz。
  - OUT_10M（50Ω 端接）：52.3639/52.3618dB / f_hi=11.947/11.727MHz（Rs=0/50Ω，10MHz=-1.416/-1.489dB）/ 100kHz=1.278nV/√Hz（DS 10Hz=2.910）/ 3.5mVpk 摆幅 [-1.4336,+1.4715]V（**THD=0.000000% 为宏模型假象，见第 6 节**）/ 1Vpk 过载 I_b2b=5.97mA、I_b3=10.41mA、|V_id(OPA843)|=0.8859V；B1–B7 全≤6.78mA（I_U1/U15≤4.00mA）；ol_flip I_b1=8.36/I_b2=8.92/I_buf=4.32/I_b2b=7.70mA、**|V_id(OPA843)|=1.1871V 距 abs-max ±1.2V 仅 12.9mV，见第 6 节**。
- **⚠ BOM 瘦身 P0/P1（封版后验证，已批准，尚未应用到 KiCad）**：
  - **P0**：Csum1/2（C401/C403）220µF→**47µF BP**，AC 零损失、过载恢复 t_100mV 8.985→7.339s（-18%）。
  - **P1**：磁珠后 12 颗 10µF 钽（C521-523/531-533/541-543/551-553）→每路 2 颗 0805 10µF X7R 25V + **1 颗 0603 0.47Ω 串联阻尼**（不加阻尼 41.4kHz +3.60dB 谐振峰，加后消失）；LDO/RC/MCU/N_TB 钽平替 X7R；**VG 钽（C207/C208）保留**；**C206（10nF C0G，U1 PM 关键件）绝不动**。PSRR 10MHz +0.5~0.6dB、中段 -3.8dB（可接受）。
  - 完整位号清单见 [BoardPrep 报告 2.4 节](Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md)。**P2/P3/P4 待开展**（P3 动 OPA843 反馈网络须重扫 U_B3 Tian）。

---

## 3. 下一步待办清单与硬约束

### P0-0（🔴 阻塞项，先于一切 BOM 优化）
- **跨 OPA843 差分输入加钳位**：`D_clp B3_INP B3_FB BAV99` + `D_cln B3_FB B3_INP BAV99`（原对地钳位 `D_b3p/D_b3n` 保留）。修 `v13` 定版自带的低温超 abs-max 隐患，见 [V13_ColdTemp_AbsMax_Hazard.md](Simulation/No_Virtual_GND/docs/V13_ColdTemp_AbsMax_Hazard.md)。
- **`U_BUF` 布局**：加钳位后 PM 46.36→**44.96°**，成为全设计最低裕度。`BUF_OUT → OPA843` `<5mm` 红线严格执行，钳位器件就近放置。
- **首板必测**：0°C / −20°C 极性翻转下实测 `|V_id(OPA843)|`，确认钳位生效。

### P0（KiCad 原理图与 4 层 PCB 严格合入项）
- **保护与限流**：`2.2 Ω (1206)` + `S1M` + `R_relay` + `4.7 Ω` + `BAV199`；`R_in_b1/b2/b2b = 680 Ω`、`R_in_buf = 470 Ω`、`R_in_b3 = 220 Ω + 反并联 BAV99`；`R_in_u1/u15 = 1 kΩ` + `C_u1_inp/u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`。
- **供电与磁珠退耦**：四轨统一对称阻尼磁珠 + `22 µF (ESR ≈ 0.2–0.5 Ω) // 100 nF // 10 nF C0G`；`+6V_FE_FILT` 后保留 `15 Ω + 22 µF` 至 `6V_JFET`；`VG` 旁路 `C24/C1 = 15 µF` 改接 `GND`。**已批准 P1 改动：磁珠后钽→X7R+0.47Ω 阻尼（见 2.3 与 BoardPrep 2.4）；磁珠 AG/PG 型号归属先核（第 7 节）。**
- **补偿与无源器件**：`C2/C14 = 3.9 pF`、`C55/C56 = 10 pF`（NP0/C0G，无 `C10/C16`）；**SHG 批次选贴 C55/C56=22p（见 2.2）**；`C5/C6/C12/C13 = 3 pF` 漏极对地寄生；`Csum/Cg` 普通音频 BP 无极性电解（`Rser ≈ 50 mΩ`）；**已批准 P0：Csum 220→47µF**；`Rd = 1.3 kΩ` **0.1% 精密薄膜/MELF**。
- **控制与布局**：`R_relay` **常开** `G6KU-2` 必须硬件互锁（上电延时≥100ms 吸合，掉电立即断开）；`R_run_sw` 双触点并联；禁挂 ADC 测 `VIN_AC`；测量期 STM32G071 进 STOP；`VO1+/VO2+` 远离 `OUT1/OUT2`；`R40/R4` 预留三焊盘跳线；`OUT_10M` 标注含直流偏置（接无隔直频谱仪须外接商用 50Ω DC Block）。
- **已入网表环内滤波**：`Cf_B1=120pF/Clp_B1=5.6nF`、`Cf_B2a=82pF/Cf_B2b=100pF/Clp_B2=390pF`（对齐 115pF 线缆 0.986MHz）。

### P1（首板必测与高风险选型防范）
- **首板必测**：真实 `HD2/HD3`（10kHz/1MHz/10MHz，宏模型 THD=0 不可信，第 6 节）；实板 1–10Hz 极低频底噪与继电器热电势/助焊剂漏电漂移；极端浅夹断高 gm 角（VTO=-0.6V/IDSS=20mA/0°C）下 OUT_10M 尖峰——**兜底换 C55/C56=22p（已验证），不再用旧"4.3–4.7pF"建议**；CL23B 介质吸收（0.5%–1.0%）过载拖尾；极端 Csum 饱充极性翻转下 OPA843 |V_id|（当前 1.1871V 距 ±1.2V 仅 12.9mV，第 6 节）。
- **选型与工艺红线**：`U_B1` 与 `U_BUF` **严禁共用同一颗双运放 OPA1612**；`BUF_OUT → OPA843 IN+` 走线 **<5mm** 且底层挖空；`R_lim_in=2.2Ω` 1206 抗浪涌；`Rd=1.3kΩ` 0.1% 及输入/反馈电阻全用薄膜/MELF；`S1M` 抽检低漏电；`VO1±/VO2±` 远离 `OUT1/OUT2` 压制正反馈寄生耦合 <0.2pF；`VIN_AC/VIN_INT` 加 GND Guard Ring 且焊后彻底洗板；空间允许时 Cin 优先 CBB/MKP 替代 CL23B（**先解决封装/介质标注矛盾，第 7 节**）；保留 1kΩ 快充归零复位按键。
- **LDO 噪声裕量**：M1 失配下 ±6V_FE 全频段允许 >5100nV/√Hz，TPS7A49/30 或 TPS7A47/33 裕量充足；±5V_POST 加磁珠后 10MHz PSRR +58dB 至 108.5/110.8dB（**P1 改 X7R 后中段 -3.8dB 仍充足**）。
- **供电与接口**：MCU+模拟中点 GND+金属机壳在输入 BNC 外壳单点共地；可拆卸外置双 2S 充电；测量期 STM32G071 进 STOP；OUT_10M 丝印标注含 DC 偏置须外接 50Ω DC Block。

### P2（已知模型局限与二版可选）
- 模型局限：OPA843 无真实 PSRR/温漂/失真；BCM847 无温漂；**jfex140.lib 出厂 KF=0.04e-18 偏乐观，头条低频噪声用脚本临时子电路 KF=2.6e-18 校准——直接跑出厂 .cir 得到的是乐观值，不是定版头条值（第 5 节）**；满电含 LDO 发热约 ~1.0W。
- 二版可选：BCM847DS 共基极 Cascode 对比（须先核 1–10Hz 基极 1/f 电流噪声 + 白噪声）、DC Servo 替代 4×470µF 电解、48V 背靠背 MOS 光伏驱动、6S 4–5mA 白噪升级、恒 gm 尾电流伺服（SHG 根因解）、重命名 New_3Branch_with_7V_RC_Filter.cir。
- **BOM 瘦身后续**：P2（1M 两级 Cg 540µ→2.2µF，恢复大头）/ P3（10M Cg→100nF C0G，须重扫 U_B3 Tian + BAV99 钳位 + OUT_10M 宽带规格决策）/ P4（100k 挡改值，先定 3Hz 规格要不要保）。

---

## 4. 项目进度与拉取步骤

| 阶段 | 状态 | 说明 |
| :--- | :---: | :--- |
| 仿真 v1→v13（5 P0 + 2 P1 + P1 包络） | ✅ 已封版 | `sim-v13-signoff`（d8af4bd）；`.asc↔.cir 0.000e+00 dB`（**仅 1kHz 处 3 个 mag 标量，第 5 节**） |
| 外部审查复核与口径校准 | ✅ 已归档 | [Iteration_Summary](Simulation/No_Virtual_GND/docs/Iteration_Summary_v1_to_v13.md) |
| 封版后 SHG 补偿闭环 | ✅ 已验证 | C55/C56=22p 按批次选贴替代未验证的"C2→4.7pF"；7 路 Tian+噪声+阶跃全过 |
| 封版后 BOM 瘦身 P0/P1 | ✅ 已验证 | Csum 47µF + 钽→X7R+0.47Ω；AC 零损失/恢复改善/PSRR 中段 -3.8dB 可接受；**尚未应用到 KiCad** |
| Hardware 归一化 | ✅ 已完成 | LNA_v13 唯一活工程；LNA/LNA_Test 归档至 archive/ |
| BOM 瘦身 P2/P3/P4 | ⏳ 待开展 | P3 须重扫 U_B3 Tian；P4 先定 3Hz 规格 |
| KiCad 同步 → DRC → 打样 → 首测 | ⏳ 进行中 | 按 v13 定版 + BOM/PCB 红线 + P0/P1 位号清单；磁珠 AG/PG 待核 |

1. 拉取：`git pull origin main --tags`（main 已含 03a667a；`sim-v13-signoff` 标签冻结 d8af4bd，与 main HEAD 不同属正常）。
2. 先读本文件（尤其第 5–8 节）→ [V13_Freeze_Report](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) → [BoardPrep 报告](Simulation/No_Virtual_GND/docs/V13_PostSignoff_BoardPrep_Report.md) → [P1_ENVELOPE](Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)。
3. 重跑仿真：LTspice GUI 搜索路径指向 `Simulation\models`，运行 `tests/signoff_v13/run_signoff_v13.py` 或 `tests/p1_envelope_v13/run_p1_envelope_v13.py`；封版后探针在 `tests/shg_c55_v13/`、`tests/bom_slim_v13/`（仓库相对路径，可直接跑）。**写新探针前必读第 5 节陷阱。**
4. **下一步**：`Hardware/LNA_v13/` KiCad 同步（按 v13 定版 + P0/P1 位号清单合入），先核磁珠型号归属（第 7 节）。

---

## 5. 已知陷阱与复现口径（操作级，写探针/重跑签核必读）

> 这些是**操作级**坑，不是结论级。本轮探针自身首轮即踩中两处（恢复激励、PSRR 归一化），重跑才修正。下一个智能体不读这节会原样踩坑。

1. **Rs 口径混用**：签核工艺角表头标 `Rs=50Ω`，但 AC 列传 `rs=50.0`、**Tian 列用 `run_tian` 默认 `rs=0`**（[run_signoff_v13.py:362/482/484](Simulation/No_Virtual_GND/tests/signoff_v13/run_signoff_v13.py)）。所以表里 PM 是 Rs=0 口径：SHG 37.11°@Rs0 vs 36.01°@Rs50；NOM 49.34°@Rs0 vs 48.87°@Rs50。复现时按表头 Rs=50 跑 Tian 会对不上。
2. **`.asc↔.cir 精确一致 0.000e+00 dB` 实为 1kHz 处 3 个 mag() 标量**（[run_signoff_v13.py:414-429](Simulation/No_Virtual_GND/tests/signoff_v13/run_signoff_v13.py)）：极性反接、1kHz 以上/以下元件差异、缺失钳位二极管等**全部不可见**。别把这个"一致"当成结构等价证明。
3. **KF 仅在脚本字符串**：出厂 `jfex140.lib` 与主网表/噪声网表 KF=**0.04e-18**（偏乐观）；头条低频噪声（1Hz/10Hz）用的 KF=**2.6e-18** 只存在于 `run_signoff_v13.py` 的 `JFEX140_DS_SUBCKT` 临时子电路里。**直接跑出厂 .cir/.noise 得到的是乐观值，不是定版头条值。**
4. **三个网表变换暗坑**（复现签核 deck 变换必踩）：
   - **Tian 注入**须把运放实例输出引脚改名为 `*_DRV` 再串入 Vi/Ii（否则悬空除零崩溃）；
   - **Rs>0** 须把 `R_lim_in` 上端从 `VIN` 改接 `VIN_SRC`（否则 Rs 挂空节点，仿真照跑但 Rs 静默失效——比崩溃更危险）；
   - **f_hi** 取 1kHz 以上**第一个**下穿 -3dB 点（非最后一个；SHG 有鼓包时两者不同）。
5. **恢复测试激励**：P1 3A 用 `PULSE(0 1 2m 10u 10u 2m 100)`（高电平 2m–4m）+ `.tran 0 15 0 2m`，`recovery_metrics` 从 t_end=4.01ms **反向**找最后超阈时刻。用错脉冲/前向穿越/短窗会得到 t100=t10≈0.002s 的假结果。
6. **PSRR 归一化**：签核用 `20log10(av1k_linear / |Vout_rail(f)|)`，av1k 来自信号 AC。若用 `-20log10|Vout|`（隐含 av=1）会差一个 av1k_db（OUT_10M 约 52.36dB）。
7. **SHG 角 C2 硬编码**：`build_netlist` SHG 分支硬编码 C2=3.65pF（=3.9-0.25 容差下限）、C10/C16=0.2pF（走线寄生上限），无扫参入口。要扫 C2/C55 须自行开放参数（见 tests/shg_c55_v13/sweep_shg.py 做法）。
8. **scope 负载仅在脚本**：出厂主网表无 1MΩ//115pF 示波器负载，签核 harness 在 `load_v13_base()` 里追加。直接跑出厂 .asc/.cir 的 OUT_100K/OUT_1M 频响与签核不同。
9. **`ac_metrics` 固定用 1kHz 参考**：一旦改动使低频拐点上移（如 Cg 减小），1kHz 落入滚降区，`pkMid`/`f_hi`/`err@10M` 全部失真。本轮 P3 曾报出 `pkMid +22.07dB` 的假峰化——实为 `52.36(通带) − 30.29(1kHz滚降值)` 的算术差，绝对增益平台与出厂逐位相同。**改拐点后须用通带内参考（如 1MHz）重算。**
10. **abs-max 判据必须全温度扫描**：单 27°C 点不足以判余量。凡余量 <100mV 的绝对最大值判据，至少扫 27/10/0/−20°C。本轮据此发现定版自带的低温超限隐患。
11. **"稳定"≠"不损坏"**：Tian 测小信号自激，abs-max 测大信号损伤，两类独立失效。7 路 Tian 全过（U_B3 83.73°）仍可能超 abs-max。两类都要查。
12. **`s.build` 默认 `shg=True`**：写新探针若未显式传 `shg=False`，会静默跑成 SHG 角（U5 PM 37.11° 而非 NOM 49.34°）。本轮曾因此差点误判基线。

---

## 6. 带星号的数字（可信度标注，别当实测值平铺）

| 数字 | 星号 | 出处 |
| :--- | :--- | :--- |
| `THD = 0.000000%` | **宏模型假象**：OPA843/OPA161x 行为级宏模型不预测真实谐波失真，`.four 10k` 仅单频点；只用于确认 BAV99 在 3.5mVpk 未误导通。真实 HD2/HD3 须首板实测 | V13_Freeze_Report 残留项 |
| `\|V_id(OPA843)\| = 1.1871V`（ol_flip） | **🔴 已证实：约 20°C 以下超 abs-max**（10°C=1.2395 / 0°C=1.2702 / −20°C=1.3308V）。签核仅测 27°C 单点。**必修钳位，见隐患报告** | SIGNOFF_V13 第七节 + [隐患报告](Simulation/No_Virtual_GND/docs/V13_ColdTemp_AbsMax_Hazard.md) |
| `U_BUF PM = 46.36°` | **加跨输入钳位后降至 44.96°**，成为全设计最低裕度（低于 45° 门槛 0.04°），布局寄生须留意 | 钳位全验证 B 项 |
| `pkMid` / `f_hi` / `err@10M`（改低频拐点后） | **1kHz 参考失效**：拐点上移后 1kHz 落入滚降区，产生 `+22dB` 等伪影。须改用通带参考 | 第 5 节陷阱 9 |
| `U_B3 Tian PM = 83.73°` | **自检差 -2.7~-3.2dB**（其余环路 ≤0.2dB），探针有效性存疑，PM 可信度待核 | SIGNOFF_V13 第二节 |
| `SHG PM = 37.11°` | **Rs=0 口径**；Rs=50 下 36.01°（低 1.1°）；全套最低 PM 却被标"参考角" | 第 5 节陷阱 1 |
| 低频噪声 1Hz/10Hz 头条值 | **KF=2.6e-18 校准口径**；出厂 .cir 跑的是 KF=0.04e-18 乐观值，两者不可混 | 第 5 节陷阱 3 |
| `.asc↔.cir 0.000e+00 dB` | **仅 3 个 1kHz mag 标量**，非结构等价 | 第 5 节陷阱 2 |
| 磁珠 `10MHz PSRR +58dB` | 基于 `1.2µH//600R` 集总模型，**板用 AG 系列、仿注释 PG 系列**，模型归属未核 | 第 7 节 |

---

## 7. 板-仿偏差清单（KiCad 同步必读）

| 项 | 仿真 | 硬件（LNA_v13） | 处置 |
| :--- | :--- | :--- | :--- |
| 磁珠型号 | 注释 `BLM18PG601SN1`/`MPZ1608S601A`（PG 电源系列） | FB501–504 = **BLM18AG601SN1D**（AG 信号系列，C19330） | 1.2µH//600R 模型对哪个校准无记录；**先核归属再信 PSRR 绝对值** |
| C102/C103 介质 | 值 `CL23B`（PET） | 封装名 `C_Rect_..._FKS3_FKP3`（聚丙烯 PP） | **标注矛盾**；对应 V13 残留项"优先 CBB/MKP"，先定到底贴 PET 还是 PP |
| 钽电容数量 | — | 实 **32 颗** C119051（02:5+04:25+05:2） | 另一智能体提案说 37 颗，**多报 5 颗**；以原理图实例为准 |
| 100µF BP（C408/414/418/424） | — | **无 LCSC 料号**（未选型件） | BOM 瘦身 P2 砍 Cg 时顺带消灭 |
| C206（10nF C0G） | C_u1_inp，U1 PM 87.53° 关键件 | Description 自注"Restores Tian U1 PM 87.53° MUST tie to -6V_FE_FILT" | **绝不动**（第 8 节） |
| VG/N_TB 钽归属 | C24/C1=15µF（VG）、C3/C11=22µF（N_TB） | C207/208="VG bypass to GND"；C203/204/205="C3 bank +=N_TB" | 按 Description 字段确认，**VG 钽保留**（压电噪声调 cascode Vgs，不在 CMRR 路径） |

---

## 8. 操作约束（机器可读，智能体必守）

```
PRINCIPLE: 主网表 New_3Branch_100k_1M_10M.cir / .asc / 模型库 Simulation/models/ 零改动。
           所有验证用只读探针，网表变换在内存/scratch 完成，不回写主文件。
PROBE:     探针网表与临时产物落 .claude/scratch/（已 gitignore）；收编进 tests/ 的脚本须用仓库相对路径。
           探针脚本不得含删除操作（unlink/rmtree/shutil）；原签核 cleanup_tmp 的删除逻辑不要继承。
REQUIRED:  画板前必须先加 OPA843 差分输入钳位（D_clp/D_cln: B3_INP<->B3_FB 反并联 BAV99）。
           v13 定版在约 20C 以下超 abs-max，属阻塞项，不是首板观察项。
FORBIDDEN: C206（10nF C0G，U1 环 PM 关键件）绝不动。
           C207/C208（VG 旁路钽）保留钽或换薄膜/C0G，不换 X7R（压电微音风险）。
           C_u1_inp/C_u15_inp（10nF C0G 接 -6V_FE_FILT）绝不动。
           主网表/模型库/原理图本体不擅自修改；改 KiCad 须用户明确批准。
ARCHIVE:   Hardware/LNA_v13/ 是唯一活工程；Hardware/archive/ 是 v10 前旧版，勿用勿改。
VERIFY:    复现签核数字前先读第 5 节口径；任何"一致/PASS"声明须有独立校准锚点（如 NOM 阶跃 5.76%/31.72ns）。
AGENT:     用户不信任子代理判断时，改用确定性脚本（可审、无 LLM 决策），不用 Agent/Workflow 子代理做验证。
```