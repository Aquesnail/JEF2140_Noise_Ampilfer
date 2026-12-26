# 交接文档进度与下一步计划

- 会话 ID：`588677f8-c496-4375-866a-017382fe6e41`
- 工作区：`["file:///c%3A/Projects/JEF2140_Noise_Ampilfer"]`
- 最后修改：`2026-12-20 15:04:42.0915422+00:00`
- 步数：`10`
- 来源文件：`transcript_full.jsonl`

---

## 步骤 0 — 用户  <sub>2026-12-20T14:57:28Z</sub>

<USER_REQUEST>
读一下交接文档，明确当前进度和接下来要做的
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-20T22:57:28+08:00.
</ADDITIONAL_METADATA>
<USER_SETTINGS_CHANGE>
The user changed setting `Model Selection` from None to Gemini Neon (High). No need to comment on this change if the user doesn't ask about it. If reporting what model you are, please use a human readable name instead of the exact string.
</USER_SETTINGS_CHANGE>


---

## 步骤 1 — Gemini  <sub>2026-12-20T14:57:29Z</sub>

<details><summary>思考过程（thinking）</summary>

Target path contains the handoff documentation. Searching workspace directory for relevant markdown or text files to identify project status and next steps.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "Get-ChildItem -Force -Recurse -Depth 2 | Select-Object FullName, LastWriteTime, Length | Format-Table -AutoSize",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "List workspace files"
}
``````

</details>

---

## 步骤 2 — 工具输出  <sub>2026-12-20T14:57:35Z</sub>

``````
Created At: 2026-12-20T22:57:35+08:00
Completed At: 2026-12-20T22:59:19+08:00
The tool's output was truncated due to being too long. You can find the full output in a file at file:///C:/Users/GoodUser/.gemini/antigravity/brain/588677f8-c496-4375-866a-017382fe6e41/.system_generated/steps/2/output.txt.

Here is a preview with the middle of the output truncated:
Command exited with code 0.

Command output:

FullName                                                                                          LastWriteTime       L
                                                                                                                      e
                                                                                                                      n
                                                                                                                      g
                                                                                                                      t
                                                                                                                      h
--------                                                                                          -------------       -
C:\Projects\JEF2140_Noise_Ampilfer\.git                                                           2026/12/20 22:52:46  
C:\Projects\JEF2140_Noise_Ampilfer\Hardware                                                       2026/12/19 23:16:24  
C:\Projects\JEF2140_Noise_Ampilfer\Simulation                                                     2026/12/19 23:51:06  
C:\Projects\JEF2140_Noise_Ampilfer\Software                                                       2026/12/19 23:16:26  
C:\Projects\JEF2140_Noise_Ampilfer\.gitignore                                                     2026/12/20 12:02:56 9
C:\Projects\JEF2140_Noise_Ampilfer\clean-ignored.bat                                              2026/12/19 23:16:26 1
C:\Projects\JEF2140_Noise_Ampilfer\HANDOFF_CONTEXT.md                                             2026/12/20 22:52:46 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks                                                     2026/12/19 23:16:14  
C:\Projects\JEF2140_Noise_Ampilfer\.git\info                                                      2026/12/19 23:16:14  
C:\Projects\JEF2140_Noise_Ampilfer\.git\logs                                                      2026/12/19 23:16:24  
C:\Projects\JEF2140_Noise_Ampilfer\.git\objects                                                   2026/12/20 22:52:46  
C:\Projects\JEF2140_Noise_Ampilfer\.git\refs                                                      2026/12/19 23:16:24  
C:\Projects\JEF2140_Noise_Ampilfer\.git\COMMIT_EDITMSG                                            2026/12/20 12:03:03 8
C:\Projects\JEF2140_Noise_Ampilfer\.git\config                                                    2026/12/19 23:19:03 3
C:\Projects\JEF2140_Noise_Ampilfer\.git\description                                               2026/12/19 23:16:14 7
C:\Projects\JEF2140_Noise_Ampilfer\.git\FETCH_HEAD                                                2026/12/20 22:52:46 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\HEAD                                                      2026/12/20 11:41:35 2
C:\Projects\JEF2140_Noise_Ampilfer\.git\index                                                     2026/12/20 22:52:46 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\ORIG_HEAD                                                 2026/12/20 22:52:46 4
C:\Projects\JEF2140_Noise_Ampilfer\.git\packed-refs                                               2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\applypatch-msg.sample                               2026/12/19 23:16:14 4
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\commit-msg.sample                                   2026/12/19 23:16:14 8
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\fsmonitor-watchman.sample                           2026/12/19 23:16:14 4
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\post-update.sample                                  2026/12/19 23:16:14 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\pre-applypatch.sample                               2026/12/19 23:16:14 4
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\pre-commit.sample                                   2026/12/19 23:16:14 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\pre-merge-commit.sample                             2026/12/19 23:16:14 4
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\pre-push.sample                                     2026/12/19 23:16:14 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\pre-rebase.sample                                   2026/12/19 23:16:14 4
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\pre-receive.sample                                  2026/12/19 23:16:14 5
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\prepare-commit-msg.sample                           2026/12/19 23:16:14 1
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\push-to-checkout.sample                             2026/12/19 23:16:14 2
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\sendemail-validate.sample                           2026/12/19 23:16:14 2
C:\Projects\JEF2140_Noise_Ampilfer\.git\hooks\update.sample
<truncated 26943 of 36835 bytes from the middle of the output>
_Noise_Ampilfer\Simulation\models\OPA843_LTC_probe.lib                         2026/12/19 23:51:06 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\OPA855.asy                                   2026/12/19 23:51:06 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\opa855_a.lib                                 2026/12/19 23:51:06 1
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\OPAx202.asy                                  2026/12/19 23:51:06 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\OPAx202.LIB                                  2026/12/19 23:51:06 1
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\OPAx211A.asy                                 2026/12/19 23:51:06 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\OPAx211A.LIB                                 2026/12/19 23:51:06 1
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\README.md                                    2026/12/19 23:51:06 1
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\TPH2501.mdl                                  2026/12/19 23:51:06 1
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models\TPH2501_simplify.asy                         2026/12/19 23:51:06 6
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs                                 2026/12/20 22:52:46  
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests                                2026/12/20 22:52:46  
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\3V_VGND_3Branch_bias_named.txt       2026/12/20 11:41:35 2
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\3V_VGND_JFET_FILTER_BJT.txt          2026/12/19 23:51:06 1
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.asc          2026/12/20 22:52:46 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.cir          2026/12/20 22:52:46 8
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.db           2026/12/20 11:49:44 2
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.log          2026/12/20 11:49:44 2
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.op.raw       2026/12/20 11:49:43 8
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.raw          2026/12/20 11:49:44 9
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_Noise_Breakdown.cir      2026/12/20 22:52:46 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_with_7V_RC_Filter.cir    2026/12/20 22:52:46 4
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\pm6_pm5_bias_named.txt               2026/12/20 22:52:46 2
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\README.md                            2026/12/20 22:52:46 5
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\TINA-TI\Noname.TSC                                  2026/12/19 23:16:25 2
C:\Projects\JEF2140_Noise_Ampilfer\Software\cmake                                                 2026/12/19 23:16:26  
C:\Projects\JEF2140_Noise_Ampilfer\Software\Core                                                  2026/12/19 23:16:25  
C:\Projects\JEF2140_Noise_Ampilfer\Software\Drivers                                               2026/12/19 23:16:25  
C:\Projects\JEF2140_Noise_Ampilfer\Software\.mxproject                                            2026/12/19 23:16:25 7
C:\Projects\JEF2140_Noise_Ampilfer\Software\CMakeLists.txt                                        2026/12/19 23:16:25 1
C:\Projects\JEF2140_Noise_Ampilfer\Software\CMakePresets.json                                     2026/12/19 23:16:25 9
C:\Projects\JEF2140_Noise_Ampilfer\Software\Software.ioc                                          2026/12/19 23:16:26 3
C:\Projects\JEF2140_Noise_Ampilfer\Software\startup_stm32g071xx.s                                 2026/12/19 23:16:26 9
C:\Projects\JEF2140_Noise_Ampilfer\Software\STM32G071xx_FLASH.ld                                  2026/12/19 23:16:26 8
C:\Projects\JEF2140_Noise_Ampilfer\Software\cmake\stm32cubemx                                     2026/12/19 23:16:26  
C:\Projects\JEF2140_Noise_Ampilfer\Software\cmake\gcc-arm-none-eabi.cmake                         2026/12/19 23:16:26 2
C:\Projects\JEF2140_Noise_Ampilfer\Software\cmake\starm-clang.cmake                               2026/12/19 23:16:26 2
C:\Projects\JEF2140_Noise_Ampilfer\Software\Core\Inc                                              2026/12/19 23:16:25  
C:\Projects\JEF2140_Noise_Ampilfer\Software\Core\Src                                              2026/12/19 23:16:25  
C:\Projects\JEF2140_Noise_Ampilfer\Software\Drivers\CMSIS                                         2026/12/19 23:16:25  
C:\Projects\JEF2140_Noise_Ampilfer\Software\Drivers\STM32G0xx_HAL_Driver                          2026/12/19 23:16:25  



