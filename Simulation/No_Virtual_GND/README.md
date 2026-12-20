# 新方案 `v12`（封版）：`±6.0 V FE + ±5.0 V Post` + `2×2.2 µF` + `Rbias=220k` + `2.2Ω/S1M/4.7Ω/BAV199` + `R_in_post=470Ω`

> **当前分支**：`main`（封版标签 **`sim-v12-signoff`**）  
> **额定输入保护范围**：`12 V` 全工况可靠防护（含关机态/`RUN` 态掉电反冲与 `S1M` 正向恢复滞后）+ `24 V` 偶发裕量（`48 V` 硬热插拔超出本版设计范围）。  
> **`v12` 封版与未决问题总报告**：[docs/V12_Freeze_Report.md](docs/V12_Freeze_Report.md)  
> **`v12` 前置盲区核查**：[tests/audit_v12/AUDIT_V12_RESULTS.md](tests/audit_v12/AUDIT_V12_RESULTS.md)  
> **`v12` 自包含全量 Signoff**：[tests/signoff_v12/SIGNOFF_V12_RESULTS.md](tests/signoff_v12/SIGNOFF_V12_RESULTS.md)  
> **历史封版**：[docs/V11_Freeze_Report.md](docs/V11_Freeze_Report.md) | [tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md](tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md) | [tests/signoff_v8/SIGNOFF_V8_RESULTS.md](tests/signoff_v8/SIGNOFF_V8_RESULTS.md)  
> **目录与共享库**：唯一共享模型库位于 `Simulation/models/`；废弃旧工程归档于 `Simulation/archive/LTspice_deprecated_20261219.zip`。  
> **历史演进**：`v1–v7` → `v8` (`sim-v8-baseline`) → `v9` (`sim-v9-signoff`) → `v10` (`sim-v10-dual-rail`) → `v11` (`sim-v11-signoff`) → **`v12` (`sim-v12-signoff`)**

---

## 本次 `v12` 相对 `v11` 的改动
1. **输入隔直 `Cin` 改为 `2× 2.2 µF`（法拉 `CL23B 63V` `C241J225J2SC000`）+ `100 nF + 10 nF`（合计 `4.51 µF`）**，并将 `Rbias_ac` 从 `1 MΩ` 下调至 **`220 kΩ`**（`12 V` 最差 `CL23B` 漏电 `OUT1` 失调降 `4.2×`：`+1.901 → +0.454 V`，`55 °C` 不饱和）。
2. **`R_relay` 后串联二级隔离电阻 `R_iso_in = 4.7 Ω`**：关机态 `12 V RUN` 硬插 `I_JFE` 从 `21.06 mA → 14.38 mA`（回归 `< 20 mA`），`I_BAV` 从 `0.153 A → 0.012 A`；`S1M` $V_{fr}$ 尖峰下 `I_BAV` 从 `3.24 A → 0.72 A`。`R_relay` 须选**常开** `G6KU-2`，上电延时 `≥ 100 ms` 再吸合以消除 `20–30 s` 启动恢复尾巴。
3. **三路后级同相端各串 `R_in_post = 470 Ω`（`R_in_b1 / R_in_b2 / R_in_buf`）**：无 `.loadbias` 同步/非对称上电与掉电下 `OPA1612` 输入引脚电流从 `12.65–23.41 mA` 压至 **`≤ 6.16 mA`**（留 38% 裕量）。
4. **继承 `v11` 核心基线**：双域 `±6.0 V FE + ±5.0 V Post`、`Rd = 1.3 kΩ`、两级钳位 `R_lim_in = 2.2 Ω + S1M + BAV199`、移除 `C10/C16`、`C2/C14 = 3.9 pF`、`C55/C56 = 10 pF`。

---

