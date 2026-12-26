# 共享 LTspice 模型库 (`Simulation/models/`)

本目录是整个工程唯一的器件模型与符号库，所有仿真版本分支共用，不再按实验文件夹重复复制。

## 重要说明
1. **已修复的绝对路径**：`BAV199.asy`、`BC847.asy`、`JFE150.asy`、`OPA2822.asy`、`OPA855.asy` 原先硬编码指向已归档的 `Simulation/LTspice/`，现已改为相对同目录的文件名。
2. **`jfex140.lib` 的版本差异**：
   - `sim/v1-supply-change`、`sim/v2-no-out4` 保留当时的 `KF=0.2e-18`；
   - `sim/v3-low-id-high-rd`、`sim/v4-psrr-measure`、`sim/v5-3branch`（及 `main`）使用 `KF=0.04e-18`。
3. **在 LTspice GUI 中打开 `.asc` 原理图前（只需配置一次）**：
   - 打开 `Settings` → `Sym. & Lib. Search Paths`；
   - 将本目录绝对路径（例如 `C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models`）加入 **Symbol Search Path** 和 **Library Search Path**。
4. **运行 `.cir` 网表**：
   - 已全部使用相对路径 `.lib ..\models\...`（测试子目录为 `..\..\..\models\...`），无需任何额外配置即可直接运行。