``````

退出码：`0`


---

## 步骤 3 — Gemini  <sub>2026-12-20T14:59:19Z</sub>

**工具调用（2）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\HANDOFF_CONTEXT.md"
}
``````

</details>
<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "git status -sb; git log -n 5 --oneline; Get-ChildItem -Path Hardware, Simulation\\No_Virtual_GND\\docs -ErrorAction SilentlyContinue | Select-Object FullName, LastWriteTime",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Check git status and docs"
}
``````

</details>

---

## 步骤 4 — 工具输出  <sub>2026-12-20T14:59:26Z</sub>

``````
Created At: 2026-12-20T22:59:26+08:00
Completed At: 2026-12-20T22:59:27+08:00
Showing lines 1-93 of 93
1: # JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v12` 封版基线）
2: 
3: > **更新日期**：2026-12-20  
4: > **当前分支 / 标签**：`main`（封版标签 **`sim-v12-signoff`**）  
5: > **当前里程碑**：`v12` 仿真正式封版——在 `v11` 基础上合入 4 项审查加固（`2×2.2 µF` 法拉 `CL23B 63V`、`Rbias_ac=220 kΩ`、`R_iso_in=4.7 Ω`、`R_in_b1/b2/buf=470 Ω`），并通过 `.cir/.asc` 精确一致校验与自包含全量 Signoff（含无 `.loadbias` 上/掉电灌流 `≤ 6.16 mA`）。  
6: > **用途**：在新电脑拉取仓库后先读本文件与 [V12_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md)，即可无缝衔接全部参数、实测数据、未决问题与 KiCad 同步清单。
7: 
8: ---
9: 
10: ## 0. 快速恢复指南
11: - **唯一共享模型库**：`<仓库根目录>\Simulation\models`（在 LTspice GUI `Settings → Search Paths` 中同时填入 Symbol 与 Library 搜索路径）。
12: - **批处理命令**：无头运行务必加 `-b`；`.cir` 使用 **UTF-8**（保留 `X§`），`.asc` 使用 **UTF-16-LE（无 BOM）** 且单位写 ASCII `u`。
13: - **关键标签/分支**：`sim-v12-signoff`（当前 `main` 封版基线）、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
14: - **`.gitignore`**：已忽略 `*.raw`、`*.op.raw`、`*.log`、`*.plt`、`*.db`、`*.net`、`__pycache__/`、`*.pyc`。
15: 
16: ---
17: 
18: ## 1. 仓库核心文件索引
19: 
20: | 路径（相对仓库根） | 说明 |
21: | :--- | :--- |
22: | `HANDOFF_CONTEXT.md` | 本交接文档 |
23: | `Simulation/models/` | 唯一共享模型库（`BAV199/BCM847/jfex140/OPA161x/OPA843_LT2410` 等） |
24: | `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v12` 主原理图与主网表**（`2×2.2 µF`、`Rbias=220k`、`2.2R+S1M+4.7R+BAV199`、`R_in_post=470R`、无 `C10/C16`、`C2/C14=3.9pF`） |
25: | `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v12` `+6V_FE` `PSRR+` 测试网表（沿用旧文件名） |
26: | `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v12` 噪声拆解网表（默认 `OUT_10M`） |
27: | `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v10–v12` 通用具名节点偏置文件** |
28: | `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | `v9` 历史偏置文件 |
29: | `Simulation/No_Virtual_GND/README.md` | `v12` 改动与实测摘要 |
30: | `Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md` | **`v12` 封版与未决问题总报告（首选入口）** |
31: | `Simulation/No_Virtual_GND/tests/audit_v12/AUDIT_V12_RESULTS.md` | `v12` 前置核查（`#2` 输入盲区 + `#3` 上电斜坡/灌流） |
32: | `Simulation/No_Virtual_GND/tests/signoff_v12/SIGNOFF_V12_RESULTS.md` | `v12` 自包含全量 Signoff 报告（可直接复现） |
33: | `Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md` | **`v12` P0 盲区核查（高 `gm`/开路/副环路/`Direct PTC`）** |
34: | `Simulation/No_Virtual_GND/docs/V11_Freeze_Report.md` | `v11` 历史封版报告 |
35: | `Simulation/No_Virtual_GND/tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md` | `v11` 两级输入钳位 5 方案对比报告 |
36: | `Simulation/No_Virtual_GND/tests/comp_v11/COMP_V11_RESULTS.md` | `v11` 补偿重调与 Tian 稳定性报告 |
37: | `Simulation/No_Virtual_GND/tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md` | `v10` 双域供电验证报告 |
38: | `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8/v9` 终检报告 |
39: | `Hardware/LNA_Test/` | 进行中的 KiCad 工程（同步目标，尚未合入 `v10–v12`） |
40: 
41: ---
42: 
43: ## 2. `v12` 电路架构与定版参数
44: 
45: ### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO）
46: - **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`+6V_FE` 经 `Rfilt_6V = 15 Ω` + `22 µF // 100 nF // 10 nF` 至 `6V_JFET`（`5.8665 V`）。
47: - **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，`OPA843` 总压差 `10.0 V` 对称留 `2.0 V` 裕量。
48: - **接地与供电架构（已定案）**：**`STM32G071`（MCU）+ 模拟前端（`4S 2S+2S` 居中抽头 `GND = 0 V`）+ 金属屏蔽机壳三者共地**（在输入 BNC 外壳单点连接，数字/模拟分区星形汇合）。
49:   - **SWD + BNC 共地安全**：可直接共接 ST-Link 与示波器/频谱仪 BNC 地，不会短路电池。
50:   - **充电防短路铁律**：严禁将接在电池总负极的非隔离板载 `4S` USB 充电器地直接连到 `GND`/机壳；采用**可拆卸外置双 `2S` 平衡充电**（或彻底电气隔离方案）。
51:   - **MCU `3.3 V` 与 `7.0 V` 检测**：MCU 从上半组 `2S` 经独立微安级 `3.3 V` LDO（如 `TPS7A0233`）取电，测量期进 `STOP`（`< 10 µA`）；上半组 `2S` 经 MOS 选通高阻分压做 `7.0 V` 低电报警。
52: - **静态功耗**：LDO 后负载 **`0.643 W`**（净地电流 `+1.51 mA`）；计入 `2S` 满电 `8.4 V` 下 4 颗 LDO 压损后整机真实静态发热约 **`~1.0 W`**。
53: 
54: ### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
55: - `Rd` (`R6/R7/R14/R17`) = **`1.3 kΩ`**（`VO1± = 3.321 V`，`U5 CM` 裕量 `+0.679 V`）；尾电流源 `R9/R19 = 1.15 kΩ`、`N016 = -1.482 V`（`U1 CM` 裕量 **`+2.519 V`**）；`VG = +0.533 V`（`C24/C1 = 15 µF` 接 `GND`），`Vds(U2) = 1.375 V`、`Vds(JF1) = 1.355 V`。
56: - **补偿网络**：无 `C10/C16`；**`C2/C14 = 3.9 pF`**（NP0/C0G），**`C55/C56 = 10 pF`**。Tian **`PM = 48.80°`**（无 `-180°` 穿越），`100 µV` 阶跃 `OS = 7.14%`。
57: 
58: ### 2.3 输入保护与三路后级
59: - **输入网络（`12 V` 全工况 + `24 V` 偶发裕量）**：`R_lim_in = 2.2 Ω`（**1206 抗浪涌**）+ `R_pre = 100 Ω // R_run_sw`（`G6KU-2` 双触点并联）+ **`2× 2.2 µF`**（法拉 `CL23B 63V` `C241J225J2SC000`）`+ 100 nF + 10 nF` + **`Rbias_ac = 220 kΩ`** + **反并联低漏电 `S1M/1N4007`** + **`R_relay`（常开，开机延时 `≥ 100 ms` 再吸合）** + **`R_iso_in = 4.7 Ω`** + **`BAV199`**。
60:   - `|Z_in| @ 10 Hz = 215.07 kΩ`；关机 `12 V RUN` `I_JFE = 14.38 mA`、`I_BAV = 0.012 A`；`S1M` $V_{fr}$ 尖峰 `I_BAV = 0.72 A`。
61: - **无源合路与后级保护**：`Csum1/2 = 220 µF // 100 nF + 220 Ω` → **`R_in_b1/b2/buf = 470 Ω`**（无初值上/掉电 `OPA1612` 灌流 **`≤ 6.16 mA`**）→ 2× `OPA1612` + 1× `OPA843`。
62:   - `OUT_100K`：`70.00 dB` / `98.0 kHz` / `100 kHz = 1.276 nV/√Hz`（DS `KF=2.6e-18` 下 `10 Hz = 2.696`）。
63:   - `OUT_1M`：`70.00 dB` / `0.901 MHz`。
64:   - `OUT_10M`（`50 Ω` 端接）：`52.37 dB` / `f_hi = 11.68 MHz`（`Rs=50 Ω` 为 `11.50 MHz`, `10 MHz = -1.56 dB`）/ `100 kHz = 1.277 nV/√Hz` / `3.5 mVpk` 摆幅 `[-1.431, +1.474] V` / `1 Vpk` 过载 `VSUM ∈ [-4.100, +4.063] V`。
65: 
66: ---
67: 
68: ## 3. 尚未解决 / 待收口问题清单（详表见 [V12_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md)）
69: 
70: ### 已定案 / 已加注释（原 P0-1 & P0-2）
71: - **`U_B1` / `U_BUF` 拆分注释**：已在 `.cir` 与 `.asc` 标明**严禁共封装**及预留 `Cf // Rf_B1/Rf_B2` 焊盘，待 KiCad 原理图落地。
72: - **`4S (2S+2S)` 共地与供电方案**：已定案 **MCU + 模拟前端 + 机壳共地**、可拆卸外置双 `2S` 充电、上组 `2S` 微安 `3.3 V` LDO 取电与 MOS 选通 `7.0 V` 报警。
73: 
74: ### 已闭环 P0（原 P0-3 & P0-4，详表见 [P0_CHECKS_RESULTS.md](Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md)）
75: - **稳定性盲区核查 ✅**：高 `gm (25 mA)` + `0 °C` + `C2 -0.25 pF` + `C10=0.2 pF` 最坏 `PM = 40.99°`（`3.9 pF`），无自激/无 `-180°` 穿越（高 `I_DSS` 批次可微调至 `4.3–4.7 pF`）；拔线开路 `Rs=∞`（`49.92°`）与 `100 pF` 开路同轴（`49.28°`）均稳定；尾电流环 `U1+U4`（`R8=10 Ω`）`PM = 87.54°`；`U_BUF` 在 `0/5/15 pF` 负载下 `PM = 47.49°/44.76°/39.73°` → **新增布局硬约束：`BUF_OUT → OPA843` 走线 `< 5 mm`（`< 3 pF`）**。
76: - **`Direct` 直通防护 ✅**：严禁 `VIN → VIN_INT`（`I_BAV=16.69 A`）；若保留直通模式，必须走 `VIN_LIM → VIN_AC` 且支路串联小 **`PTC`**（冷阻 `~4.7 Ω`），或首版直接取消直通继电器。
77: 
78: ### P1 硬件 / BOM / 控制硬约束（详规见总报告第五节）
79: - **BOM**：`R_lim_in = 2.2 Ω` **1206 抗浪涌**；`Rd = 1.3 kΩ` **`0.1%` 薄膜/MELF**；`S1M` 抽检低漏电（禁 `ES1D`/`MURS120`）；`Cfilt/C3/C11` 用 1210/1812 高耐压 X7R 或固态/钽（防偏压降容与微音）；`Csum/Cg` **无极性 BP/NP**；**`-6V_FE` 补对称高频退耦**。
80: - **控制与布局**：`R_relay` **常开** `G6KU-2` 上电延时 **`≥ 100 ms`** 再吸合；`R_run_sw` 双触点并联；禁挂 ADC 测 `VIN_AC`；测量期 `STM32G071` 进 `STOP`；`VO1+/VO2+` 远离 `OUT1/OUT2`；`R40/R4` 预留三焊盘跳线。
81: - **输出接口**：`OUT_10M` 标注含直流偏置（接无隔直频谱仪须外接商用 `50 Ω` DC Block）；`Clp_B2` 贴 **`820 pF`** 对齐 `115 pF` 线缆 `1.0 MHz`。
82: 
83: ### P2（已知模型局限与二版可选）
84: - 模型局限：`OPA843` 无真实 PSRR/温漂；`BCM847` 无温漂；`jfex140.lib` 默认 `KF` 偏乐观（已用 `2.6e-18` 校准）；满电含 LDO 发热约 `~1.0 W`。
85: - 二版可选：`BCM847DS` 共基极 Cascode 对比、`DC Servo` 替代 4×`470 µF` 电解、`48 V` 背靠背 MOS 光伏驱动、`6S 4–5 mA` 白噪升级、重命名 `New_3Branch_with_7V_RC_Filter.cir`。
86: 
87: ---
88: 
89: ## 4. 换电脑拉取与下一步开工步骤
90: 1. 拉取最新提交与标签：`git pull origin main --tags`（确认 `main` 指向最新提交且 `sim-v12-signoff` 已对齐）。
91: 2. 先读本文件与 [V12_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md) 即可掌握全部定版参数、BOM 硬约束与 PCB 布局红线。
92: 3. 如需重跑仿真：在 LTspice GUI `Settings → Search Paths` 中将 Symbol 与 Library 搜索路径同时指向 `<仓库根目录>\Simulation\models`，直接运行 `Simulation/No_Virtual_GND/tests/signoff_v12/run_signoff_v12.py` 或 `tests/p0_stability_direct/run_p0_checks.py`。
93: 4. **下一步**：正式进入 `Hardware/LNA_Test/` KiCad 原理图与 4 层 PCB 同步（**注**：旧电脑 `Hardware/LNA_Test/` 仍有未提交本地草稿，未推送到远程，换电脑后如需要请单独拷贝或按 `v12` 清单直接同步）。
``````


