# Software —— CubeMX → KiCad 符号生成报告

由 `ioc2kicad.py` 自动生成。

## 1. 数据来源

| 项 | 值 |
|---|---|
| 工程文件 | `C:\Projects\JEF2140_Noise_Ampilfer\Software\Software.ioc` |
| 器件 | **STM32G071C8Ux**（`STM32G071C(6-8-B)Ux`） |
| 封装 / 家族 | UFQFPN48 / STM32G0 |
| 订货型号 | STM32G071C8U3 |
| CubeMX 版本 | 6.18.0（器件库 DB.6.0.180） |
| 器件库 XML | `C:\Program Files\STMicroelectronics\STM32Cube\STM32CubeMX\db\mcu\STM32G071C(6-8-B)Ux.xml` |
| KiCad 符号库 | `(不依赖官方库)` |
| 基线符号 | `(synthesised from CubeMX)` |
| **生成的符号** | **`STM32G071C8Ux_Software`** |

## 2. 生成结果

| 项 | 值 |
|---|---|
| 符号库文件 | `C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\libs\project\lna_mcu.kicad_sym` |
| 引脚表 CSV | `C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\libs\project\Software_pintable.csv` |
| 符号引脚总数 | 48（与器件库一致） |
| .ioc 中已分配引脚 | 2 |
| 保留的 alternate functions | 308 条 |
| 符号体尺寸调整 | 无需调整（引脚名放得下） |

## 3. 引脚对照表（已分配）

| 脚号 | CubeMX 引脚 | CubeMX 类型 | 分配功能 | 用户标签 | 生成引脚名 | 电气类型 | 依据 | 复用功能数 |
|---:|---|---|---|---|---|---|---|---:|
| 35 | PA13 | I/O | SYS_SWDIO | — | `PA13-SYS_SWDIO` | **bidirectional** | signal:^SYS_SWDIO$ | 1 |
| 36 | PA14-BOOT0 | I/O | SYS_SWCLK | — | `PA14-BOOT0-SYS_SWCLK` | **input** | signal:^SYS_SWCLK$ | 1 |

## 4. 改动摘要

- 引脚名被改写：**0** 根（其余引脚保持官方原名）
- 电气类型被改写：**0** 根

## 5. 工作模式

**引脚工作模式**（差分对信息在这里）

| 引脚 | 模式 |
|---|---|
| PA13 | Serial_Wire |
| PA14-BOOT0 | Serial_Wire |

## 6. 自检

通过 **7** 项，警告 0 项，失败 0 项。

全部通过。

## 7. 复现命令

```powershell
python ioc2kicad.py --ioc "C:\Projects\JEF2140_Noise_Ampilfer\Software\Software.ioc" --out "C:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_Test\libs\project" --preview
```

> `.ioc` 改动后重跑一次即可让符号与 CubeMX 保持同步；
> 生成的符号是独立的（不 `extends` 官方库），KiCad 升级不会影响它。
