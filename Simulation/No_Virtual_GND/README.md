# 新方案 `v13`（当前定版标签 `sim-v13-signoff`）：`v12` + 5 项 P0 加固 + 2 项 P1 打磨优化

> **当前状态**：`v13` 已通过自包含全量 Signoff 与 `.asc ↔ .cir` 精确一致校验（`0.000e+00 dB`），已在本地提交并打标签 **`sim-v13-signoff`**（暂未推送远程）。  
> **额定输入保护范围**：`12 V` 全工况可靠防护（含关机态/`RUN` 态掉电反冲与 `S1M` 正向恢复滞后）+ `24 V` 偶发裕量（`48 V` 硬热插拔超出本版设计范围）。  
> **`v13` 封版总报告**：[docs/V13_Freeze_Report.md](docs/V13_Freeze_Report.md)  
> **`v13` 封版后上板准备（SHG 补偿闭环 + BOM 瘦身 P0/P1）**：[docs/V13_PostSignoff_BoardPrep_Report.md](docs/V13_PostSignoff_BoardPrep_Report.md)  
> **🔴 阻塞画板：OPA843 差分输入低温超绝对最大值（定版自带隐患 + 钳位修法）**：[docs/V13_ColdTemp_AbsMax_Hazard.md](docs/V13_ColdTemp_AbsMax_Hazard.md)  
> **精简审查（防御性堆料反向验证，只读分析未改动仿真）**：[docs/V13_Simplification_Review.md](docs/V13_Simplification_Review.md)  
> **`v1 → v13` 迭代汇总与进度**：[docs/Iteration_Summary_v1_to_v13.md](docs/Iteration_Summary_v1_to_v13.md)  
> **`v1 → v9` 会话复盘与问题总结**：[docs/Session_Retrospective_v1_to_v9.md](docs/Session_Retrospective_v1_to_v9.md)  
> **`v13` 自包含全量 Signoff**：[tests/signoff_v13/SIGNOFF_V13_RESULTS.md](tests/signoff_v13/SIGNOFF_V13_RESULTS.md)  
> **`v13` P1 包络与 BOM 红线**：[tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md](tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)  
> **历史封版**：[docs/V12_Freeze_Report.md](docs/V12_Freeze_Report.md) | [tests/signoff_v12/SIGNOFF_V12_RESULTS.md](tests/signoff_v12/SIGNOFF_V12_RESULTS.md) | [docs/V11_Freeze_Report.md](docs/V11_Freeze_Report.md) | [tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md](tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md) | [tests/signoff_v8/SIGNOFF_V8_RESULTS.md](tests/signoff_v8/SIGNOFF_V8_RESULTS.md)  
> **目录与共享库**：唯一共享模型库位于 `Simulation/models/`；废弃旧工程归档于 `Simulation/archive/LTspice_deprecated_20261219.zip`。  
> **历史演进**：`v1–v7` → `v8` (`sim-v8-baseline`) → `v9` (`sim-v9-signoff`) → `v10` (`sim-v10-dual-rail`) → `v11` (`sim-v11-signoff`) → `v12` (`sim-v12-signoff`) → **`v13` (`sim-v13-signoff`)**

---