---

## 步骤 5 — 工具输出  <sub>2026-12-20T14:59:27Z</sub>

``````
Created At: 2026-12-20T22:59:27+08:00
Completed At: 2026-12-20T22:59:39+08:00
Command exited with code 0.

Command output:
## main...origin/main
0abb17c docs(v12): close all P0 checks (high-gm/open-input/secondary-loops/Direct PTC) and update cross-PC handoff
a2b9467 docs(v12): add post-stage IC split comments, common-GND power spec, and detailed P1 hardware/BOM guide
d93da09 docs(v12): sync README/HANDOFF to v12 and add P0/P1/P2 open-issues tracker
b1aef32 sim(v12): 2x2.2uF CL23B, Rbias=220K, R_iso_in=4.7R, R_in_post=470R + self-contained signoff
8264b2a docs(v11): add V11_Freeze_Report and finalize v11 signoff docs

FullName                                                                                                 LastWriteTime 
--------                                                                                                 ------------- 
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA                                                          2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test                                                     2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\fig1_freq_response_noise.png           2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\fig2_noise_breakdown_stacked.png       2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\fig3_psrr_curves.png                   2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\fig4_mmbfj309_headroom_and_peaking.png 2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\LNA_Evaluation_Report.md               2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\V11_Freeze_Report.md                   2026/12/20 ...
C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\docs\V12_Freeze_Report.md                   2026/12/20 ...