## `v12` 实测核心指标（LTspice `24.1.0`, `solver=alt`, 真实负载）
- **`.cir` 与 `.asc → .net` 增益完全一致**（10 位小数，`Rs = 0 Ω`）：
  - `OUT_100K`：`70.0015 dB`（`3.38 Hz – 98.0 kHz`）
  - `OUT_1M`：`69.9995 dB`（`5.21 Hz – 0.901 MHz`）
  - `OUT_10M`（`50 Ω` 端接）：**`52.3652 dB`**（`Rs=0`）/ **`52.3632 dB`**（`Rs=50 Ω`），`f_hi = 11.682 / 11.504 MHz`，`10 MHz = -1.486 / -1.556 dB`，`pkMid = +0.006 dB`，`pkHF[30–300M] = -26.75 dB`。
- **`|Z_in| @ 10 Hz`**：**`215.07 kΩ`**。
- **Tian 稳定性（通道 1，`100 Hz – 300 MHz`）**：`T@1kHz = 88.98 dB`（自检差 `-0.206 dB`），`UGF = 11.349 MHz`，**`PM = 48.80°`**，无 `-180°` 穿越；`100 µV` 阶跃 `OS = 7.14%`、`t_r = 32.50 ns`。
- **工艺角（`NOM / M1 / M2 / M3`）**：`Vds ≥ 1.1314 V`、`U5 CM ≥ +0.6632 V`、`U1 CM = +2.5185 V`、`PM = 47.98°–54.05°`。
- **无 `.loadbias` 上/掉电 `OPA1612` 灌流**：`B1` `5.93 / 5.35 / 1.86 mA`、`B2` `6.16 / 6.16 / 6.16 mA`、`B4` `5.94 / 5.92 / 6.08 mA`（均 `< ±10 mA`）。
- **输入等效噪声 `e_n,in`（`Rs = 0 Ω`, `nV/√Hz`）**：
  - 模型 `KF = 0.04e-18`：`OUT_100K` `1 Hz = 10.017` | `10 Hz = 1.687` | **`100 kHz = 1.276`** | `10 MHz = 1.292`；`OUT_10M` `1 Hz = 10.853` | `10 Hz = 1.770` | **`100 kHz = 1.277`** | `10 MHz = 1.294`。
  - TI `SLPS730` 校准 `KF = 2.6e-18`：`OUT_100K` `1 Hz = 12.074` | **`10 Hz = 2.696`** | **`100 kHz = 1.276`**；`OUT_10M` `1 Hz = 12.775` | **`10 Hz = 2.749`** | **`100 kHz = 1.277`**。
- **四轨输入参考 `PSRR`（`OUT_10M`, `dB`）**：

| 电源轨 | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`+6V_FE`** | `128.3` | `113.5` | `96.9` | `76.9` | `56.9` | `36.7` |
| **`-6V_FE`** | `139.6` | `120.2` | `100.2` | `80.2` | `60.1` | `38.7` |
| **`+5V_POST`** | `117.4` | `116.9` | `106.2` | `86.5` | `66.6` | `50.7` |
| **`-5V_POST`** | `146.8` | `130.5` | `110.6` | `90.6` | `70.6` | `52.9` |

- **大信号与过载**（`Rs = 50 Ω`）：`3.5 mVpk @ 10 kHz` `OUT_10M ∈ [-1.4314, +1.4743] V`；`1 Vpk @ 10 kHz` `VSUM ∈ [-4.100, +4.063] V`。

---

## 文件说明
- `New_3Branch_100k_1M_10M.asc` / `.cir`：`v12` 主原理图与主网表。
- `New_3Branch_with_7V_RC_Filter.cir`：`v12` `+6V_FE` `PSRR+` 测试网表（沿用原文件名保持兼容性）。
- `New_3Branch_Noise_Breakdown.cir`：`v12` 噪声拆解网表（默认观察 `OUT_10M`）。
- `pm6_pm5_bias_named.txt`：`v10–v12` 通用具名节点偏置文件（`3V_VGND_3Branch_bias_named.txt` 仅留作 `v9` 历史复现）。
- `tests/audit_v12/`：`v12` 前置盲区核查（`#2` 输入钳位 4 盲区 + `#3` 无初值上电斜坡/灌流）。
- `tests/signoff_v12/`：`v12` 自包含全量 Signoff 回归（直接读取 `v12` 主网表）。
- `tests/input_clamp_v11/`、`tests/comp_v11/`、`tests/rail_pm6_pm5/`：历史验证归档。
