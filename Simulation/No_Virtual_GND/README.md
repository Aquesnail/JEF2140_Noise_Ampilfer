# 新方案 `v10`（双域对称供电封版）：`±6.0 V` 前端 + `±5.0 V` 后级 + 手筛 `MMBFJ309`

> **当前分支**：`main`（标签 **`sim-v10-dual-rail`**）  
> **`v10` 双域供电验证报告**：[tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md](tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md)  
> **`v8/v9` 终检验收报告**：[tests/signoff_v8/SIGNOFF_V8_RESULTS.md](tests/signoff_v8/SIGNOFF_V8_RESULTS.md)  
> **评估报告与曲线**：[docs/LNA_Evaluation_Report.md](docs/LNA_Evaluation_Report.md)  
> **目录与共享库**：唯一共享模型库位于 `Simulation/models/`；废弃旧工程归档于 `Simulation/archive/LTspice_deprecated_20261219.zip`。  
> **历史演进**：`v1–v5` → `v6` → `v7` → `v8` (`sim-v8-baseline`) → `v9` (`sim-v9-signoff`) → **`v10` (`sim-v10-dual-rail`)**

---

## 本次 `v10` 相对 `v9` 的改动
1. **供电轨重构为 `4S`（`2S+2S`）居中抽头纯电池 → 双域独立 LDO**：
   - 前端：`+6V_FE / -6V_FE`（移除旧悬空电源 `V1 +10V`）；`Rfilt_6V = 15 Ω` + `22 µF (Rser=20 mΩ, Lser=2 nH) // 100 nF // 10 nF` 退耦。
   - 后级：`+5V_POST / -5V_POST`（独立 LDO 域，`OPA843` 总压差 `10.0 V` 对称留 `2.0 V` 裕量，且模型回归准确）。
   - 模拟总静态功耗 **`0.643 W`**（净地电流仅 **`+1.51 mA`**，`2S+2S` 充放电高度均衡）。
2. **前端偏置与共模裕量优化**：
   - 漏极电阻 `R6/R7/R14/R17`：`1.5 kΩ` → **`1.3 kΩ`**（`VO1± = 3.321 V`，`U5` 共模裕量 `+0.679 V`）。
   - 尾电流源：`R9/R19 = 1.15 kΩ`、`R10/R20 = 7.5 kΩ`、`R11/R21 = 4.53 kΩ`、`C3/C11 = 22 µF (Rser=20 mΩ, Lser=2 nH)` 接 `-6V_FE`；`N016 = -1.482 V`，**`U1/U15` 共模下限裕量从 `0.20 V` 提至 `2.519 V`（`12.6×`）**，`Vce(U4) = 2.073 V`。
   - Cascode 栅偏置：`R40/R4 = 10 kΩ`（接 `6V_JFET`）、`R39/R3 = 1 kΩ`（接 `GND`），**`C24/C1 = 15 µF (Rser=20 mΩ, Lser=2 nH)` 改接 `GND (0)`** 消除负轨纹波注入（`VG = +0.533 V`，`Vds(U2) = 1.375 V`, `Vds(JF1) = 1.355 V`）。量产按手筛 `MMBFJ309` 实测均值选贴 `R39/R40`。
3. **补齐 `Csum1/2` 真实 ESR 与 `50 Ω` 默认端接**：
   - `Csum1/2`: `220 µF, Rser=50 mΩ, Lser=20 nH`；`Csum1c/2c`: `100 nF, Rser=20 mΩ, Lser=1 nH`。
   - 主 `.cir` 与 `.asc` 正式启用 `Rload_10M = 50R`（避免 LTspice 24.1.0 优化掉悬空 `OUT_10M` 节点导致 `.meas`/`.noise` 失败）。
4. **更新 `v10` 具名节点偏置文件**：[pm6_pm5_bias_named.txt](pm6_pm5_bias_named.txt)（`3V_VGND_3Branch_bias_named.txt` 保留供 `v9` 历史复现）。

---

## `v10` 实测核心指标（LTspice 24.1.0，`solver=alt`）
- **`.cir` 与 `.asc → .net` 完全一致**：`gain_100k = 70.00 dB`、`gain_1m = 70.00 dB`、`gain_10m = 52.37 dB`（`50 Ω` 端接，`10 MHz = 51.63 dB / -0.73 dB`，`pk[100k–30M] = +0.00 dB`，`pk[30–100M] = -26.42 dB`）。
- **输入等效噪声 `e_n,in`（`nV/√Hz`, `R_s = 0 Ω`）**：
  - 仓内 `KF`：`OUT_100K/1M` `10 Hz = 1.349` | `100 kHz = 1.228` | `10 MHz = 1.246`；`OUT_10M` `10 Hz = 1.452` | `100 kHz = 1.229` | `10 MHz = 1.248`。
  - 手册 `KF = 2.6e-18`（TI `SLPS730` 对齐）：`OUT_100K` `10 Hz = 2.499`、`OUT_10M` `10 Hz = 2.556`（白噪平台不变）。
- **四轨输入参考 `PSRR`（`OUT_10M`, `dB`）**：

| 电源轨 | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`+6V_FE`** | `128.0` | `113.4` | `96.8` | `76.9` | `56.8` | `35.4` |
| **`-6V_FE`** | `139.7` | `120.2` | `100.2` | `80.2` | `60.1` | `37.4` |
| **`+5V_POST`** | `117.4` | `116.9` | `106.2` | `86.5` | `66.6` | `51.5` |
| **`-5V_POST`** | `146.8` | `130.5` | `110.6` | `90.6` | `70.6` | `53.6` |

- **手筛 `MMBFJ309` 工艺角**：`M1`（`C3` 失配）与 `M2`（整批 `Vto=-3.5 V` 调 `VG=-0.595 V`）均保持 `Vds ≥ 1.14 V`、峰化 `+0.00 dB`、`PSRR- @ 100 Hz = 109.0 / 123.8 dB`。
- **`OUT_10M` 阶跃与摆幅**：`100 µV` 阶跃过冲 `+9.1%`（`50 Ω`）/ `+10.0%`（`115 pF`）；`3.5 mVpk` 正弦输入对称输出 `[-1.436, +1.471] V`（手册线性上限 `±1.525 Vpk`）。

---

## 文件说明
- `New_3Branch_100k_1M_10M.asc` / `.cir`：`v10` 主原理图与主网表（含 `Rload_10M = 50R`）。
- `New_3Branch_with_7V_RC_Filter.cir`：`v10` `+6V_FE` `PSRR+` 测试网表（沿用原文件名保持兼容性）。
- `New_3Branch_Noise_Breakdown.cir`：`v10` 噪声拆解网表（默认观察 `OUT_10M`）。
- `pm6_pm5_bias_named.txt`：`v10` 专用具名节点偏置文件（`3V_VGND_3Branch_bias_named.txt` 仅留作 `v9` 历史复现）。
- `tests/rail_pm6_pm5/`：`v10` 双域供电验证脚本与完整报告。