``````

退出码：`0`


---

## 步骤 6 — Gemini  <sub>2026-12-20T14:59:39Z</sub>

**工具调用（2）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\docs\\V12_Freeze_Report.md"
}
``````

</details>
<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "Get-ChildItem -Path Hardware\\LNA_Test, Hardware\\LNA -ErrorAction SilentlyContinue | Select-Object FullName, LastWriteTime, Length | Format-Table -AutoSize",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "List Hardware KiCad directories"
}
``````

</details>

---

## 步骤 7 — 工具输出  <sub>2026-12-20T14:59:46Z</sub>

``````
Created At: 2026-12-20T22:59:46+08:00
Completed At: 2026-12-20T22:59:46+08:00
Showing lines 1-124 of 124
1: # JFE2140 超低噪声前置放大器 — `v12` 仿真封版与未决问题总报告
2: 
3: > **封版日期**：2026-12-20  
4: > **封版标签**：`sim-v12-signoff`（分支 `main`）  
5: > **额定输入保护范围**：**`12 V` 全工况可靠防护（含关机态/`RUN` 态掉电反冲与 `S1M` 正向恢复滞后）** + **`24 V` 偶发裕量**（`48 V` 硬热插拔超出本版设计范围）。  
6: > **接地架构（已定案）**：**`STM32G071`（MCU）+ 模拟前端（`4S 2S+2S` 居中抽头 `GND = 0 V`）+ 金属屏蔽机壳三者共地**。  
7: > **关联报告**：  
8: > - 前置盲区核查：[AUDIT_V12_RESULTS.md](../tests/audit_v12/AUDIT_V12_RESULTS.md)  
9: > - 自包含全量回归：[SIGNOFF_V12_RESULTS.md](../tests/signoff_v12/SIGNOFF_V12_RESULTS.md)  
10: > - 剩余 P0 核查（稳定性盲区 + `Direct` 保护）：[P0_CHECKS_RESULTS.md](../tests/p0_stability_direct/P0_CHECKS_RESULTS.md)  
11: > - 历史封版：[V11_Freeze_Report.md](V11_Freeze_Report.md) | [RAIL_PM6_PM5_RESULTS.md](../tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md) | [SIGNOFF_V8_RESULTS.md](../tests/signoff_v8/SIGNOFF_V8_RESULTS.md)
12: 
13: ---
14: 
15: ## 一、当前进度总览
16: 
17: | 阶段 / 标签 | 核心内容 | 状态 |
18: | :--- | :--- | :---: |
19: | `v8` (`sim-v8-baseline`) | 4×2.2 µF 隔直 + 预充 + 信号继电器 + `BAV199` + `50 Ω` 端接 | ✅ 已完成 |
20: | `v9` (`sim-v9-signoff`) | `+7 V` `22 Ω` RC 退耦 + `Cg_B*` 真实 ESR + 失配/过载终检 | ✅ 已完成 |
21: | `v10` (`sim-v10-dual-rail`) | `4S (2S+2S)` 双域 **`±6.0 V FE + ±5.0 V Post`**，`Rd=1.3 kΩ`，`VG` 改接 GND | ✅ 已完成 |
22: | `v11` (`sim-v11-signoff`) | 合入 `2.2 Ω + S1M + BAV199` 两级钳位、移除虚假 `C10/C16`、重调 `C2/C14 = 3.9 pF` | ✅ 已完成 |
23: | **`v12` (`sim-v12-signoff`)** | **`2×2.2 µF` CL23B + `Rbias=220 kΩ` + `R_iso_in=4.7 Ω` + `R_in_post=470 Ω` + 自包含回归 + 共地/P1 细则 + 全部 4 项 P0 闭环** | **✅ 本次封版** |
24: | 下一阶段 | 同步至 `Hardware/LNA_Test/` KiCad 原理图与 4 层 PCB → DRC / 打样 / 实测 | ⏳ 待开展 |
25: 
26: ---
27: 
28: ## 二、`v11 → v12` 核心改动（4 项针对性加固）
29: 
30: | 改动项 | `v11` (`sim-v11-signoff`) | **`v12` (`sim-v12-signoff`)** | 解决的实测隐患 |
31: | :--- | :--- | :--- | :--- |
32: | **输入隔直 `Cin` & 偏置 `Rbias_ac`** | `4× 2.2 µF` + `100 nF + 10 nF`；`1 MΩ` | **`2× 2.2 µF`（法拉 `CL23B 63V`）`+ 100 nF + 10 nF`**；**`220 kΩ`** | 体积减半；`12 V` 最差 `CL23B` 漏电 `OUT1` 失调降 **`4.2×`**（`+1.90 → +0.45 V`，`55 °C` 不饱和） |
33: | **二级输入隔离电阻 `R_iso_in`** | 无（`R_relay = 0.1 Ω` 直连） | **`R_relay`（常开）+ `R_iso_in = 4.7 Ω`** | 关机 `12 V RUN` `I_JFE` `21.06 → 14.38 mA`（`< 20 mA`），`I_BAV` `0.153 → 0.012 A`；`S1M` $V_{fr}$ 尖峰 `3.24 → 0.72 A` |
34: | **后级同相端限流 `R_in_b1/b2/buf`** | 无（直连 `VSUM`） | **三路各串 `470 Ω`** | 根治无初值同步/非对称上电与掉电时 `OPA1612` 输入灌流（`12.7–23.4 mA → ≤ 6.16 mA`，留 38% 裕量） |
35: | **开机时序规范** | 未约束 | **`G6KU-2` 常开，上电延时 `≥ 100 ms` 再吸合** | 彻底消除开机前 `11 ms` `JFE2140` ESD 钳位给 `Cin` 充电引发的 `20–30 s` 恢复尾巴 |
36: 
37: ---
38: 
39: ## 三、`v12` 定版核心实测指标
40: 
41: - **主网表与 `.asc → .net` 精确一致**（LTspice `24.1.0`, `solver=alt`, 真实负载 `1 MΩ // 115 pF` & `50 Ω`）：
42:   - `OUT_100K`：`70.0015 dB`（`3.38 Hz – 98.0 kHz`）
43:   - `OUT_1M`：`69.9995 dB`（`5.21 Hz – 0.901 MHz`）
44:   - `OUT_10M`（`50 Ω` 端接）：**`52.3652 dB`**（`Rs=0`）/ **`52.3632 dB`**（`Rs=50 Ω`），`f_hi =` **`11.682 / 11.504 MHz`**，`10 MHz =` **`-1.486 / -1.556 dB`**，`pkMid = +0.006 dB`，`pkHF[30–300M] = -26.75 dB`。
45: - **`|Z_in| @ 10 Hz`**：**`215.07 kΩ`**（由 `Rbias_ac = 220 kΩ` 决定）。
46: - **Tian 环路稳定性（通道 1，`C2/C14 = 3.9 pF`, `C55/C56 = 10 pF`, 无 `C10/C16`）**：
47:   - `T@1kHz = 88.98 dB`（自检差 `-0.206 dB`），`UGF = 11.349 MHz`，**`PM = 48.80°`**，至 `300 MHz` **无 `-180°` 穿越**。
48:   - `100 µV` 阶跃（`Rs = 50 Ω`）：`OS = 7.14%`，`t_r = 32.50 ns`，`tail = 0.06928 mV`。
49: - **工艺角（`NOM / M1 / M2 / M3`, `Rs = 50 Ω`）**：所有角 `Vds ≥ 1.1314 V`、`U5 CM ≥ +0.6632 V`、`U1 CM = +2.5185 V`、`pkMid ≤ +0.008 dB`、`PM = 47.98°–54.05°`。
50: - **无 `.loadbias` 上电/掉电 `OPA1612` 输入灌流（上限 `±10 mA`）**：`B1` 同步 **`5.93 / 5.35 / 1.86 mA`** ✅、`B2` `±6V` 先上电 **`6.16 / 6.16 / 6.16 mA`** ✅、`B4` `±5V` 先掉电 **`5.94 / 5.92 / 6.08 mA`** ✅。
51: - **输入等效噪声（`Rs = 0 Ω`, `nV/√Hz`）**：
52: 
53: | 口径 / 节点 | `1 Hz` | `10 Hz` | `100 Hz` | `1 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
54: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
55: | 模型 `KF=0.04e-18` / `OUT_100K` | `10.017` | `1.687` | `1.290` | `1.277` | **`1.276`** | `1.276` | `1.292` |
56: | 模型 `KF=0.04e-18` / `OUT_10M` | `10.853` | `1.770` | `1.301` | `1.279` | **`1.277`** | `1.277` | `1.294` |
57: | **TI `SLPS730` 校准 `KF=2.6e-18` / `OUT_100K`** | `12.074` | **`2.696`** | `1.451` | `1.294` | **`1.276`** | `1.276` | `1.292` |
58: | **TI `SLPS730` 校准 `KF=2.6e-18` / `OUT_10M`** | `12.775` | **`2.749`** | `1.461` | `1.296` | **`1.277`** | `1.277` | `1.294` |
59: 
60: > **噪声权衡**：因 `Cin` 减半至 `4.51 µF` 且 `Rbias_ac` 降至 `220 kΩ`，通带外 `1 Hz` 噪声升至 `10.02 / 12.07 nV/√Hz`；但在 `3.4 Hz – 11.7 MHz` 实际通带内，`10 Hz` 仅增 `+0.19 nV/√Hz`、`100 kHz` 仅增 `+0.033 nV/√Hz`。
61: 
62: - **四轨独立 PSRR（`OUT_10M`, `100 Hz / 100 kHz / 10 MHz`）**：`+6V_FE` `128.3 / 76.9 / 36.7 dB`、`-6V_FE` `139.6 / 80.2 / 38.7 dB`、`+5V_POST` `117.4 / 86.5 / 50.7 dB`、`-5V_POST` `146.8 / 90.6 / 52.9 dB`。
63: - **大信号与过载（`Rs = 50 Ω`）**：`3.5 mVpk @ 10 kHz` `OUT_10M ∈ [-1.4314, +1.4743] V`；`1 Vpk @ 10 kHz` `VSUM ∈ [-4.100, +4.063] V`。
64: 
65: ---
66: 
67: ## 四、接地与供电架构规范（已定案：MCU + 模拟前端 + 机壳共地）
68: 
69: 1. **三者共地拓扑**：`STM32G071`（MCU）参考地、模拟前端 `GND = 0 V`（`4S 2S+2S` 电池组居中抽头）、以及金属屏蔽机壳 **统一共地**。
70:    - 金属屏蔽机壳与模拟 `GND` 在 **输入 BNC 外壳处单点低阻连接**；数字区（MCU / 继电器驱动）与高敏模拟前端地平面分区布局后 **星形汇合**，防止继电器脉冲回流穿过 `JFE2140` 源极地。
71: 2. **SWD 调试与 BNC 共地安全性**：因 MCU 地 = 模拟中点 `GND` = BNC 外壳/机壳地，**插 ST-Link/SWD 调试时可安全共接示波器/频谱仪 BNC 地，不会短路电池组**。
72: 3. **充电防短路铁律**：**严禁将参考点接在电池总负极（`-2S ≈ -7.4 V` 相对 `GND`）的非隔离板载 `4S` USB 充电器地直接连到 `GND` 或机壳！** 本版统一采用 **可拆卸外置双 `2S` 平衡充电**（或彻底电气隔离的充电方案）。
73: 4. **MCU `3.3 V` 取电方案**：从 **上半组 `2S`（`+6.4 ~ +8.4 V` 相对 `GND`）** 经独立微安级低静态 `3.3 V` LDO（如 `TPS7A0233` / `MCP1702-33`）供电；测量期间 `STM32G071` 进 **`STOP` 停振休眠**（`< 10 µA`），几乎不破坏上下 `2S` 电量均衡。
74: 5. **`7.0 V`（`3.5 V/节`）低电报警**：上半组 `2S` 经 **MOS 开关选通高阻分压** 接 MCU ADC（平时关断零漏电；因两路模拟耗电高度对称、净地电流仅 `+1.51 mA`，上组到 `7.0 V` 时下组同步接近 `7.0 V`，并保留电池包自带保护板作为兜底）。
75: 
76: ---
77: 
78: ## 五、P1 详细硬件、BOM 与控制设计规范（进板实施细则）
79: 
80: ### 5.1 关键器件 BOM 硬规格与退耦要求
81: 
82: | 器件 / 位号 | 强制规格与选型建议 | 工程原因与风险规避 |
83: | :--- | :--- | :--- |
84: | **`R_lim_in` (`2.2 Ω`)** | **1206 抗浪涌 / 耐脉冲电阻**（如 Vishay `CRCW-HP`、Panasonic `ERJ-P` 或 MELF） | 扛 `12 V` 掉电 `35.6 W / 0.22 mJ` 及 `24 V` 热插拔 `151.6 W / 0.95 mJ` 瞬态脉冲；禁普通 0603/0805 厚膜 |
85: | **`Rd` (`R6/R7/R14/R17 = 1.3 kΩ`)** | **`0.1%` 精度、`≤ 25 ppm/°C` 低温漂、薄膜（Thin Film）或 MELF 电阻** | 承受 `2.55 V` 直流压降，杜绝厚膜过剩 `1/f` 噪声淹没 `JFE2140`，同时保 `PSRR` 失配抑制 |
86: | **`R12/R22`, `R1/R23`, `R2/R24`, `Rbias_ac (220 kΩ)`** | **薄膜（Thin Film）或 MELF 低噪声电阻**（`Rbias_ac` 建议 `1%` 以内） | 消除前级直流/低频电流过剩噪声与温漂 |
87: | **`D_s1p / D_s1n` (`S1M / 1N4007`)** | 大厂正规批次，**室温反向/零偏漏电抽检**；**严禁 `ES1D` / `MURS120`** | 防止 `Is ≥ 5 nA` 劣质批次叠加 `55 °C` 温升导致 `|Z_in|` 坍塌至 `189 kΩ`、`1 Hz` 噪声飙升至 `11.15 nV/√Hz` |
88: | **`Cin` (`Cin1a/b`, `Cin_hf1/2`)** | `2× 2.2 µF` 厦门法拉 **`CL23B 63 V`（`C241J225J2SC000`）** + `100 nF / 10 nF` **`50 V C0G/NP0`** | 禁 `X7R` 作高频并联隔直（防偏压降容与压电微音）；按最差漏电 `227.3 MΩ` 校核，`220 kΩ` 下 `12 V` 常温 `OUT1 = +0.454 V` |
89: | **`Cfilt_22u` (`5.87 V` 偏压), `C3/C11` (`4.52 V` 偏压)** | **大封装高耐压（1210/1812 `≥ 25–50 V X7R`）或低漏电钽/铝固态电容**，并就近并 `100 nF + 10 nF C0G` | 防止小封装 `MLCC` 在 `4.5–5.9 V` 直流偏压下容值暴跌 `60–80%` 及压电微音伪噪声 |
90: | **`Csum1/2` (`220 µF`), `Cg_B*` (`470 µF`)** | **无极性（BP/NP）电解电容**（如 Nichicon `UES` / `UMW` BP 系列），每颗就近并 `100 nF C0G` | 防止信号/上电反向偏置造成电解电容老化、漏电飙升或反压失效 |
91: | **`-6V_FE` 对称高频退耦** | 与 `+6V_FE` 对称：**`15 Ω` RC 或低 DCR 铁氧体磁珠 + `22 µF // 100 nF // 10 nF`**；`U5/U14`、`OPA843` 引脚就近 `100 nF + 10 nF C0G` | 压制 `-6V_FE` 高频纹波与板级反谐振（`10 MHz` `PSRR- = 38.7 dB`） |
92: | **`C2/C14`, `C55/C56`** | **`3.9 pF` / `10 pF` NP0/C0G（±0.1–0.25 pF）** | 严格控制补偿精度；**删除 `C10/C16` 焊盘** |
93: | **后级 `U_B1` / `U_BUF` 拆分** | **严禁 `U_B1 (80×)` 与 `U_BUF` 共用同一颗 `OPA1612`**（`.cir`/`.asc` 已加注释），推荐 `U_B1` 与 `U_BUF` 各用独立 `OPA1611`（或独立 `OPA1612`） | 防止 `U_B1` 饱和/带外强信号经共用电源键合线和热耦合污染 `OUT_10M` |
94: 
95: ### 5.2 开机、预充、继电器控制与布局细则
96: 1. **`R_relay`（信号接入继电器）**：选用 **常开（NO）** 磁保持继电器 **`G6KU-2`**；上电后 **延时 `≥ 100 ms`**（待 `±6V/±5V` 及 `C3/C11` 充电稳定）再发脉冲吸合，关机/待机保持断开——**同时根治关机 `12 V` 硬插 `JFE2140` 过流和开机 `20–30 s` 恢复尾巴**。
97: 2. **`R_run_sw`（预充旁路继电器）**：选用 **`G6KU-2` 双刀两组触点并联**，待预充结束（固定安全延时或手动确认，压差近 `0 V`）后零压差吸合，避免电弧烧损镀金触点。
98: 3. **禁止侵入高阻节点**：**严禁把 MCU ADC、电阻分压或比较器直接挂在 `VIN_AC` / `VIN_INT`**（会破坏 `220 kΩ` 输入阻抗并注入噪声与泄漏）。
99: 4. **MCU 休眠策略**：继电器切换脉冲完成后，**`STM32G071` 立即进入 `STOP` 停振休眠**，仅靠外部按键中断唤醒切换档位。
100: 5. **PCB 布局红线**：**`VO1+ / VO2+` 走线务必远离 `OUT1 / OUT2`**（压制正反馈寄生耦合 `< 0.2 pF`）；`R40 / R4` 预留接正/负轨 **三焊盘跳线**（适配手筛 `MMBFJ309` 均值选贴）；在 `Rf_B1` 与 `Rf_B2a/b` 两端预留并联小电容焊盘作反馈环内主低通滤波。
101: 
102: ### 5.3 输出接口规范（`OUT_10M` & `OUT_1M`）
103: 1. **`OUT_10M` 直流偏置保护规范**：`OUT_10M` 为直流直耦输出（标称偏移 `~21 mV`，计入 `OPA843` 最坏输入偏流可达 `~80 mV`，过载瞬态可达 `±1.9 V`）。**面板丝印与使用文档必须明确标注：连接无内置隔直电容的 `50 Ω` 频谱仪混频器前端时，必须外接商用 `50 Ω` 同轴 DC Block（隔直器）**。
104: 2. **`OUT_1M` 电容对齐**：主网表保留 `Clp_B2 = 1 nF`；实际画板/贴片若搭配 `1 m` 示波器同轴线（`~115 pF`），建议贴 **`820 pF`（NP0/C0G）** 以精确对齐 `1.0 MHz` 标称 `-3 dB` 带宽（实测 `1.08 MHz`）。
105: 
106: ---
107: 
108: ## 六、P0 核查闭环结果与二版可选演进（全部 4 项 P0 已闭环 ✅）
109: 
110: - **原 P0-1（`U_B1`/`U_BUF` 拆分）**：✅ 已在 `.cir` 与 `.asc` 加上醒目封装拆分与 `Cf // Rf` 预留注释；实板 KiCad 原理图按此拆分并落地有源滤波即可。
111: - **原 P0-2（`4S 2S+2S` 共地/充电/MCU 取电）**：✅ 架构已定案（MCU+模拟+机壳共地、外置双 `2S` 充电、上组 `2S` 微安 `3.3 V` LDO、MOS 选通 `7.0 V` 低电检测）。
112: - **原 P0-3（稳定性盲区补测，详表见 [P0_CHECKS_RESULTS.md](../tests/p0_stability_direct/P0_CHECKS_RESULTS.md)）**：✅ 已闭环，全程无自激、无 `-180°` 穿越（`≤ 300 MHz`）：
113:   - `JFE2140` 高 `I_DSS/gm (25 mA)` + `0 °C` + `C2 -0.25 pF` + `C10 = 0.2 pF` 极端叠加：`PM = 40.99°`（`3.9 pF`）、`42.87°`（`4.3 pF`）、`44.54°`（`4.7 pF`）；**`v12` 保持 `3.9 pF` 不变**，若实板遇到高 `I_DSS` 批次需压平尖峰（`+1.18 → +0.14 dB`），可贴片换用 `4.3–4.7 pF`；
114:   - `MMBFJ309` 浅夹断 `-1.0 V`（未调 `VG`）时 `Vds(U2) = 0.506 V`，再次印证 **手筛 + `R40/R4` 三焊盘跳线调 `VG`** 必留；
115:   - 输入拔线开路 `Rs = ∞`（`PM = 49.92°`）与 `1 m` 开路同轴 `100 pF`（`PM = 49.28°`）均稳定无振铃；
116:   - 尾电流环 `U1 + U4`（原 `R8 = 10 Ω`）：**`PM = 87.54°`**（**保持不变，勿加 `47 Ω + 100 pF`**）；
117:   - 后级缓冲 `U_BUF`：`0 / 5 / 15 pF` 负载下 `PM = 47.49° / 44.76° / 39.73°` → **新增 PCB 硬约束：`BUF_OUT → OPA843` 走线务必 `< 5 mm`（`< 3 pF`）**。
118: - **原 P0-4（`Direct` 直通防护，详表见 [P0_CHECKS_RESULTS.md](../tests/p0_stability_direct/P0_CHECKS_RESULTS.md)）**：✅ 已闭环：
119:   - 原 `VIN → VIN_INT` 旁路（`I_BAV = 16.69 A`, `I_JFE = 39.7 / 84.7 mA`）**严禁使用**；
120:   - 仅旁路 `Cin`（`VIN_LIM → VIN_AC`）瞬态安全（`I_BAV = 0.023 A`），但持续 `12 V` DC 会烧毁 `2.2 Ω`（`33.7 W`）与 `S1M`（`3.89 A`）；
121:   - **定案**：若保留 `Direct` 直通模式，必须接 `VIN_LIM → VIN_AC` 且支路串联小 **`PTC`**（冷阻 `~4.7 Ω`），或首版直接取消直通继电器。
122: - **P2（已知模型局限与二版可选）**：
123:   1. **模型局限**：`OPA843_LT2410.lib` 无真实 PSRR（偏乐观 ~40 dB）与温漂；`BCM847.lib` 无温漂；`jfex140.lib` 默认 `KF = 0.04e-18`（已用 `2.6e-18` 双口径校准）；含 4 颗 LDO 压损满电真实静态发热约 **`~1.0 W`**（非仅后级负载 `0.643 W`）。
124:   2. **二版可选**：`BCM847DS` 共基极 Cascode 替代手筛 `MMBFJ309` 对比（须先核查 `1–10 Hz` 基极 `1/f` 电流噪声）、`DC Servo` 替代 4×`470 µF` 反馈电解、`48 V` 背靠背 MOS 光伏驱动、`6S 4–5 mA` 极限白噪升级、重命名 `New_3Branch_with_7V_RC_Filter.cir`。
``````