## 本次 `v13` 相对 `v12` 的 5 项 P0 加固 + 2 项 P1 打磨优化
1. **`U1 / U15` 关机防倒灌**：串联 `R_in_u1/u15 = 1 kΩ` 并就近加 `C_u1_inp / C_u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`（`±6V_FE` `1 ms` 掉电总引脚电流 `105.61 → 4.00 mA`，`Tian U1 PM` 保持 `87.53°`）。
2. **`U_B2b` 级联输入限流**：`B2a_OUT → U_B2b IN+` 串联 `R_in_b2b = 680 Ω`（`10 mV / 1 Vpk` 灌流 `24.43 / 35.55 → 3.60 / 5.97 mA`）。
3. **`OPA843` 差分输入钳位**：`BUF_OUT → U_B3 IN+` 串联 `R_in_b3 = 220 Ω` + 反并联 `BAV99`（`1 Vpk` `|V_id(OPA843)|` `3.19 → 0.8859 V`，`I(R_in_b3) ≤ 10.41 mA`，`3.5 mVpk` `THD = 0.000000%`）。
4. **环内有源滤波落地**：`Cf_B1 = 120 pF / Clp_B1 = 5.6 nF`（`103.00 kHz`）、`Cf_B2a = 82 pF / Cf_B2b = 100 pF / Clp_B2 = 390 pF`（`0.986 MHz`），带外 `500 kHz / 1 MHz / 5 MHz` 开关纹波零削波。
5. **四轨对称阻尼铁氧体磁珠（`±6V_FE` + `±5V_POST`）**：替换未仿真的 `-6V_FE 15 Ω` 建议并同步覆盖后级双轨；压降 `6.35 / 6.09 / 8.73 / 8.63 mV`、传递峰化 `≤ -0.0000 dB`、`10 MHz` 四轨 `PSRR` 飙升至 **`94.7 / 96.6 / 108.5 / 110.8 dB`**。
6. **`R_in_b1 / R_in_b2` 复用 `680 Ω`**：与 `R_in_b2b` 同料号（`R_in_buf` 维持 `470 Ω`），极端 `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）下 `I_b1 / I_b2` 由 `10.99 / 11.57 mA` 压至 **`8.36 / 8.92 mA`**（全 `< 10 mA` ✅）。

---

## `v13` 实测核心指标（LTspice, `solver=alt`, 真实负载）
- **`.cir` 与 `.asc → .net` 精确一致**（最大差 **`0.000e+00 dB`**）：
  - `OUT_100K`：`70.0002 dB`（`3.39 Hz – 103.00 kHz`）
  - `OUT_1M`：`69.9981 dB`（`5.21 Hz – 0.986 MHz`）
  - `OUT_10M`（`50 Ω` 端接）：**`52.3639 / 52.3618 dB`**，`f_hi = 11.947 / 11.727 MHz`（`Rs = 0 / 50 Ω`），`10 MHz = -1.416 / -1.489 dB`，`pkMid = +0.001 dB`，`pkHF = -26.15 dB`。
- **`|Z_in| @ 10 Hz`**：**`215.07 kΩ`**；`100 µV` 阶跃 `OS = 5.76%`、`t_r = 31.72 ns`。
- **全部 7 路 Tian 稳定性**：`U5 = 49.34°`、`U1 = 87.53°`、`U_BUF = 46.36°`、`U_B1 = 68.58°`、`U_B2a = 71.34°`、`U_B2b = 71.60°`、`U_B3 = 83.73° (GM = 22.45 dB)`。
- **工艺角（`NOM / M1 / M2 / M3`）**：`PM = 48.52°–54.53°`，`pkMid ≤ +0.001 dB`。
- **无 `.loadbias` 上电与全工况掉电灌流（`B1–B7`）**：全部 `≤ 6.78 mA`（`I_U1/U15 ≤ 4.00 mA`，均 `< ±10 mA`）。
- **输入等效噪声 `e_n,in`（`Rs = 0 Ω`, `nV/√Hz`）**：
  - 模型 `KF = 0.04e-18`：`OUT_100K` `10 Hz = 1.688` | **`100 kHz = 1.277`**；`OUT_10M` `10 Hz = 2.011` | **`100 kHz = 1.278`** | `10 MHz = 1.295`。
  - TI `SLPS730` 校准 `KF = 2.6e-18`：`OUT_100K` **`10 Hz = 2.697`** | **`100 kHz = 1.278`**；`OUT_10M` **`10 Hz = 2.910`** | **`100 kHz = 1.278`** | `10 MHz = 1.295`。
- **四轨输入参考 `PSRR`（`OUT_10M`, `dB`, `NOM / M1`）**：

| 电源轨 | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`+6V_FE`** | `128.2 / 110.2` | `113.6 / 114.4` | `97.7 / 97.7` | `86.1 / 86.1` | `85.2 / 85.2` | **`94.7 / 94.6`** |
| **`-6V_FE`** | `139.4 / 109.0` | `120.2 / 124.1` | `100.9 / 100.9` | `89.3 / 89.3` | `88.3 / 88.3` | **`96.6 / 96.5`** |
| **`+5V_POST`** | `114.7 / 114.7` | `114.5 / 114.5` | `106.6 / 106.6` | `95.5 / 95.5` | `94.7 / 94.7` | **`108.5 / 108.5`** |
| **`-5V_POST`** | `146.7 / 146.7` | `130.5 / 130.5` | `111.3 / 111.3` | `99.6 / 99.6` | `98.8 / 98.8` | **`110.8 / 110.8`** |

- **大信号与过载**（`Rs = 50 Ω`）：`3.5 mVpk @ 10 kHz` `OUT_10M ∈ [-1.4336, +1.4715] V`（`THD = 0.000000%`）；`1 Vpk @ 10 kHz` `I(R_in_b2b) = 5.97 mA`、`I(R_in_b3) = 10.41 mA`、`|V_id(OPA843)| = 0.8859 V`、`±6V_FE_FILT` 弹跳 `≤ 11.5 mVpp`、`±5V_POST_FILT` 弹跳 `≤ 26.8 mVpp`；极端 `Csum` 翻转 `I_b1 = 8.36 mA`、`I_b2 = 8.92 mA`、`I_buf = 4.32 mA`、`I_b2b = 7.70 mA`、`|V_id(OPA843)| = 1.1871 V`。

---

## 文件说明
- `New_3Branch_100k_1M_10M.asc` / `.cir`：`v13` 主原理图与主网表。
- `New_3Branch_with_7V_RC_Filter.cir`：`v13` `+6V_FE` `PSRR+` 测试网表（沿用原文件名保持兼容性）。
- `New_3Branch_Noise_Breakdown.cir`：`v13` 噪声拆解网表（默认观察 `OUT_10M`）。
- `pm6_pm5_bias_named.txt`：`v13` 具名节点偏置文件（`3V_VGND_3Branch_bias_named.txt` 仅留作 `v9` 历史复现）。
- `tests/signoff_v13/`：`v13` 自包含全量 Signoff 回归（直接读取 `v13` 主网表）。
- `tests/p1_envelope_v13/`：`v13` P1 包络仿真与 BOM 选型红线。
- `tests/audit_v12/`、`tests/signoff_v12/`、`tests/p0_stability_direct/`：`v12` 验证归档。
- `tests/input_clamp_v11/`、`tests/comp_v11/`、`tests/rail_pm6_pm5/`：历史验证归档。
- `tests/shg_c55_v13/`：`v13` 封版后 SHG 极端批次补偿扫参与 C55=22p 兜底闭环（7 路 Tian + 噪声 + 阶跃）。
- `tests/bom_slim_v13/`：`v13` 封版后 BOM 瘦身 P0（Csum 47µF）/ P1（钽→X7R+0.47Ω 阻尼）改前/改后对照。
- `tests/p3_fix_v13/`：**OPA843 低温超 abs-max 隐患复现 + 5 条修复路径扫参 + 跨输入钳位全验证**（含 P2/P3 BOM 瘦身验证）。
- `tests/simplify_v13/`：**精简审查：14 个删元件变体（信号侧）+ 去耦 PSRR 验证（电源侧）**，识别死重与吃性能的冗余。