---

## 步骤 8 — 工具输出  <sub>2026-12-20T14:59:46Z</sub>

``````
Created At: 2026-12-20T22:59:46+08:00
Completed At: 2026-12-20T23:03:58+08:00
Command exited with code 0.

Command output:

FullName                                                                                          LastWriteTime       L
                                                                                                                      e
                                                                                                                      n
                                                                                                                      g
                                                                                                                      t
                                                                                                                      h
--------                                                                                          -------------       -
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\libs                                         2026/12/19 23:16:24  
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\Bias.kicad_sch                               2026/12/19 23:16:24 9
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\Composite_AMP.kicad_sch                      2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\Direct.kicad_sch                             2026/12/19 23:16:24 2
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\Filter.kicad_sch                             2026/12/19 23:16:24 7
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\fp-lib-table                                 2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\GainNet.kicad_sch                            2026/12/19 23:16:24 7
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\IN1_HighFreq.kicad_sch                       2026/12/19 23:16:24 4
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\IN2_LowFreq.kicad_sch                        2026/12/19 23:16:24 4
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\Input_Net.kicad_sch                          2026/12/19 23:16:24 6
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\ioc2kicad.json                               2026/12/19 23:16:24 4
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\LNA.kicad_pcb                                2026/12/19 23:16:24 2
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\LNA.kicad_prl                                2026/12/20 1:59:54  2
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\LNA.kicad_pro                                2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\LNA.kicad_sch                                2026/12/19 23:16:24 7
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\MCU.kicad_sch                                2026/12/19 23:16:24 4
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\Power.kicad_sch                              2026/12/19 23:16:24 4
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\relay_2-2.kicad_sch                          2026/12/19 23:16:24 3
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\sym-lib-table                                2026/12/19 23:16:24 3
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\sym-lib-table.bak-before-fix-20261201-211607 2026/12/19 23:16:24 2
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\sym-lib-table.bak-before-ioc2kicad           2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\libs                                              2026/12/19 23:16:24  
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\Bias.kicad_sch                                    2026/12/19 23:16:24 9
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\Composite_AMP.kicad_sch                           2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\Filter.kicad_sch                                  2026/12/19 23:16:24 7
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\fp-lib-table                                      2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\GainNet.kicad_sch                                 2026/12/19 23:16:24 7
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\Input_Net.kicad_sch                               2026/12/19 23:16:24 6
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\LNA.kicad_pcb                                     2026/12/19 23:16:24 2
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\LNA.kicad_prl                                     2026/12/20 1:59:59  2
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\LNA.kicad_pro                                     2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\LNA.kicad_sch                                     2026/12/19 23:16:24 1
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\MCU.kicad_sch                                     2026/12/19 23:16:24 3
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\Power.kicad_sch                                   2026/12/19 23:16:24 4
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\relay_2-2.kicad_sch                               2026/12/19 23:16:24 3
C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA\sym-lib-table                                     2026/12/19 23:16:24 1



``````

退出码：`0`


---

## 步骤 9 — Gemini  <sub>2026-12-20T15:03:58Z</sub>

已阅读 [HANDOFF_CONTEXT.md](file:///c:/Projects/JEF2140_Noise_Ampilfer/HANDOFF_CONTEXT.md) 与 [V12_Freeze_Report.md](file:///c:/Projects/JEF2140_Noise_Ampilfer/Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md)，并核对了当前仓库状态（`main` 工作区干净，位于最新提交 `0abb17c`，对齐封版标签 `sim-v12-signoff`）。

---

### 一、当前进度：**仿真阶段已于 `v12` 正式封版，全部 P0 已闭环**

1. **已完成里程碑 (`v8` → `v12`)**
   - **双域供电定案**：`4S (2S+2S)` 居中抽头 `GND = 0 V`，前端独立 LDO `±6.0 V`（`+6V_FE` 经 `15 Ω` RC 滤波至 `6V_JFET`）、后级独立 LDO `±5.0 V`；**`STM32G071` + 模拟前端 + 金属屏蔽机壳三者共地**，采用外置双 `2S` 平衡充电，MCU 从上半组 `2S` 经微安级 `3.3 V` LDO 取电并配 MOS 选通 `7.0 V` 低电报警。
   - **前端与补偿定版**：双路并联 `JFE2140 + MMBFJ309 + OPA1612`，`Rd = 1.3 kΩ`、`VG = +0.533 V`（接 GND）、取消 `C10/C16`、`C2/C14 = 3.9 pF`、`C55/C56 = 10 pF`。Tian `PM = 48.80°`（无 `-180°` 穿越），阶跃过冲 `7.14%`。
   - **`v12` 四项加固与自包含全量 Signoff 通过**：
     - 隔直电容改为 `2×2.2 µF`（法拉 `CL23B 63V`）+ `100 nF + 10 nF C0G`，偏置 `Rbias_ac = 220 kΩ`（`|Z_in| @ 10 Hz = 215.07 kΩ`）。
     - 输入两级钳位与隔离：`2.2 Ω`（1206 抗浪涌）+ 预充 `100 Ω // R_run_sw` + 反并联 `S1M` + 常开 `R_relay`（上电延时 `≥ 100 ms` 吸合）+ `R_iso_in = 4.7 Ω` + `BAV199`，覆盖 `12 V` 全工况防护与 `24 V` 偶发裕量。
     - 后级三路同相端各串 `R_in_b1/b2/buf = 470 Ω`，无 `.loadbias` 上/掉电 `OPA1612` 灌流 `≤ 6.16 mA`（满足 `±10 mA` 上限）。
     - 核心实测指标：`OUT_100K` `70.00 dB / 98.0 kHz`、`OUT_1M` `70.00 dB / 0.901 MHz`、`OUT_10M`（`50 Ω`）`52.37 dB / 11.68 MHz`；`100 kHz` 等效输入噪声 `1.276–1.277 nV/√Hz`（TI 校准 `KF=2.6e-18` 下 `10 Hz` 为 `2.696 nV/√Hz`）。
   - **4 项原 P0 全部闭环**（见 [P0_CHECKS_RESULTS.md](file:///c:/Projects/JEF2140_Noise_Ampilfer/Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md)）：
     - `U_B1`/`U_BUF` 拆封装注释已落入 `.cir`/`.asc`；
     - 共地与供电架构已定案；
     - 高 `gm`/低温/容差/开路/尾电流环/后级缓冲稳定性盲区核查全部通过（新增 `BUF_OUT → OPA843` 走线 `< 5 mm` 约束）；
     - `Direct` 直通防护结论明确：**严禁** `VIN → VIN_INT`，若保留直通必须接 `VIN_LIM → VIN_AC` 且支路串小 `PTC`（冷阻 `~4.7 Ω`），或首版直接取消。

---

### 二、接下来要做的：**将 `v12` 同步落地至 KiCad 硬件工程并完成制板前闭环**

当前 [Hardware/LNA_Test/](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/)（以及 [Hardware/LNA/](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA/)）尚未合入 `v10–v12` 的仿真改动，下一阶段主线如下：

1. **确认旧电脑草稿与目标工程**
   - 交接文档提示：**旧电脑上的 `Hardware/LNA_Test/` 曾有未提交的本地草稿未推送到远程**。开工前需先确认是否要从旧电脑拷回，还是直接以当前仓库的 [Hardware/LNA_Test/](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/) 为基线按 `v12` 同步。
   - 确认本版是否保留 `Direct` 直通支路（保留则按 `VIN_LIM → VIN_AC + PTC` 改造 [Direct.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Direct.kicad_sch)，或直接裁剪）。

2. **KiCad 原理图全面同步至 `v12`（逐页核对与修改）**
   - **供电与接地**（[Power.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Power.kicad_sch)、[MCU.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/MCU.kicad_sch)）：改为 `4S (2S+2S)` 双域独立 LDO（`±6.0 V FE` + `±5.0 V Post`，禁 `ADP7183` 直连 `2S`）；`-6V_FE` 补齐与 `+6V_FE` 对称的高频退耦；落地三者共地、上组 `2S` 微安 `3.3 V` LDO、MOS 选通 `7.0 V` 分压检测；确保无非隔离 `4S` 板载充电器共地风险，且 **MCU ADC 禁挂 `VIN_AC/VIN_INT`**。
   - **输入保护与继电器**（[Input_Net.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Input_Net.kicad_sch)、[relay_2-2.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/relay_2-2.kicad_sch)、[Direct.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Direct.kicad_sch)）：更新为 `2.2 Ω (1206抗浪涌)` + `100 Ω // G6KU-2双触点` + `2×2.2 µF CL23B + 100 nF/10 nF C0G` + `220 kΩ` + 反并联 `S1M` + 常开 `G6KU-2` + `4.7 Ω` + `BAV199`。
   - **前端与偏置**（[Composite_AMP.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Composite_AMP.kicad_sch)、[Bias.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Bias.kicad_sch)）：同步 `Rd = 1.3 kΩ`（0.1% 薄膜/MELF）、`R9/R19 = 1.15 kΩ`、`VG` 接 GND、删 `C10/C16`、`C2/C14 = 3.9 pF`、`C55/C56 = 10 pF`；`R40/R4` 预留正/负轨三焊盘跳线（供手筛 `MMBFJ309` 调 `VG`）；尾电流环 `R8 = 10 Ω` 保持不动。
   - **合路、后级与输出**（[GainNet.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/GainNet.kicad_sch)、[Filter.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/Filter.kicad_sch)）：**拆分 `U_B1` 与 `U_BUF` 为独立封装**（禁共用同一颗 `OPA1612`）；补齐三路 `470 Ω` 输入限流电阻；在 `Rf_B1`、`Rf_B2a/b` 预留并联 `Cf` 焊盘；`Clp_B2` 贴 `820 pF C0G`；核对所有 P1 BOM 约束（大封装耐压电容防偏压降容/微音、`Csum`/`Cg` 无极性 BP 电解、薄膜/MELF 选型）并在丝印标注 `OUT_10M` 直流偏置警示。
   - **原理图 ERC 验收**：修改后使用 `kicad-cli` 导出网表并跑 ERC 清零。

3. **4 层 PCB 同步与布局红线检查**（[LNA.kicad_pcb](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/LNA.kicad_pcb)）
   - 严格守住核心红线：`BUF_OUT → OPA843` 走线 `< 5 mm`（`< 3 pF`）；`VO1+/VO2+` 远离 `OUT1/OUT2`（`< 0.2 pF`）；数字/继电器回流区与高敏前端地分区后星形汇合、输入 BNC 外壳单点接机壳；约 `1.0 W` 满电 LDO 散热铺铜；完成后跑 DRC 清零并导出制板资料。

4. **MCU 控制固件同步**（[Software/](file:///c:/Projects/JEF2140_Noise_Ampilfer/Software/)）
   - 落实 `STM32G071` 上电延时 `≥ 100 ms` 再吸合常开 `R_relay`、预充结束后零压差吸合 `R_run_sw`、切换后立即进 `STOP` 停振休眠、按键唤醒与 MOS 选通 `7.0 V` 低电检测。

---

接下来你想怎么开展？比如：
1. 先告诉我**是否需要合入旧电脑的本地草稿**，以及 **首版是否保留 `Direct` 直通模式**；
2. 确认后，我可以先用 `kicad-cli` 导出当前 [Hardware/LNA_Test/LNA.kicad_sch](file:///c:/Projects/JEF2140_Noise_Ampilfer/Hardware/LNA_Test/LNA.kicad_sch) 的网表并跑一次 ERC，对照 `v12` 列出逐页、逐器件的精确修改清单。

<details><summary>思考过程（thinking）</summary>

Context and simulation sign-off reports confirm repository status at commit reference `0abb17c`. Initial checks show the hardware testing directory structure is intact, prompting a verification pass over the working tree state to ensure no untracked modifications exist before proceeding.

</details>

---
