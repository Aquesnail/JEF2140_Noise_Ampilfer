# Simulation Feasibility Analysis And Critique

- 会话 ID：`49cedb02-56c5-4fa1-8c2f-893263215272`
- 工作区：`["file:///c%3A/Projects/JEF2140_Noise_Ampilfer"]`
- 最后修改：`2026-12-21 03:58:15.0667794+00:00`
- 步数：`60`
- 来源文件：`transcript_full.jsonl`

---

## 步骤 0 — 用户  <sub>2026-12-20T17:16:25Z</sub>

<USER_REQUEST>
读一下项目，从仿真层面分析可行性，尽可能的挑刺
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-20T12:16:25-05:00.
</ADDITIONAL_METADATA>
<USER_SETTINGS_CHANGE>
The user changed setting `Model Selection` from None to Claude Opus 5.5 (High). No need to comment on this change if the user doesn't ask about it. If reporting what model you are, please use a human readable name instead of the exact string.
</USER_SETTINGS_CHANGE>


---

## 步骤 1 — Gemini  <sub>2026-12-20T17:16:25Z</sub>

<details><summary>思考过程（thinking）</summary>

I need to look over the project and judge its feasibility from a simulation standpoint, picking at every detail I can find. I'll begin by exploring it, and first I'll read the kicad-workflow skill since it applies here.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "C:\\Users\\GoodUser\\.gemini\\config\\plugins\\kicad-toolkit\\skills\\kicad-workflow\\SKILL.md"
}
``````

</details>
<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "Get-ChildItem -Recurse -File | Where-Object { $_.FullName -notmatch '\\\\.git\\\\' } | Select-Object @{n='Path';e={$_.FullName.Substring((Get-Location).Path.Length+1)}}, Length | Format-Table -AutoSize | Out-String -Width 300",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Project file listing"
}
``````

</details>

---

## 步骤 2 — 工具输出  <sub>2026-12-20T17:16:32Z</sub>

``````
Created At: 2026-12-20T12:16:32-05:00
Completed At: 2026-12-20T12:16:33-05:00
Showing lines 1-61 of 61
1: ---
2: name: kicad-workflow
3: description: >-
4:   Use this skill when inspecting, validating, exporting, or modifying KiCad 10
5:   schematics (.kicad_sch), PCBs (.kicad_pcb), footprints (.kicad_mod/.pretty),
6:   or running ERC/DRC, BOM/Gerber/STEP exports, and live KiCad 10 IPC API
7:   operations.
8: ---
9: 
10: # KiCad 10 Workflow
11: 
12: Use the `kicad-toolkit` MCP tools (`kicad_*`) and `kicad-cli` exports first when
13: working on KiCad 10 projects; reserve direct S-expression file inspection for
14: targeted line ranges (e.g., edits, footprint geometry, or specific ERC hits).
15: 
16: ## 1. Choose Headless CLI vs Live IPC
17: 
18: - **Use `kicad-cli` tools (`kicad_sch_erc`, `kicad_pcb_drc`, `kicad_pcb_stats`,
19:   `kicad_pcb_export_manufacturing`, `kicad_sch_export_bom`, `kicad_fp_export_svg`,
20:   `kicad_fp_upgrade`)** whenever the task is validation, reporting, footprint
21:   conversion/SVG preview, or manufacturing export. These work even when KiCad
22:   GUI is closed.
23: - **Use `kicad_live_*` tools** when KiCad 10 is open with IPC API enabled
24:   (**Preferences -> Scripting -> Enable IPC API**) and the user wants to inspect
25:   or adjust the live board canvas.
26: - Check `kicad_live_status` first before chaining multiple `kicad_live_*` calls.
27: 
28: ## 2. Standard Verification Flow
29: 
30: 1. Inspect the project layout (`*.kicad_pro`, root `*.kicad_sch`, `*.kicad_pcb`,
31:    `sym-lib-table`, `fp-lib-table`, and any project `README.md` or `.ioc` sync
32:    scripts).
33: 2. For **schematic review / audit**:
34:    - Run `kicad_sch_erc` on the root `.kicad_sch` to collect ERC errors/warnings.
35:    - Export a compact netlist via `kicad-cli` (`sch export netlist --format kicadxml -o <netlist.xml> <root.kicad_sch>`)
36:      into a scratch path and analyze connectivity, component values, footprints,
37:      and MCU pin mappings (cross-checking `.ioc` if present) directly from the
38:      netlist—avoid reading full `.kicad_sch` files or launching subagents over
39:      raw schematic S-expressions.
40:    - Only read targeted slices of `.kicad_sch`, `.kicad_sym`, or `.kicad_mod`
41:      files when verifying a specific anomaly (such as pin electrical types,
42:      footprint pad numbering, or exact ERC coordinates).
43: 3. Run `kicad_pcb_drc` with `schematic_parity=True` on the `.kicad_pcb` to verify
44:    clearance, unconnected nets, and schematic-to-PCB parity.
45: 4. For footprint work:
46:    - Author or edit `.kicad_mod` S-expression text carefully, or import/upgrade
47:      with `kicad_fp_upgrade`.
48:    - Run `kicad_fp_export_svg` and inspect the exported SVGs (or convert/view)
49:      to verify pad numbering, pin 1 marker, silkscreen clearance, and courtyard.
50: 
51: ## 3. Manufacturing Export Flow
52: 
53: 1. Confirm `kicad_sch_erc` and `kicad_pcb_drc` have zero unresolved errors.
54: 2. Run `kicad_pcb_export_manufacturing` (with `include_step=True` if 3D STEP is
55:    requested) and `kicad_sch_export_bom` into a clean output folder.
56: 3. Report exact output file paths and any warnings from `kicad-cli`.
57: 
58: ## References
59: 
60: - See [kicad_cli_10.md](./references/kicad_cli_10.md) for verified KiCad 10.0.7
61:   CLI subcommands and common flags.
``````


---

## 步骤 3 — 工具输出  <sub>2026-12-20T17:16:32Z</sub>

``````
Created At: 2026-12-20T12:16:32-05:00
Completed At: 2026-12-20T12:16:34-05:00
The tool's output was truncated due to being too long. You can find the full output in a file at file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/.system_generated/steps/3/output.txt.

Here is a preview with the middle of the output truncated:
Command exited with code 0.

Command output:

Path                                                                                                                    Length
----                                                                                                                    ------
.gitignore                                                                                                                 994
clean-ignored.bat                                                                                                        10483
HANDOFF_CONTEXT.md                                                                                                       13028
Hardware\LNA\Bias.kicad_sch                                                                                              93378
Hardware\LNA\Composite_AMP.kicad_sch                                                                                    115159
Hardware\LNA\Filter.kicad_sch                                                                                            70651
Hardware\LNA\fp-lib-table                                                                                                  184
Hardware\LNA\GainNet.kicad_sch                                                                                           72892
Hardware\LNA\Input_Net.kicad_sch                                                                                         68091
Hardware\LNA\LNA.kicad_pcb                                                                                                2129
Hardware\LNA\LNA.kicad_prl                                                                                                2290
Hardware\LNA\LNA.kicad_pro                                                                                               18437
Hardware\LNA\LNA.kicad_sch                                                                                              131717
Hardware\LNA\MCU.kicad_sch                                                                                               30503
Hardware\LNA\Power.kicad_sch                                                                                            445034
Hardware\LNA\relay_2-2.kicad_sch                                                                                         39143
Hardware\LNA\sym-lib-table                                                                                                 197
Hardware\LNA\libs\lcsc\3dmodels\C113632.step                                                                           3277159
Hardware\LNA\libs\lcsc\3dmodels\C113632.wrl                                                                             450890
Hardware\LNA\libs\lcsc\3dmodels\C124619.step                                                                           1790237
Hardware\LNA\libs\lcsc\3dmodels\C124619.wrl                                                                             119009
Hardware\LNA\libs\lcsc\3dmodels\C12740.step                                                                            2773949
Hardware\LNA\libs\lcsc\3dmodels\C12740.wrl                                                                              310328
Hardware\LNA\libs\lcsc\3dmodels\C2832094.step                                                                          3113093
Hardware\LNA\libs\lcsc\3dmodels\C2832094.wrl                                                                            218099
Hardware\LNA\libs\lcsc\3dmodels\C53330308.step                                                                         1647147
Hardware\LNA\libs\lcsc\3dmodels\C53330308.wrl                                                                            66866
Hardware\LNA\libs\lcsc\3dmodels\C54560861.step                                                                         1451218
Hardware\LNA\libs\lcsc\3dmodels\C54560861.wrl                                                                            41104
Hardware\LNA\libs\lcsc\3dmodels\C54560862.step                                                                         1451218
Hardware\LNA\libs\lcsc\3dmodels\C54560862.wrl                                                                            41104
Hardware\LNA\libs\lcsc\3dmodels\C58012.step                                                                            2773949
Hardware\LNA\libs\lcsc\3dmodels\C58012.wrl                                                                              310328
Hardware\LNA\libs\lcsc\footprints.pretty\C113632_SOT-23-6_L2_9-W1_6-P0_95-LS2_8-BR.kicad_mod                              1866
Hardware\LNA\libs\lcsc\footprints.pretty\C124619_RES-ADJ-SMD_3313J-1.kicad_mod                                            1987
Hardware\LNA\libs\lcsc\footprints.pretty\C12740_SOT-23-3_L2_9-W1_3-P1_90-LS2_4-BR.kicad_mod                               1776
Hardware\LNA\libs\lcsc\footprints.
<truncated 157459 of 167349 bytes from the middle of the output>
al_rtc.c                                                            69003
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_rtc_ex.c                                                         61090
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_smartcard.c                                                     127230
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_smartcard_ex.c                                                   16539
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_smbus.c                                                         100937
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_smbus_ex.c                                                        8371
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_spi.c                                                           147774
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_spi_ex.c                                                          3145
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_tim.c                                                           262915
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_timebase_rtc_alarm_template.c                                    13607
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_timebase_rtc_wakeup_template.c                                   11815
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_timebase_tim_template.c                                           7367
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_tim_ex.c                                                        101991
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_uart.c                                                          169977
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_uart_ex.c                                                        40181
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_usart.c                                                         137433
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_usart_ex.c                                                       16354
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_hal_wwdg.c                                                           15646
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_adc.c                                                             34886
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_comp.c                                                            10242
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_crc.c                                                              2569
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_crs.c                                                              2126
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_dac.c                                                             13216
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_dma.c                                                             15488
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_exti.c                                                            11715
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_gpio.c                                                            10124
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_i2c.c                                                              8018
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_lptim.c                                                           10146
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_lpuart.c                                                          12925
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_pwr.c                                                              2181
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_rcc.c                                                             43380
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_rng.c                                                              4066
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_rtc.c                                                             31051
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_spi.c                                                             21725
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_tim.c                                                             55531
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_ucpd.c                                                             5436
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_usart.c                                                           20270
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_usb.c                                                             42709
Software\Drivers\STM32G0xx_HAL_Driver\Src\stm32g0xx_ll_utils.c                                                           22206




``````

退出码：`0`


---

## 步骤 4 — Gemini  <sub>2026-12-20T17:16:36Z</sub>

**工具调用（2）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "Get-ChildItem -Recurse -File | Where-Object { $_.FullName -notmatch '\\\\.git\\\\|Drivers|3dmodels|\\.pretty|Middlewares' } | ForEach-Object { $_.FullName.Substring((Get-Location).Path.Length+1) + \"  \" + $_.Length }",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Filtered file listing"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\HANDOFF_CONTEXT.md"
}
``````

</details>

---

## 步骤 5 — 工具输出  <sub>2026-12-20T17:16:41Z</sub>

``````
Created At: 2026-12-20T12:16:41-05:00
Completed At: 2026-12-20T12:16:45-05:00
Command exited with code 0.

Command output:
.gitignore  994
clean-ignored.bat  10483
HANDOFF_CONTEXT.md  13028
Hardware\LNA\Bias.kicad_sch  93378
Hardware\LNA\Composite_AMP.kicad_sch  115159
Hardware\LNA\Filter.kicad_sch  70651
Hardware\LNA\fp-lib-table  184
Hardware\LNA\GainNet.kicad_sch  72892
Hardware\LNA\Input_Net.kicad_sch  68091
Hardware\LNA\LNA.kicad_pcb  2129
Hardware\LNA\LNA.kicad_prl  2290
Hardware\LNA\LNA.kicad_pro  18437
Hardware\LNA\LNA.kicad_sch  131717
Hardware\LNA\MCU.kicad_sch  30503
Hardware\LNA\Power.kicad_sch  445034
Hardware\LNA\relay_2-2.kicad_sch  39143
Hardware\LNA\sym-lib-table  197
Hardware\LNA\libs\lcsc\symbols\lcsc_imported.kicad_sym  32902
Hardware\LNA_Test\Bias.kicad_sch  97998
Hardware\LNA_Test\Composite_AMP.kicad_sch  141226
Hardware\LNA_Test\Direct.kicad_sch  20472
Hardware\LNA_Test\Filter.kicad_sch  70651
Hardware\LNA_Test\fp-lib-table  184
Hardware\LNA_Test\GainNet.kicad_sch  74050
Hardware\LNA_Test\IN1_HighFreq.kicad_sch  41345
Hardware\LNA_Test\IN2_LowFreq.kicad_sch  47059
Hardware\LNA_Test\Input_Net.kicad_sch  68091
Hardware\LNA_Test\ioc2kicad.json  40
Hardware\LNA_Test\LNA.kicad_pcb  2129
Hardware\LNA_Test\LNA.kicad_prl  2290
Hardware\LNA_Test\LNA.kicad_pro  18676
Hardware\LNA_Test\LNA.kicad_sch  78130
Hardware\LNA_Test\MCU.kicad_sch  46733
Hardware\LNA_Test\Power.kicad_sch  420632
Hardware\LNA_Test\relay_2-2.kicad_sch  38185
Hardware\LNA_Test\sym-lib-table  310
Hardware\LNA_Test\sym-lib-table.bak-before-fix-20261201-211607  292
Hardware\LNA_Test\sym-lib-table.bak-before-ioc2kicad  197
Hardware\LNA_Test\libs\lcsc\symbols\lcsc_imported.kicad_sym  32902
Hardware\LNA_Test\libs\project\lna_mcu.kicad_sym  30172
Hardware\LNA_Test\libs\project\Software_pintable.csv  1230
Hardware\LNA_Test\libs\project\Software_report.md  2334
Hardware\LNA_Test\libs\project\STM32G071C8Ux_Software_preview.png  139604
Hardware\LNA_Test\libs\project\STM32G071C8Ux_Software_unit1.svg  200785
Simulation\archive\LTspice_deprecated_20261219.zip  258662
Simulation\models\BAV199.asy  373
Simulation\models\BAV199.lib  335
Simulation\models\BC847.asy  355
Simulation\models\BC847.txt  1559
Simulation\models\BCM847.lib  1529
Simulation\models\BCM847DS.asy  494
Simulation\models\JFE150.asy  488
Simulation\models\jfe150.lib  4335
Simulation\models\JFEx140.asy  487
Simulation\models\jfex140.lib  2543
Simulation\models\OPA161x.asy  490
Simulation\models\OPA161x.LIB  17278
Simulation\models\OPA2822.asy  484
Simulation\models\opa2822.txt  3994
Simulation\models\OPA843.asy  489
Simulation\models\OPA843.LIB  4256
Simulation\models\OPA843_LT2410.lib  4311
Simulation\models\OPA843_LTC_probe.lib  4546
Simulation\models\OPA855.asy  490
Simulation\models\opa855_a.lib  11106
Simulation\models\OPAx202.asy  490
Simulation\models\OPAx202.LIB  17529
Simulation\models\OPAx211A.asy  492
Simulation\models\OPAx211A.LIB  18486
Simulation\models\README.md  1126
Simulation\models\TPH2501.mdl  1711
Simulation\models\TPH2501_simplify.asy  624
Simulation\No_Virtual_GND\3V_VGND_3Branch_bias_named.txt  24155
Simulation\No_Virtual_GND\3V_VGND_JFET_FILTER_BJT.txt  12392
Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.asc  57102
Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.cir  10820
Simulation\No_Virtual_GND\New_3Branch_Noise_Breakdown.cir  5819
Simulation\No_Virtual_GND\New_3Branch_with_7V_RC_Filter.cir  6444
Simulation\No_Virtual_GND\pm6_pm5_bias_named.txt  28000
Simulation\No_Virtual_GND\README.md  6476
Simulation\No_Virtual_GND\docs\fig1_freq_response_noise.png  63761
Simulation\No_Virtual_GND\docs\fig2_noise_breakdown_stacked.png  42499
Simulation\No_Virtual_GND\docs\fig3_psrr_curves.png  47913
Simulation\No_Virtual_GND\docs\fig4_mmbfj309_headroom_and_peaking.png  59334
Simulation\No_Virtual_GND\docs\LNA_Evaluation_Report.md  9949
Simulation\No_Virtual_GND\docs\V11_Freeze_Report.md  9549
Simulation\No_Virtual_GND\docs\V12_Freeze_Report.md  15162
Simulation\No_Virtual_GND\docs\V13_Freeze_Report.md  12692
Simulation\No_Virtual_GND\tests\audit_v12\AUDIT_V12_RESULTS.md  12689
Simulation\No_Virtual_GND\tests\audit_v12\run_audit_v12.py  28201
Simulation\No_Virtual_GND\tests\comp_v11\COMP_V11_RESULTS.md  10038
Simulation\No_Virtual_GND\tests\comp_v11\run_comp_v11.py  37217
Simulation\No_Virtual_GND\tests\input_ac_coupling\INPUT_AC_COUPLING_RESULTS.md  5163
Simulation\No_Virtual_GND\tests\input_ac_coupling\run_input_ac_coupling.py  16222
Simulation\No_Virtual_GND\tests\input_clamp_v11\INPUT_CLAMP_V11_RESULTS.md  7352
Simulation\No_Virtual_GND\tests\input_clamp_v11\run_input_clamp_v11.py  14920
Simulation\No_Virtual_GND\tests\mmbfj309_mismatch\MMBFJ309_MISMATCH_RESULTS.md  8984
Simulation\No_Virtual_GND\tests\mmbfj309_mismatch\run_mmbfj309_mismatch.py  14223
Simulation\No_Virtual_GND\tests\p0_stability_direct\P0_CHECKS_RESULTS.md  3076
Simulation\No_Virtual_GND\tests\p0_stability_direct\run_p0_checks.py  23190
Simulation\No_Virtual_GND\tests\p1_envelope_v13\P1_ENVELOPE_V13_RESULTS.md  10764
Simulation\No_Virtual_GND\tests\p1_envelope_v13\run_p1_envelope_v13.py  42152
Simulation\No_Virtual_GND\tests\psrr_jfet_mismatch\PSRR_JFET_Mismatch_WorstCase.cir  5558
Simulation\No_Virtual_GND\tests\psrr_jfet_mismatch\PSRR_MISMATCH_RESULTS.md  4779
Simulation\No_Virtual_GND\tests\psrr_jfet_mismatch\run_psrr_mismatch_sweep.py  11469
Simulation\No_Virtual_GND\tests\rail_pm6_pm5\New_3Branch_pm6_pm5.cir  5494
Simulation\No_Virtual_GND\tests\rail_pm6_pm5\pm6_pm5_bias.txt  25724
Simulation\No_Virtual_GND\tests\rail_pm6_pm5\RAIL_PM6_PM5_RESULTS.md  9566
Simulation\No_Virtual_GND\tests\rail_pm6_pm5\run_rail_pm6_pm5.py  41115
Simulation\No_Virtual_GND\tests\signoff_v12\run_signoff_v12.py  25992
Simulation\No_Virtual_GND\tests\signoff_v12\SIGNOFF_V12_RESULTS.md  3488
Simulation\No_Virtual_GND\tests\signoff_v13\run_signoff_v13.py  41631
Simulation\No_Virtual_GND\tests\signoff_v13\SIGNOFF_V13_RESULTS.md  7443
Simulation\No_Virtual_GND\tests\signoff_v8\run_signoff_v8.py  30891
Simulation\No_Virtual_GND\tests\signoff_v8\SIGNOFF_V8_RESULTS.md  13552
Simulation\No_Virtual_GND\tests\signoff_v8\__pycache__\run_signoff_v8.cpython-314.pyc  40041
Simulation\TINA-TI\Noname.TSC  25745
Software\.mxproject  7127
Software\CMakeLists.txt  1655
Software\CMakePresets.json  943
Software\Software.ioc  3800
Software\startup_stm32g071xx.s  9946
Software\STM32G071xx_FLASH.ld  8412
Software\cmake\gcc-arm-none-eabi.cmake  2173
Software\cmake\starm-clang.cmake  2973
Software\cmake\stm32cubemx\CMakeLists.txt  3786
Software\Core\Inc\gpio.h  1313
Software\Core\Inc\main.h  2003
Software\Core\Inc\stm32g0xx_hal_conf.h  12507
Software\Core\Inc\stm32g0xx_it.h  1803
Software\Core\Src\gpio.c  1467
Software\Core\Src\main.c  4905
Software\Core\Src\stm32g0xx_hal_msp.c  2229
Software\Core\Src\stm32g0xx_it.c  4144
Software\Core\Src\syscalls.c  5353
Software\Core\Src\sysmem.c  3073
Software\Core\Src\system_stm32g0xx.c  11559

``````

退出码：`0`


---

## 步骤 6 — 工具输出  <sub>2026-12-20T17:16:42Z</sub>

``````
Created At: 2026-12-20T12:16:42-05:00
Completed At: 2026-12-20T12:16:45-05:00
Showing lines 1-96 of 96
1: # JFE2140 超低噪声前置放大器 — 跨电脑交接文档（`v13` 定版基线 `sim-v13-signoff`）
2: 
3: > **更新日期**：2026-12-20  
4: > **当前分支 / 标签**：`main`（已升级至 **`v13`** 并通过全量 Signoff，已在本地提交并打标签 **`sim-v13-signoff`**，暂未推送远程）  
5: > **当前里程碑**：`v13` 完成 5 项 P0 加固 + 2 项 P1 打磨优化——`R_in_u1/u15 = 1 kΩ + C_u1/u15_inp = 10 nF`（`±6V_FE` 掉电倒灌 `105.61 → 4.00 mA`，`U1 PM = 87.53°`）、`R_in_b1/b2/b2b = 680 Ω`（`Csum` 饱充翻转 `≤ 8.92 mA`）、`R_in_b3 = 220 Ω + BAV99`（`1 Vpk` `|V_id(OPA843)| ≤ 0.8859 V`）、环内有源滤波（`Cf_B1=120pF / Cf_B2a=82pF / Cf_B2b=100pF`）、四轨对称阻尼铁氧体磁珠（`±6V_FE` + `±5V_POST`，`10 MHz PSRR = 94.7 / 96.6 / 108.5 / 110.8 dB`），`.asc ↔ .cir` 最大差异 **`0.000e+00 dB`**。  
6: > **用途**：在新电脑拉取仓库后先读本文件与 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md)，即可无缝衔接全部参数、实测数据、P1 BOM 红线与 KiCad 同步清单。
7: 
8: ---
9: 
10: ## 0. 快速恢复指南
11: - **唯一共享模型库**：`<仓库根目录>\Simulation\models`（在 LTspice GUI `Settings → Search Paths` 中同时填入 Symbol 与 Library 搜索路径）。
12: - **批处理命令**：无头运行务必加 `-b`；`.cir` 使用 **UTF-8**（保留 `X§`），`.asc` 使用 **UTF-16-LE（无 BOM）** 且单位写 ASCII `u`。
13: - **关键标签/分支**：`sim-v13-signoff`（当前 `main` 本地封版基线，待推送）、`sim-v12-signoff`、`sim-v11-signoff`、`sim-v10-dual-rail`、`sim-v9-signoff`、`sim-v8-baseline`。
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
24: | `Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.asc` / `.cir` | **`v13` 主原理图与主网表**（四轨对称阻尼磁珠、`R_in_u1/u15=1k+10nF`、`R_in_b1/b2/b2b=680R`、`R_in_buf=470R`、`R_in_b3=220R+BAV99`、`Cf_B1/B2a/B2b`、无 `C10/C16`、`C2/C14=3.9pF`） |
25: | `Simulation/No_Virtual_GND/New_3Branch_with_7V_RC_Filter.cir` | `v13` `+6V_FE` `PSRR+` 测试网表（沿用旧文件名） |
26: | `Simulation/No_Virtual_GND/New_3Branch_Noise_Breakdown.cir` | `v13` 噪声拆解网表（默认 `OUT_10M`） |
27: | `Simulation/No_Virtual_GND/pm6_pm5_bias_named.txt` | **`v13` 具名节点偏置文件** |
28: | `Simulation/No_Virtual_GND/3V_VGND_3Branch_bias_named.txt` | `v9` 历史偏置文件 |
29: | `Simulation/No_Virtual_GND/README.md` | `v13` 改动与实测摘要 |
30: | `Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md` | **`v13` 加固与封版总报告（首选入口）** |
31: | `Simulation/No_Virtual_GND/tests/signoff_v13/SIGNOFF_V13_RESULTS.md` | **`v13` 自包含全量 Signoff 报告（含 7 环 Tian / 四轨 PSRR / OOB / THD / `ol_flip` / 全工况掉电）** |
32: | `Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md` | **`v13` P1 包络仿真与 BOM 选型红线报告** |
33: | `Simulation/No_Virtual_GND/docs/V12_Freeze_Report.md` | `v12` 历史封版报告 |
34: | `Simulation/No_Virtual_GND/tests/audit_v12/AUDIT_V12_RESULTS.md` | `v12` 前置核查（`#2` 输入盲区 + `#3` 上电斜坡/灌流） |
35: | `Simulation/No_Virtual_GND/tests/signoff_v12/SIGNOFF_V12_RESULTS.md` | `v12` 自包含全量 Signoff 报告（可直接复现） |
36: | `Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md` | **`v12` P0 盲区核查（高 `gm`/开路/副环路/`Direct PTC`）** |
37: | `Simulation/No_Virtual_GND/docs/V11_Freeze_Report.md` | `v11` 历史封版报告 |
38: | `Simulation/No_Virtual_GND/tests/input_clamp_v11/INPUT_CLAMP_V11_RESULTS.md` | `v11` 两级输入钳位 5 方案对比报告 |
39: | `Simulation/No_Virtual_GND/tests/comp_v11/COMP_V11_RESULTS.md` | `v11` 补偿重调与 Tian 稳定性报告 |
40: | `Simulation/No_Virtual_GND/tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md` | `v10` 双域供电验证报告 |
41: | `Simulation/No_Virtual_GND/tests/signoff_v8/SIGNOFF_V8_RESULTS.md` | `v8/v9` 终检报告 |
42: | `Hardware/LNA_Test/` | 进行中的 KiCad 工程（同步目标，尚未合入 `v10–v12`） |
43: 
44: ---
45: 
46: ## 2. `v13` 电路架构与定版参数
47: 
48: ### 2.1 双域供电（`4S` 居中抽头 `2S+2S` → 独立 LDO + 四轨对称阻尼磁珠）
49: - **前端域 `±6.0 V`**（`V3=6V_FE`, `V4=-6V_FE`）：推荐 `TPS7A49/TPS7A30` 或 `TPS7A47/TPS7A33`（禁用耐压仅 `-5.5 V` 的 `ADP7183` 直连 `2S`）。`±6V_FE` 经对称阻尼铁氧体磁珠（`BLM18PG601SN1` / `MPZ1608S601A` 级 + `22 µF ESR=0.3 Ω // 100 nF // 10 nF`）得 `±6V_FE_FILT`（`5.99365 / -5.99391 V`，压降 `6.35 / 6.09 mV`）；`+6V_FE_FILT` 经 `Rfilt_6V = 15 Ω` + `22 µF // 100 nF // 10 nF` 至 `6V_JFET`（`5.86029 V`）。
50: - **后级域 `±5.0 V`**（`V5=5V_POST`, `V6=-5V_POST`）：独立 LDO 物理隔离，同步加装同款对称阻尼铁氧体磁珠得 `±5V_POST_FILT`（`4.99127 / -4.99137 V`，压降 `8.73 / 8.63 mV`）；`OPA843` 总压差 `~10.0 V` 对称留 `2.0 V` 裕量。
51: - **接地与供电架构（已定案）**：**`STM32G071`（MCU）+ 模拟前端（`4S 2S+2S` 居中抽头 `GND = 0 V`）+ 金属屏蔽机壳三者共地**（在输入 BNC 外壳单点连接，数字/模拟分区星形汇合）。
52:   - **SWD + BNC 共地安全**：可直接共接 ST-Link 与示波器/频谱仪 BNC 地，不会短路电池。
53:   - **充电防短路铁律**：严禁将接在电池总负极的非隔离板载 `4S` USB 充电器地直接连到 `GND`/机壳；采用**可拆卸外置双 `2S` 平衡充电**（或彻底电气隔离方案）。
54:   - **MCU `3.3 V` 与 `7.0 V` 检测**：MCU 从上半组 `2S` 经独立微安级 `3.3 V` LDO（如 `TPS7A0233`）取电，测量期进 `STOP`（`< 10 µA`）；上半组 `2S` 经 MOS 选通高阻分压做 `7.0 V` 低电报警。
55: - **静态功耗（`v12` 参考）**：LDO 后负载 `0.643 W`（净地电流 `+1.51 mA`）；计入 `2S` 满电 `8.4 V` 下 4 颗 LDO 压损后整机真实静态发热约 `~1.0 W`。
56: 
57: ### 2.2 双路并联差分前端（`JFE2140 + MMBFJ309 + OPA1612`）
58: - `Rd` (`R6/R7/R14/R17`) = **`1.3 kΩ`**（`U5 CM` 裕量 `+0.6828 V`）；尾电流源 `R9/R19 = 1.15 kΩ`（`U1 CM` 裕量 **`+2.5199 V`**）；`Vds(U2) = 1.3740 V`、`Vds(JF1) = 1.3516 V`。
59: - **关机防倒灌与补偿网络**：**`R_in_u1/u15 = 1 kΩ` + `C_u1_inp/u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`**；无 `C10/C16`；**`C2/C14 = 3.9 pF`**（NP0/C0G），**`C55/C56 = 10 pF`**。Tian **`U5 = 49.34°`、`U1 = 87.53°`**（均无 `-180°` 穿越），`100 µV` 阶跃 `OS = 5.76%`、`t_r = 31.72 ns`。
60: 
61: ### 2.3 输入保护与三路后级
62: - **输入网络（`12 V` 全工况 + `24 V` 偶发裕量）**：`R_lim_in = 2.2 Ω`（**1206 抗浪涌**）+ **`VIN_LIM → GND` 预留默认 DNP 的 `0603` 串联 RC 阻尼焊盘（`50 Ω + 220/470 pF C0G`）** + `R_pre = 100 Ω // R_run_sw`（`G6KU-2` 双触点并联）+ **`2× 2.2 µF`**（法拉 `CL23B 63V` `C241J225J2SC000`）`+ 100 nF + 10 nF` + **`Rbias_ac = 220 kΩ`** + **反并联低漏电 `S1M/1N4007`** + **`R_relay`（常开硬件互锁，开机延时 `≥ 100 ms` 再吸合，掉电立即断开）** + **`R_iso_in = 4.7 Ω`** + **`BAV199`**。
63:   - `|Z_in| @ 10 Hz = 215.07 kΩ`；热态 `55°C / 5 Ω` ESD 下 `12V/24V RUN UNPWR` `I_JFE = 23.69 / 31.54 mA`（证明 `G6KU-2` 必须常开硬件互锁），`PRE UNPWR` 仅 `12.83 / 14.50 mA`。
64: - **无源合路、环内有源滤波与后级保护**：`Csum1/2 = 220 µF // 100 nF + 220 Ω` → **`R_in_b1/b2 = 680 Ω`**、`R_in_buf = 470 Ω`、`R_in_b2b = 680 Ω`、`R_in_b3 = 220 Ω + 反并联 BAV99`；`Cf_B1 = 120 pF / Clp_B1 = 5.6 nF`；`Cf_B2a = 82 pF / Cf_B2b = 100 pF / Clp_B2 = 390 pF`。
65:   - `OUT_100K`：`70.0002 dB` / `3.39 Hz – 103.00 kHz` / `100 kHz = 1.277 nV/√Hz`（DS `KF=2.6e-18` 下 `10 Hz = 2.697`）。
66:   - `OUT_1M`：`69.9981 dB` / `5.21 Hz – 0.986 MHz`。
67:   - `OUT_10M`（`50 Ω` 端接）：`52.3639 / 52.3618 dB` / `f_hi = 11.947 / 11.727 MHz`（`Rs=0 / 50 Ω`, `10 MHz = -1.416 / -1.489 dB`）/ `100 kHz = 1.278 nV/√Hz`（DS `10 Hz = 2.910`）/ `3.5 mVpk` 摆幅 `[-1.4336, +1.4715] V`（`THD = 0.000000%`）/ `1 Vpk` 过载 `I_b2b = 5.97 mA`、`I_b3 = 10.41 mA`、`|V_id(OPA843)| = 0.8859 V`；`B1–B7` 全部 `≤ 6.78 mA`（`I_U1/U15 ≤ 4.00 mA`）；`ol_flip` `I_b1 = 8.36 mA`、`I_b2 = 8.92 mA`、`I_buf = 4.32 mA`、`I_b2b = 7.70 mA`、`|V_id(OPA843)| = 1.1871 V`。
68: 
69: ---
70: 
71: ## 3. 尚未解决 / 待收口问题清单（详表见 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) 与 [P1_ENVELOPE_V13_RESULTS.md](Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)）
72: 
73: ### 已定案 / 已加注释（原 P0-1 & P0-2）
74: - **`U_B1` / `U_BUF` 拆分注释**：已在 `.cir` 与 `.asc` 标明**严禁共封装**及预留 `Cf // Rf_B1/Rf_B2` 焊盘，待 KiCad 原理图落地。
75: - **`4S (2S+2S)` 共地与供电方案**：已定案 **MCU + 模拟前端 + 机壳共地**、可拆卸外置双 `2S` 充电、上组 `2S` 微安 `3.3 V` LDO 取电与 MOS 选通 `7.0 V` 报警。
76: 
77: ### 已闭环 P0（原 P0-3 & P0-4，详表见 [P0_CHECKS_RESULTS.md](Simulation/No_Virtual_GND/tests/p0_stability_direct/P0_CHECKS_RESULTS.md)）
78: - **稳定性盲区核查 ✅**：高 `gm (25 mA)` + `0 °C` + `C2 -0.25 pF` + `C10=0.2 pF` 最坏 `PM = 40.99°`（`3.9 pF`），无自激/无 `-180°` 穿越（高 `I_DSS` 批次可微调至 `4.3–4.7 pF`）；拔线开路 `Rs=∞`（`49.92°`）与 `100 pF` 开路同轴（`49.28°`）均稳定；尾电流环 `U1+U4`（`R8=10 Ω`）`PM = 87.54°`；`U_BUF` 在 `0/5/15 pF` 负载下 `PM = 47.49°/44.76°/39.73°` → **新增布局硬约束：`BUF_OUT → OPA843` 走线 `< 5 mm`（`< 3 pF`）**。
79: - **`Direct` 直通防护 ✅**：严禁 `VIN → VIN_INT`（`I_BAV=16.69 A`）；若保留直通模式，必须走 `VIN_LIM → VIN_AC` 且支路串联小 **`PTC`**（冷阻 `~4.7 Ω`），或首版直接取消直通继电器。
80: 
81: ### P1 硬件 / BOM / 控制硬约束（详规见 [V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) 第三节）
82: - **BOM**：四轨统一对称阻尼磁珠 **`BLM18PG601SN1` / `MPZ1608S601A` + `22 µF`（`ESR ≈ 0.2–0.5 Ω`）`// 100 nF // 10 nF C0G`**；`R_in_u1/u15 = 1 kΩ` + **`C_u1_inp/u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`**；**`R_in_b1/b2/b2b = 680 Ω`**、`R_in_buf = 470 Ω`、`R_in_b3 = 220 Ω + BAV99`；`R_lim_in = 2.2 Ω` **1206 抗浪涌**；`VIN_LIM → GND` 预留默认 DNP **`0603` `50 Ω + 220/470 pF C0G`** 阻尼焊盘；`Rd = 1.3 kΩ` **`0.1%` 薄膜/MELF**；`S1M` 抽检低漏电（禁 `ES1D`/`MURS120`）；`Cfilt/C3/C11` 用 1210/1812 高耐压 X7R 或固态/钽（防偏压降容与微音）；`Csum/Cg` 普通音频无极性 BP/NP 电解（如 Nichicon `UES/UMW`）；保留 **`1 kΩ` 快充归零复位按键**。
83: - **控制与布局**：`R_relay` **常开** `G6KU-2` 必须硬件互锁（上电延时 **`≥ 100 ms`** 吸合，掉电立即断开）；`R_run_sw` 双触点并联；禁挂 ADC 测 `VIN_AC`；测量期 `STM32G071` 进 `STOP`；`VO1+/VO2+` 远离 `OUT1/OUT2`；`R40/R4` 预留三焊盘跳线；`OUT_10M` 标注含直流偏置（接无隔直频谱仪须外接商用 `50 Ω` DC Block）。
84: - **已入网表环内滤波**：`Cf_B1 = 120 pF / Clp_B1 = 5.6 nF`、`Cf_B2a = 82 pF / Cf_B2b = 100 pF / Clp_B2 = 390 pF`（对齐 `115 pF` 线缆 `0.986 MHz`）。
85: 
86: ### P2（已知模型局限与二版可选）
87: - 模型局限：`OPA843` 无真实 PSRR/温漂；`BCM847` 无温漂；`jfex140.lib` 默认 `KF` 偏乐观（已用 `2.6e-18` 校准）；满电含 LDO 发热约 `~1.0 W`。
88: - 二版可选：`BCM847DS` 共基极 Cascode 对比、`DC Servo` 替代 4×`470 µF` 电解、`48 V` 背靠背 MOS 光伏驱动、`6S 4–5 mA` 白噪升级、重命名 `New_3Branch_with_7V_RC_Filter.cir`。
89: 
90: ---
91: 
92: ## 4. 换电脑拉取与下一步开工步骤
93: 1. 拉取最新提交与标签：`git pull origin main --tags`（确认 `main` 指向最新提交且 `sim-v13-signoff` 已对齐；当前标签暂仅打在本地）。
94: 2. 先读本文件、[V13_Freeze_Report.md](Simulation/No_Virtual_GND/docs/V13_Freeze_Report.md) 与 [P1_ENVELOPE_V13_RESULTS.md](Simulation/No_Virtual_GND/tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md) 即可掌握全部定版参数、BOM 硬约束与 PCB 布局红线。
95: 3. 如需重跑仿真：在 LTspice GUI `Settings → Search Paths` 中将 Symbol 与 Library 搜索路径同时指向 `<仓库根目录>\Simulation\models`，直接运行 `Simulation/No_Virtual_GND/tests/signoff_v13/run_signoff_v13.py` 或 `tests/p1_envelope_v13/run_p1_envelope_v13.py`。
96: 4. **下一步**：正式进入 `Hardware/LNA_Test/` KiCad 原理图与 4 层 PCB 同步（按 `v13` 定版参数与 BOM 红线合入）。
``````


---

## 步骤 7 — Gemini  <sub>2026-12-20T17:16:45Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm going to read through the main netlist, the README, the V13 freeze report, the signoff results, and the models, since this is a large project. The key focus is going to be scrutinizing the simulation closely.

</details>

**工具调用（3）**：

<details><summary>工具调用：<code>update_focus</code></summary>

``````
{
  "focus": "Reading main netlist and reports"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\New_3Branch_100k_1M_10M.cir"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\README.md"
}
``````

</details>

---

## 步骤 8 — 工具输出  <sub>2026-12-20T17:16:50Z</sub>

``````
Created At: 2026-12-20T12:16:50-05:00
Completed At: 2026-12-20T12:16:51-05:00
OK
``````


---

## 步骤 9 — 工具输出  <sub>2026-12-20T17:16:50Z</sub>

``````
Created At: 2026-12-20T12:16:50-05:00
Completed At: 2026-12-20T12:16:51-05:00
Showing lines 1-245 of 245
1: * JFE2140 Composite Front-End (v13: Dual-Domain ±6.0V FE + ±5.0V Post, 4-Rail Sym Ferrite-Bead ±6V_FE_FILT/±5V_POST_FILT, Rd=1.3K, VG=+0.535V GND-bypassed, +6V 15R RC, R_in_u1/u15=1K+10nF, 2x2.2uF CL23B, Rbias=220K, 2.2R+S1M+4.7R+BAV199, R_in_b1/b2/b2b=680R, R_in_buf=470R, R_in_b3=220R+BAV99, Active In-Loop Cf_B1/B2a/B2b, No C10/C16, C2/C14=3.9pF, C55/C56=10pF, 50R OUT_10M, Realistic Cg/Csum ESR) + 3-Branch Post-Stage
2: X§U2 N011 N013 N015 6V_JFET -6V_FE_FILT JFEx140
3: X§U3 N012 N014 N015 6V_JFET -6V_FE_FILT JFEx140
4: R6 6V_JFET VO1- 1.3K
5: R7 6V_JFET VO1+ 1.3K
6: X§U4 N015 N019 N017 BCM847DS
7: R8 N019 N018 10R
8: R9 N017 -6V_FE_FILT 1.15K
9: R10 6V_FE_FILT N016 7.5K
10: R11 N016 -6V_FE_FILT 4.53K
11: C3 N016 -6V_FE_FILT 22uF Rser=20m Lser=2nH
12: * R_in_u1(1K) + C_u1_inp(10nF C0G -> -6V_FE_FILT): 防止 ±6V_FE 关机时 C3(22uF) 向 U1 同相端倒灌电流，同时维持尾电流环 PM ≈ 87.5°
13: R_in_u1 N016 U1_INP 1K
14: C_u1_inp U1_INP -6V_FE_FILT 10nF Rser=20m Lser=0.6nH
15: R12 N013 VIN_INT 10R
16: V2 VIN 0 AC 1
17: * C5/C6: 漏极对地寄生电容占位 (各 3pF，模拟 PCB 焊盘/走线对地电容；去掉对 10MHz 尖峰影响约 1.4dB)
18: C5 VO1- 0 3pF
19: C6 VO1+ 0 3pF
20: X§U5 VO1+ VO1- 6V_FE_FILT -6V_FE_FILT OUT1 OPA161x
21: * C2(3.9pF): 密勒补偿电容 (v11: 移除虚假正反馈占位 C10 后重调，与 C55=10pF 协同，Tian PM=48.99°)；
22: * 画板须保留实际 NP0/C0G 电容焊盘，且 VO1+ 走线尽量远离 OUT1。
23: C2 VO1- OUT1 3.9pF
24: R1 N014 0 10R
25: R2 OUT1 N014 390R
26: C55 OUT1 N014 10pF
27: X§U1 U1_INP N017 6V_FE_FILT -6V_FE_FILT N018 OPA161x
28: X§U6 N025 N027 N029 6V_JFET -6V_FE_FILT JFEx140
29: X§U7 N026 N028 N029 6V_JFET -6V_FE_FILT JFEx140
30: R14 6V_JFET VO2- 1.3K
31: R17 6V_JFET VO2+ 1.3K
32: X§U11 N029 N033 N031 BCM847DS
33: R18 N033 N032 10R
34: R19 N031 -6V_FE_FILT 1.15K
35: R20 6V_FE_FILT N030 7.5K
36: R21 N030 -6V_FE_FILT 4.53K
37: C11 N030 -6V_FE_FILT 22uF Rser=20m Lser=2nH
38: * R_in_u15(1K) + C_u15_inp(10nF C0G -> -6V_FE_FILT): 通道 2 同 R_in_u1/C_u1_inp
39: R_in_u15 N030 U15_INP 1K
40: C_u15_inp U15_INP -6V_FE_FILT 10nF Rser=20m Lser=0.6nH
41: R22 N027 VIN_INT 10R
42: * C12/C13: 通道 2 漏极对地寄生电容占位 (各 3pF，同 C5/C6)
43: C12 VO2- 0 3pF
44: C13 VO2+ 0 3pF
45: X§U14 VO2+ VO2- 6V_FE_FILT -6V_FE_FILT OUT2 OPA161x
46: * C14(3.9pF): 通道 2 密勒补偿电容 (v11: 移除 C16 后重调，同 C2/C55)
47: C14 VO2- OUT2 3.9pF
48: R23 N028 0 10R
49: R24 OUT2 N028 390R
50: C56 OUT2 N028 10pF
51: X§U15 U15_INP N031 6V_FE_FILT -6V_FE_FILT N032 OPA161x
52: JF1 VO1- N010 N011 MMBFJ309
53: JF2 VO1+ N010 N012 MMBFJ309
54: JF3 VO2- N024 N025 MMBFJ309
55: JF4 VO2+ N024 N026 MMBFJ309
56: * Cascode 栅偏置 (VG ≈ +0.535V，旁路电容 C24/C1 改接 GND，消除负电源纹波注入；量产按手筛均值选贴 R39/R40)
57: R40 6V_JFET N010 10K
58: R39 N010 0 1K
59: C24 N010 0 15uF Rser=20m Lser=2nH
60: R4 6V_JFET N024 10K
61: R3 N024 0 1K
62: C1 N024 0 15uF Rser=20m Lser=2nH
63: * 双域独立 LDO 供电 (4S 居中抽头电池 -> ±6.0V 前端 + ±5.0V 后级)
64: V3 6V_FE 0 6V
65: V4 -6V_FE 0 -6V
66: V5 5V_POST 0 5V
67: V6 -5V_POST 0 -5V
68: .model NJF NJF
69: .model PJF PJF
70: .model MMBFJ309 NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-2.075
71: + Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u
72: + Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)
73: .model S1M D(Is=90p Rs=40m N=1.4 Cjo=30p TT=5u)
74: .model BAV99 D(Is=2.52n Rs=0.568 N=1.752 Cjo=1.5p M=0.333 Vj=0.75 Tt=4n Bv=100 Ibv=10u)
75: .lib ..\models\BAV199.lib
76: .lib ..\models\BCM847.lib
77: .lib ..\models\jfex140.lib
78: .lib ..\models\OPA161x.LIB
79: .lib ..\models\OPA843_LT2410.lib
80: * --- Symmetric ±6V_FE Damped Ferrite-Bead Decoupling (v13: BLM18PG601SN1 / MPZ1608S601A class) ---
81: Rfb_p6V 6V_FE 6V_FB1 0.25
82: Lfb_p6V 6V_FB1 6V_FE_FILT 1.2uH
83: Rfb_p6Vp 6V_FB1 6V_FE_FILT 600R
84: Cfilt_p22u 6V_FE_FILT 0 22uF Rser=0.3 Lser=2nH
85: Cfilt_p100n 6V_FE_FILT 0 100nF Rser=20m Lser=1nH
86: Cfilt_p10n 6V_FE_FILT 0 10nF Rser=20m Lser=0.6nH
87: Rfb_n6V -6V_FE -6V_FB1 0.25
88: Lfb_n6V -6V_FB1 -6V_FE_FILT 1.2uH
89: Rfb_n6Vp -6V_FB1 -6V_FE_FILT 600R
90: Cfilt_n22u -6V_FE_FILT 0 22uF Rser=0.3 Lser=2nH
91: Cfilt_n100n -6V_FE_FILT 0 100nF Rser=20m Lser=1nH
92: Cfilt_n10n -6V_FE_FILT 0 10nF Rser=20m Lser=0.6nH
93: * --- Symmetric ±5V_POST Damped Ferrite-Bead Decoupling (v13: BLM18PG601SN1 / MPZ1608S601A class) ---
94: Rfb_p5V 5V_POST 5V_FB1 0.25
95: Lfb_p5V 5V_FB1 5V_POST_FILT 1.2uH
96: Rfb_p5Vp 5V_FB1 5V_POST_FILT 600R
97: Cfilt_p5_22u 5V_POST_FILT 0 22uF Rser=0.3 Lser=2nH
98: Cfilt_p5_100n 5V_POST_FILT 0 100nF Rser=20m Lser=1nH
99: Cfilt_p5_10n 5V_POST_FILT 0 10nF Rser=20m Lser=0.6nH
100: Rfb_n5V -5V_POST -5V_FB1 0.25
101: Lfb_n5V -5V_FB1 -5V_POST_FILT 1.2uH
102: Rfb_n5Vp -5V_FB1 -5V_POST_FILT 600R
103: Cfilt_n5_22u -5V_POST_FILT 0 22uF Rser=0.3 Lser=2nH
104: Cfilt_n5_100n -5V_POST_FILT 0 100nF Rser=20m Lser=1nH
105: Cfilt_n5_10n -5V_POST_FILT 0 10nF Rser=20m Lser=0.6nH
106: * --- +6V_FE_FILT JFET Drain RC Decoupling (v10: 15R + 22uF//100nF//10nF with realistic ESL) ---
107: Rfilt_6V 6V_FE_FILT 6V_JFET 15R
108: Cfilt_22u 6V_JFET 0 22uF Rser=20m Lser=2nH
109: Cfilt_100n 6V_JFET 0 100nF Rser=20m Lser=1nH
110: Cfilt_10n 6V_JFET 0 10nF Rser=20m Lser=0.6nH
111: * ============================================================================
112: * INPUT DC-BLOCKING (2x 2.2uF CL23B 63V) + 2.2R LIMITER + S1M + 4.7R ISO + BAV199 TWO-STAGE CLAMP
113: * ============================================================================
114: R_lim_in VIN VIN_LIM 2.2R
115: R_pre VIN_LIM VIN_PRE 100R
116: * RUN mode: short R_pre (comment out R_run_sw for PRECHARGE mode: +12V surge <= 120mA)
117: R_run_sw VIN_LIM VIN_PRE 0.05
118: Cin1a VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH
119: Cin1b VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH
120: Cin_hf1 VIN_PRE VIN_AC 100nF Rser=10m Lser=1nH
121: Cin_hf2 VIN_PRE VIN_AC 10nF Rser=10m Lser=0.8nH
122: Rbias_ac VIN_AC 0 220K
123: * Stage-1 high-surge anti-parallel silicon clamp (S1M / 1N4007 class, I_FSM=30A, r_0~201MOhm)
124: D_s1p VIN_AC 0 S1M
125: D_s1n 0 VIN_AC S1M
126: * Signal relay (G6KU-2 NO, close >=100ms after power-up) + 4.7R Stage-2 isolation resistor
127: R_relay VIN_AC VIN_RLY 0.1
128: R_iso_in VIN_RLY VIN_INT 4.7R
129: * R_direct_sw VIN VIN_INT 0.1
130: C_relay VIN_INT 0 2pF
131: R_bleed VIN_INT 0 10Meg
132: X§D_prot 0 0 VIN_INT BAV199
133: 
134: * ============================================================================
135: * NEW 3-BRANCH POST-STAGE (v13: ±5.0V_POST_FILT damped ferrite-bead domain, R_in_b1/b2/b2b=680R, R_in_buf=470R, R_in_b3=220R+BAV99, Active Cf_B1/B2a/B2b, Realistic Csum/Cg ESR)
136: * PCB 封装分配约束：严禁 U_B1(80x, 易饱和) 与 U_BUF(OUT_10M 缓冲) 共用同一颗双运放 OPA1612！
137: * 推荐实板拆分：U_B1 独立 OPA1611 (或独立 OPA1612)、U_BUF 独立 OPA1611 (或独立 OPA1612)、U_B2a+U_B2b 共用 OPA1612。
138: * ============================================================================
139: 
140: * --- Dual-Channel AC-Coupled Summing/Averaging Bus (VSUM = 0.5*(OUT1+OUT2) = 40*VIN) ---
141: Csum1 OUT1 OUT1_AC 220uF Rser=50m Lser=20nH
142: Csum1c OUT1 OUT1_AC 100nF Rser=20m Lser=1nH
143: Rsum1 OUT1_AC VSUM 220R
144: 
145: Csum2 OUT2 OUT2_AC 220uF Rser=50m Lser=20nH
146: Csum2c OUT2 OUT2_AC 100nF Rser=20m Lser=1nH
147: Rsum2 OUT2_AC VSUM 220R
148: 
149: Rsum_gnd VSUM 0 10K
150: 
151: * --- Branch 1: 独立 OPA1611 (或独立 OPA1612, 禁与 U_BUF 共封装), 80 V/V (70.0 dB) + Active Cf_B1=120pF + 100 kHz LPF (Clp_B1=5.6nF) ---
152: R_in_b1 VSUM VSUM_B1 680R
153: X§U_B1 VSUM_B1 B1_FB 5V_POST_FILT -5V_POST_FILT B1_AMP OPA161x
154: Rf_B1 B1_AMP B1_FB 7.9K
155: Cf_B1 B1_AMP B1_FB 120pF
156: Rg_B1 B1_FB B1_CG 100R
157: Cg_B1 B1_CG 0 470uF Rser=50m Lser=25nH
158: Cg_B1c B1_CG 0 100nF Rser=20m Lser=1nH
159: Rlp_B1 B1_AMP OUT_100K 160R
160: Clp_B1 OUT_100K 0 5.6nF
161: 
162: * --- Branch 2: OPA1612 #2A + #2B Cascade, 10x * 8x = 80 V/V (70.0 dB) + R_in_b2b=680R + Active Cf_B2a/b + 1 MHz LPF (Clp_B2=390pF) ---
163: R_in_b2 VSUM VSUM_B2 680R
164: X§U_B2a VSUM_B2 B2a_FB 5V_POST_FILT -5V_POST_FILT B2a_OUT OPA161x
165: Rf_B2a B2a_OUT B2a_FB 900R
166: Cf_B2a B2a_OUT B2a_FB 82pF
167: Rg_B2a B2a_FB B2a_CG 100R
168: Cg_B2a B2a_CG 0 470uF Rser=50m Lser=25nH
169: Cg_B2ac B2a_CG 0 100nF Rser=20m Lser=1nH
170: 
171: R_in_b2b B2a_OUT B2b_INP 680R
172: X§U_B2b B2b_INP B2b_FB 5V_POST_FILT -5V_POST_FILT B2b_OUT OPA161x
173: Rf_B2b B2b_OUT B2b_FB 700R
174: Cf_B2b B2b_OUT B2b_FB 100pF
175: Rg_B2b B2b_FB B2b_CG 100R
176: Cg_B2b B2b_CG 0 470uF Rser=50m Lser=25nH
177: Cg_B2bc B2b_CG 0 100nF Rser=20m Lser=1nH
178: 
179: Rlp_B2 B2b_OUT OUT_1M 160R
180: Clp_B2 OUT_1M 0 390pF
181: 
182: * --- Branch 3: 独立 OPA1611 U_BUF (禁与 U_B1 共封装, 隔离 VSUM) + R_in_b3=220R + Anti-parallel BAV99 + OPA843 21 V/V (Wideband) ---
183: R_in_buf VSUM VSUM_BUF 470R
184: X§U_BUF VSUM_BUF BUF_OUT 5V_POST_FILT -5V_POST_FILT BUF_OUT OPA161x
185: R_in_b3 BUF_OUT B3_INP 220R
186: D_b3p B3_INP 0 BAV99
187: D_b3n 0 B3_INP BAV99
188: X§U_B3 B3_INP B3_FB 5V_POST_FILT -5V_POST_FILT OUT_10M_AMP OPA843
189: Rf_B3 OUT_10M_AMP B3_FB 2K
190: Rg_B3 B3_FB B3_CG 100R
191: Cg_B3 B3_CG 0 470uF Rser=50m Lser=25nH
192: Cg_B3c B3_CG 0 100nF Rser=20m Lser=1nH
193: Rser_10M OUT_10M_AMP OUT_10M 50R
194: * Intended loads: OUT_100K/OUT_1M -> 1Meg scope; OUT_10M -> 50R SA/scope (terminated: 52.37 dB)
195: Rload_10M OUT_10M 0 50R
196: 
197: .options solver=alt
198: .loadbias pm6_pm5_bias_named.txt
199: .ac dec 100 1 100Meg
200: .meas AC out1_1 FIND mag(V(OUT1)) AT=1
201: .meas AC out1_10 FIND mag(V(OUT1)) AT=10
202: .meas AC out1_100 FIND mag(V(OUT1)) AT=100
203: .meas AC out1_1k FIND mag(V(OUT1)) AT=1k
204: .meas AC out1_10k FIND mag(V(OUT1)) AT=10k
205: .meas AC out1_100k FIND mag(V(OUT1)) AT=100k
206: .meas AC out1_1M FIND mag(V(OUT1)) AT=1Meg
207: .meas AC out1_3M FIND mag(V(OUT1)) AT=3Meg
208: .meas AC out1_10M FIND mag(V(OUT1)) AT=10Meg
209: .meas AC vsum_1 FIND mag(V(VSUM)) AT=1
210: .meas AC vsum_10 FIND mag(V(VSUM)) AT=10
211: .meas AC vsum_100 FIND mag(V(VSUM)) AT=100
212: .meas AC vsum_1k FIND mag(V(VSUM)) AT=1k
213: .meas AC vsum_10k FIND mag(V(VSUM)) AT=10k
214: .meas AC vsum_100k FIND mag(V(VSUM)) AT=100k
215: .meas AC vsum_1M FIND mag(V(VSUM)) AT=1Meg
216: .meas AC vsum_3M FIND mag(V(VSUM)) AT=3Meg
217: .meas AC vsum_10M FIND mag(V(VSUM)) AT=10Meg
218: .meas AC out_100k_1 FIND mag(V(OUT_100K)) AT=1
219: .meas AC out_100k_10 FIND mag(V(OUT_100K)) AT=10
220: .meas AC out_100k_100 FIND mag(V(OUT_100K)) AT=100
221: .meas AC out_100k_1k FIND mag(V(OUT_100K)) AT=1k
222: .meas AC out_100k_10k FIND mag(V(OUT_100K)) AT=10k
223: .meas AC out_100k_100k FIND mag(V(OUT_100K)) AT=100k
224: .meas AC out_100k_1M FIND mag(V(OUT_100K)) AT=1Meg
225: .meas AC out_100k_3M FIND mag(V(OUT_100K)) AT=3Meg
226: .meas AC out_100k_10M FIND mag(V(OUT_100K)) AT=10Meg
227: .meas AC out_1m_1 FIND mag(V(OUT_1M)) AT=1
228: .meas AC out_1m_10 FIND mag(V(OUT_1M)) AT=10
229: .meas AC out_1m_100 FIND mag(V(OUT_1M)) AT=100
230: .meas AC out_1m_1k FIND mag(V(OUT_1M)) AT=1k
231: .meas AC out_1m_10k FIND mag(V(OUT_1M)) AT=10k
232: .meas AC out_1m_100k FIND mag(V(OUT_1M)) AT=100k
233: .meas AC out_1m_1M FIND mag(V(OUT_1M)) AT=1Meg
234: .meas AC out_1m_3M FIND mag(V(OUT_1M)) AT=3Meg
235: .meas AC out_1m_10M FIND mag(V(OUT_1M)) AT=10Meg
236: .meas AC out_10m_1 FIND mag(V(OUT_10M)) AT=1
237: .meas AC out_10m_10 FIND mag(V(OUT_10M)) AT=10
238: .meas AC out_10m_100 FIND mag(V(OUT_10M)) AT=100
239: .meas AC out_10m_1k FIND mag(V(OUT_10M)) AT=1k
240: .meas AC out_10m_10k FIND mag(V(OUT_10M)) AT=10k
241: .meas AC out_10m_100k FIND mag(V(OUT_10M)) AT=100k
242: .meas AC out_10m_1M FIND mag(V(OUT_10M)) AT=1Meg
243: .meas AC out_10m_3M FIND mag(V(OUT_10M)) AT=3Meg
244: .meas AC out_10m_10M FIND mag(V(OUT_10M)) AT=10Meg
245: .end
``````


---

## 步骤 10 — 工具输出  <sub>2026-12-20T17:16:50Z</sub>

``````
Created At: 2026-12-20T12:16:50-05:00
Completed At: 2026-12-20T12:16:51-05:00
Showing lines 1-57 of 57
1: # 新方案 `v13`（当前定版标签 `sim-v13-signoff`）：`v12` + 5 项 P0 加固 + 2 项 P1 打磨优化
2: 
3: > **当前状态**：`v13` 已通过自包含全量 Signoff 与 `.asc ↔ .cir` 精确一致校验（`0.000e+00 dB`），已在本地提交并打标签 **`sim-v13-signoff`**（暂未推送远程）。  
4: > **额定输入保护范围**：`12 V` 全工况可靠防护（含关机态/`RUN` 态掉电反冲与 `S1M` 正向恢复滞后）+ `24 V` 偶发裕量（`48 V` 硬热插拔超出本版设计范围）。  
5: > **`v13` 封版总报告**：[docs/V13_Freeze_Report.md](docs/V13_Freeze_Report.md)  
6: > **`v13` 自包含全量 Signoff**：[tests/signoff_v13/SIGNOFF_V13_RESULTS.md](tests/signoff_v13/SIGNOFF_V13_RESULTS.md)  
7: > **`v13` P1 包络与 BOM 红线**：[tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md](tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)  
8: > **历史封版**：[docs/V12_Freeze_Report.md](docs/V12_Freeze_Report.md) | [tests/signoff_v12/SIGNOFF_V12_RESULTS.md](tests/signoff_v12/SIGNOFF_V12_RESULTS.md) | [docs/V11_Freeze_Report.md](docs/V11_Freeze_Report.md) | [tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md](tests/rail_pm6_pm5/RAIL_PM6_PM5_RESULTS.md) | [tests/signoff_v8/SIGNOFF_V8_RESULTS.md](tests/signoff_v8/SIGNOFF_V8_RESULTS.md)  
9: > **目录与共享库**：唯一共享模型库位于 `Simulation/models/`；废弃旧工程归档于 `Simulation/archive/LTspice_deprecated_20261219.zip`。  
10: > **历史演进**：`v1–v7` → `v8` (`sim-v8-baseline`) → `v9` (`sim-v9-signoff`) → `v10` (`sim-v10-dual-rail`) → `v11` (`sim-v11-signoff`) → `v12` (`sim-v12-signoff`) → **`v13` (`sim-v13-signoff`)**
11: 
12: ---
13: 
14: ## 本次 `v13` 相对 `v12` 的 5 项 P0 加固 + 2 项 P1 打磨优化
15: 1. **`U1 / U15` 关机防倒灌**：串联 `R_in_u1/u15 = 1 kΩ` 并就近加 `C_u1_inp / C_u15_inp = 10 nF C0G` 接 `-6V_FE_FILT`（`±6V_FE` `1 ms` 掉电总引脚电流 `105.61 → 4.00 mA`，`Tian U1 PM` 保持 `87.53°`）。
16: 2. **`U_B2b` 级联输入限流**：`B2a_OUT → U_B2b IN+` 串联 `R_in_b2b = 680 Ω`（`10 mV / 1 Vpk` 灌流 `24.43 / 35.55 → 3.60 / 5.97 mA`）。
17: 3. **`OPA843` 差分输入钳位**：`BUF_OUT → U_B3 IN+` 串联 `R_in_b3 = 220 Ω` + 反并联 `BAV99`（`1 Vpk` `|V_id(OPA843)|` `3.19 → 0.8859 V`，`I(R_in_b3) ≤ 10.41 mA`，`3.5 mVpk` `THD = 0.000000%`）。
18: 4. **环内有源滤波落地**：`Cf_B1 = 120 pF / Clp_B1 = 5.6 nF`（`103.00 kHz`）、`Cf_B2a = 82 pF / Cf_B2b = 100 pF / Clp_B2 = 390 pF`（`0.986 MHz`），带外 `500 kHz / 1 MHz / 5 MHz` 开关纹波零削波。
19: 5. **四轨对称阻尼铁氧体磁珠（`±6V_FE` + `±5V_POST`）**：替换未仿真的 `-6V_FE 15 Ω` 建议并同步覆盖后级双轨；压降 `6.35 / 6.09 / 8.73 / 8.63 mV`、传递峰化 `≤ -0.0000 dB`、`10 MHz` 四轨 `PSRR` 飙升至 **`94.7 / 96.6 / 108.5 / 110.8 dB`**。
20: 6. **`R_in_b1 / R_in_b2` 复用 `680 Ω`**：与 `R_in_b2b` 同料号（`R_in_buf` 维持 `470 Ω`），极端 `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）下 `I_b1 / I_b2` 由 `10.99 / 11.57 mA` 压至 **`8.36 / 8.92 mA`**（全 `< 10 mA` ✅）。
21: 
22: ---
23: 
24: ## `v13` 实测核心指标（LTspice, `solver=alt`, 真实负载）
25: - **`.cir` 与 `.asc → .net` 精确一致**（最大差 **`0.000e+00 dB`**）：
26:   - `OUT_100K`：`70.0002 dB`（`3.39 Hz – 103.00 kHz`）
27:   - `OUT_1M`：`69.9981 dB`（`5.21 Hz – 0.986 MHz`）
28:   - `OUT_10M`（`50 Ω` 端接）：**`52.3639 / 52.3618 dB`**，`f_hi = 11.947 / 11.727 MHz`（`Rs = 0 / 50 Ω`），`10 MHz = -1.416 / -1.489 dB`，`pkMid = +0.001 dB`，`pkHF = -26.15 dB`。
29: - **`|Z_in| @ 10 Hz`**：**`215.07 kΩ`**；`100 µV` 阶跃 `OS = 5.76%`、`t_r = 31.72 ns`。
30: - **全部 7 路 Tian 稳定性**：`U5 = 49.34°`、`U1 = 87.53°`、`U_BUF = 46.36°`、`U_B1 = 68.58°`、`U_B2a = 71.34°`、`U_B2b = 71.60°`、`U_B3 = 83.73° (GM = 22.45 dB)`。
31: - **工艺角（`NOM / M1 / M2 / M3`）**：`PM = 48.52°–54.53°`，`pkMid ≤ +0.001 dB`。
32: - **无 `.loadbias` 上电与全工况掉电灌流（`B1–B7`）**：全部 `≤ 6.78 mA`（`I_U1/U15 ≤ 4.00 mA`，均 `< ±10 mA`）。
33: - **输入等效噪声 `e_n,in`（`Rs = 0 Ω`, `nV/√Hz`）**：
34:   - 模型 `KF = 0.04e-18`：`OUT_100K` `10 Hz = 1.688` | **`100 kHz = 1.277`**；`OUT_10M` `10 Hz = 2.011` | **`100 kHz = 1.278`** | `10 MHz = 1.295`。
35:   - TI `SLPS730` 校准 `KF = 2.6e-18`：`OUT_100K` **`10 Hz = 2.697`** | **`100 kHz = 1.278`**；`OUT_10M` **`10 Hz = 2.910`** | **`100 kHz = 1.278`** | `10 MHz = 1.295`。
36: - **四轨输入参考 `PSRR`（`OUT_10M`, `dB`, `NOM / M1`）**：
37: 
38: | 电源轨 | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
39: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
40: | **`+6V_FE`** | `128.2 / 110.2` | `113.6 / 114.4` | `97.7 / 97.7` | `86.1 / 86.1` | `85.2 / 85.2` | **`94.7 / 94.6`** |
41: | **`-6V_FE`** | `139.4 / 109.0` | `120.2 / 124.1` | `100.9 / 100.9` | `89.3 / 89.3` | `88.3 / 88.3` | **`96.6 / 96.5`** |
42: | **`+5V_POST`** | `114.7 / 114.7` | `114.5 / 114.5` | `106.6 / 106.6` | `95.5 / 95.5` | `94.7 / 94.7` | **`108.5 / 108.5`** |
43: | **`-5V_POST`** | `146.7 / 146.7` | `130.5 / 130.5` | `111.3 / 111.3` | `99.6 / 99.6` | `98.8 / 98.8` | **`110.8 / 110.8`** |
44: 
45: - **大信号与过载**（`Rs = 50 Ω`）：`3.5 mVpk @ 10 kHz` `OUT_10M ∈ [-1.4336, +1.4715] V`（`THD = 0.000000%`）；`1 Vpk @ 10 kHz` `I(R_in_b2b) = 5.97 mA`、`I(R_in_b3) = 10.41 mA`、`|V_id(OPA843)| = 0.8859 V`、`±6V_FE_FILT` 弹跳 `≤ 11.5 mVpp`、`±5V_POST_FILT` 弹跳 `≤ 26.8 mVpp`；极端 `Csum` 翻转 `I_b1 = 8.36 mA`、`I_b2 = 8.92 mA`、`I_buf = 4.32 mA`、`I_b2b = 7.70 mA`、`|V_id(OPA843)| = 1.1871 V`。
46: 
47: ---
48: 
49: ## 文件说明
50: - `New_3Branch_100k_1M_10M.asc` / `.cir`：`v13` 主原理图与主网表。
51: - `New_3Branch_with_7V_RC_Filter.cir`：`v13` `+6V_FE` `PSRR+` 测试网表（沿用原文件名保持兼容性）。
52: - `New_3Branch_Noise_Breakdown.cir`：`v13` 噪声拆解网表（默认观察 `OUT_10M`）。
53: - `pm6_pm5_bias_named.txt`：`v13` 具名节点偏置文件（`3V_VGND_3Branch_bias_named.txt` 仅留作 `v9` 历史复现）。
54: - `tests/signoff_v13/`：`v13` 自包含全量 Signoff 回归（直接读取 `v13` 主网表）。
55: - `tests/p1_envelope_v13/`：`v13` P1 包络仿真与 BOM 选型红线。
56: - `tests/audit_v12/`、`tests/signoff_v12/`、`tests/p0_stability_direct/`：`v12` 验证归档。
57: - `tests/input_clamp_v11/`、`tests/comp_v11/`、`tests/rail_pm6_pm5/`：历史验证归档。
``````


---

## 步骤 11 — Gemini  <sub>2026-12-20T17:16:51Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm pulling up the device models for the JFE2140 pair, the BCM847, OPA161x, OPA843 and BAV199, along with the noise breakdown netlist, the V13 freeze report and the signoff results. I've also noticed the differential pair layout: U2's gate sits at N013, fed through R12 from VIN_INT, and U3's gate is at N014.

I'm working through the bias chain now: the feedback divider sets each channel's gain at 40, the cascode JFETs feed a drain load tied to 6V, and the BCM847DS tail current comes out to roughly 3.9 mA, about 2 mA per JFET.

I'm checking the JFE2140 noise figure against its datasheet, since I think it lists 0.9 nV/√Hz at 1 kHz for a particular drain current, and I'm not sure whether that current is 2 mA or 5 mA.

I'm working out the input noise of the differential pair: each JFET contributes about 0.9 to 1.1 nV/√Hz, and averaging the two channels brings the total close to a single JFET's value. The resistors in the feedback and gate paths add roughly 0.4 nV/√Hz each, so I'm checking how they combine with the device noise.

I'm checking the noise contributions from the shared series resistors (R_iso_in, R_lim_in, R_relay), which add about 7 Ω common to both channels and so don't average down like the per-channel values. I'm also looking at whether the 220k bias resistor matters at low frequencies, given the 4.4 µF input cap's impedance near 10 Hz.

I'm estimating the Rbias contribution at the input node: with the 4.4 µF cap's impedance around 3.6 kΩ at 10 Hz against the 220k resistor, its noise works out to roughly 1 nV/√Hz there, which gets larger toward lower frequencies.

I'm wondering whether the simulation already includes the 10 Hz point, and I expect it does since LTspice accounts for every source. I'm also weighing the diode shot noise at zero bias: SPICE gives zero there, while the physical junction noise is set by the dynamic resistance.

I'm weighing the diode shot noise here: the model's zero-bias shot noise comes out as zero in SPICE, but the junction's dynamic resistance still sets a real noise floor. The two antiparallel diodes give roughly 201 MΩ combined, so their current noise is around 9 fA/√Hz, which is negligible next to the 220k bias resistor's 0.27 pA/√Hz.

I'm checking the BAV199 clamp at VIN_INT: its two diodes sit antiparallel between that node and ground, so they clip the input at roughly ±0.6 V.

I'm checking the BAV199 clamp's junction capacitance at the input, since that nonlinearity could add distortion, though it looks fine for now. Next I'm reviewing the JFE2140 model file to see whether its noise parameters are realistic, since the default flicker coefficient looks much lower than the calibrated value.

I'm going to check whether the JFE2140 model is a real NJF or a macro-model with its own noise sources, since that changes how the noise numbers should be read. I also want to see how the BCM847DS tail noise could leak through device mismatch, and whether the OPA843 library, an older converted model, carries any realistic noise or PSRR at all.

I'm now checking how the `.loadbias` file is used in the AC run, since a saved bias point could pin the circuit to a particular solution if it has more than one stable operating point.

I'm checking whether the `.loadbias` file was generated from the current v13 topology or an older one, since stale node names could steer the solver toward a different operating point. I'm also wondering whether the DC operating point converges to the same solution without it, and whether the composite amplifier loop, with the OPA1612 driving feedback into the JFET gate through R1 and R2, could settle into more than one state.

I'm checking the DC bias path now: the input gate sits near zero through the bleed and bias resistors, and the second stage's gate is set by the output scaled down through the feedback divider. I'm also wondering whether the JFET pair's gate-source mismatch, which is what produces the DC offset, sets the gain-of-40 operating point.

I'm checking the JFE2140 datasheet's offset figures: a 4 mV Vgs mismatch would be amplified by the gain of 40 to about 160 mV at OUT1. Drain resistor mismatch adds a smaller term, around 2 µV of input-referred offset at 30 mS gm, and the OPA1612's 100 µV offset is negligible after dividing by the roughly 39 of gm times Rd.

I'm moving on to the output coupling, where the OUT1 offset of a few hundred millivolts gets blocked by the Csum electrolytic. I'm also wondering whether the electrolytic's leakage noise matters at the inverting node of the Cg gain leg, and it looks small there, but SPICE doesn't model that excess noise at all.

I'm checking whether the JFE2140 gate sits at zero volts with a source near the cutoff range, and whether its Idss is plausible for the 2 mA bias I'm assuming. Next I'm working through the gain chain: 40 times VIN at OUT1, then the divider through Rsum and Rsum_gnd, which trims it to about 39.56, and the branch gain that follows.

I'm checking the gain chain's precision: the 70.0002 dB figure is overstated, since the 10 Ω feedback resistor's tolerance and trace resistance alone shift the gain by about 0.1%.

I'm checking the load on OUT1: the 400 Ω feedback network sits in parallel with the roughly 10 kΩ path through the summing branch, so it comes to about 385 Ω. At the 140 mV output swing that's comfortable, though at 1 V overload the outputs would clip. The feedback network's noise works out to about 0.4 nV/√Hz from the 9.75 Ω parallel combination.

I'm checking the bandwidth budget for the 10 MHz output chain: the gain-of-40 front end, the OPA1611 follower, then the OPA843 stage at gain 21 into the 50 Ω load. The claimed 11.9 MHz upper limit needs the composite front end to stay above 12 MHz, and I'm estimating its effective GBW as the OPA1612's 40 MHz scaled up by the JFET stage's gm×Rd of about 39.

Now I'm checking the 10 MHz output chain's slew budget: at 140 mV the OPA1611 follower needs about 8.8 V/µs at 10 MHz, which is within its 27 V/µs rating. I'm also looking at how the composite loop's bandwidth depends on the 3.9 pF Miller cap, since that sets whether the 12 MHz figure holds.

I'm checking the 10 MHz output chain's slew and output-current headroom, which look fine on paper. The real question is the THD figure: a reading of exactly zero at 10 kHz points to a measurement artifact rather than true linearity, and that test doesn't exercise high-frequency distortion anyway.

I'm checking the OPA1611 follower at 10 MHz, where its closed-loop bandwidth and phase peaking look acceptable, and its input noise referred to the summing node is negligible. I'm also noting the output stage's noise density at 10 MHz.

I'm checking whether the JFE2140 gate capacitance matters here, though the 50 Ω source impedance makes it largely irrelevant. Next I'm sanity-checking the 1.277 nV/√Hz noise claim at 100 kHz, starting with the differential pair's per-device noise and how the resistor noise adds to it.

Checking the noise sum here: about 1.17 nV/√Hz from the two diff-pair channels once the 1.66 per-channel figure is averaged, then about 0.34 nV from the shared series resistors, giving roughly 1.22 overall. That's consistent with the claimed 1.277 if the JFET en sits near 1.1 to 1.15 nV/√Hz. I still need to confirm whether the cascode JFET's noise and the 1.3k drain resistor's current noise are counted in that total.

I'm considering the noise contribution from the input resistors and the gm-based referral, which comes out small. I'm also wondering whether this is a noise amplifier for DUT measurements, where the 2×2.2 µF X7R input caps could be a concern, since ceramic capacitance drops under DC bias and they can be microphonic.

I'm looking at whether the 10 Hz noise figure holds up, since it assumes zero source resistance and so leaves out the 220 kΩ bias resistor's noise. I'm also checking the input coupling caps: their capacitance drops under DC bias, which pushes the high-pass corner up a little, though the measured 3.39 Hz low-frequency corner is set by Csum and Cg rather than by the input caps.

I'm checking the 10 Hz noise figure against the input coupling: the 220 kΩ bias resistor's noise through the capacitive divider comes to roughly 1 nV/√Hz, which matters at that frequency. I'm also wondering whether the JFE2140's own 1/f corner would push the 10 Hz number higher, and whether DC-biased ceramic caps would make it worse.

I'm checking the JFE2140 datasheet numbers next, including whether the SLPS730 doc ID and the KF=2.6e-18 flicker coefficient actually match it. Then I'm looking at the claimed PSRR, which reports 94.7 dB at 10 MHz and 128 dB at 100 Hz even though the OPA843 model has no real PSRR, and I'm noting that PCB parasitics and a shared return path would dominate such figures well before they reach that level.

I'm questioning the ferrite bead model: the BLM18PG601 is rated around 600 Ω at 100 MHz, so a fixed 1.2 µH inductance gives only about 75 Ω at 10 MHz, which seems too crude for the bead's real impedance there. More important is the bias current flowing through it, since the OPA843's quiescent current and the load draw would shift the bead's effective inductance.

I'm noting that the claimed 94.7 dB PSRR at 10 MHz ignores the LDO's real output impedance, since the supplies are modeled as ideal sources. With zero-impedance rails, supply-borne coupling from the OPA843's 29 mA load current only reaches the front end through the ferrite bead, so the figure is likely optimistic.

I'm thinking about how the ground return current from the 50 Ω load could couple into the input stage, which SPICE's ideal ground would never show. Even a milliohm of shared ground impedance times 29 mA gives tens of microvolts, which I'm comparing against the 3.5 mV signal level.

I'm working out the ground-return problem: with 50 Ω load current at 10 MHz, a 1 mΩ ground path gives negligible loop gain, but 1 nH of ground inductance (about 63 mΩ) pushes the loop gain toward 0.26 and risks peaking or oscillation at 52 dB of gain. The simulation's ideal ground can't show this global feedback path at all.

I'm checking the 10 MHz and 1 MHz branches next, looking at whether the OPA1612 stages have enough gain-bandwidth to keep the 1 MHz low-pass response clean. The 100 kHz and 1 MHz outputs come off the same summing node as the 10 MHz path. I'm now sizing the 80× stage on the first branch: the OPA1611's 40 MHz gain-bandwidth gives about 500 kHz at that gain, and I'm checking how the 120 pF feedback capacitor shapes that.

I'm sizing the first branch's feedback network, where 1/(2π·7.9k·120p) gives roughly 168 kHz, comfortably above the 100 kHz target. At that gain, the output noise works out to around 1.3 mVrms over the band. I'm also checking the VSUM-referred noise: the 680 Ω input resistor contributes only about 0.08 nV after dividing by the 40× stage gain, so it's negligible, and I'm starting to look at how the summing resistors combine.

I'm checking the output stage's headroom: at 70 dB of gain, a 3.5 mVpk input from the 10 MHz branch would swing well past the ±5 V rails, so the clipping limit sits only around 1.25 mVpk for that path. That's fine for a noise measurement but could become a problem if the DUT produces larger signals or hum pickup.

I'm checking the 10 Hz figure against the 3.39 Hz low-frequency cutoff, which already attenuates the reading near 10 Hz and would hide anything below that. Whether the stated "10 Hz = 2.697 nV" spec is meant to cover 0.1–10 Hz is still open, and I'll need the 1/f correction for that region.

I'm checking the settling behavior of the summing branch, where the 220 µF Csum and the 10 kΩ ground resistor set a time constant I still need to work out.

I'm now checking the power-up settling: the 220 µF summing cap and the 10 kΩ ground resistor give a time constant of several seconds, so an initial offset could hold the summing node in saturation for a long while given the 80× gain.

I'm now checking the front-end bias: the 6 V JFET rail drops about 118 mV across the 15 Ω filter, which leaves roughly 5.86 V at the stage, and the 1.3 kΩ drain resistors account for the 2.55 V drop that puts the cascode drain near 3.31 V.

I'm working out the cascode bias: the gate sits near 0.535 V, and with the MMBFJ309 at 1.96 mA the square-law estimate puts its Vgs around -1.44 V, so the cascode source lands near 1.97 V. Next I'm checking the JFE2140's source voltage, which depends on its own Vgs.

I'm checking whether the JFE2140's Vgs(off) spread, which could be as wide as -1 to -4 V, would push its Vds far from the nominal 1.37 V.

I'm checking the cascode at the worst-case Idss of 30 mA with Vp at -4 V, which puts the JFE2140's drain near 3.5 V. That would leave the MMBFJ309's drain at 3.31 V below its source, so the cascode may drop out of saturation.

I'm checking whether the JFE2140 stays in saturation when the MMBFJ309 has a low pinch-off voltage. At around -0.6 V of Vgs, its drain lands near 1.1 V, which leaves only about 0.5 V across it, close to the edge of saturation.

I'm moving on to the MMBFJ309's spread, since its Vgs(off) range of -1 to -4 V and Idss of 12–30 mA could push the cascode out of saturation. I want to see whether the mismatch test and the M1/M2/M3 corners actually cover that, given they mention hand-sorting for production. I also need to check the JFE2140's own Idss and Vgs(off) spread, since I don't have those numbers yet.

I'm checking the tail current source next: the BCM847DS is a dual matched pair, but only one transistor seems to be used per channel, which wastes the match without affecting the simulation. The U1 servo pins the tail node near -1.48 V, so the transistor's Vce is about 2.08 V, and with the -6 V rail the tail current comes to roughly 3.9 mA, though that still depends on the supply.

I'm working out the tail current source now: the supply divider from +6 V to -6 V sets about 4.5 V across the tail resistor, so the tail current scales directly with the total supply. Supply noise on the positive rail would modulate that current, but the 22 µF filter cap rolls it off above about 2.6 Hz, and anything below that is common-mode and rejected by the differential pair. I'm also wondering whether that 22 µF cap's dielectric type matters.

I'm checking the output common-mode range of the composite op-amp: at about 3.31 V on the inputs, the OPA1612 still has roughly 0.7 V of headroom below its upper input limit with the ±6 V rails.

I'm checking whether the OPA1612's common-mode headroom holds up, since its datasheet range may be narrower than the model assumes. The margin of about 0.68 V looks tight once I factor in resistor tolerance and supply variation, and the model may not capture how CMRR degrades near the rail.

I'm checking the OPA1612's input bias current, roughly ±60 nA typical, and the current noise it would push through the 1.3 kΩ drain resistors, which works out to negligible input-referred noise. Next I'm wondering what the JFE2140's transconductance is at 2 mA, since the first-stage gain depends on it.

I'm looking at the input protection now: the S1M diodes on VIN_AC and the BAV199 at VIN_INT, and I'm estimating how much junction capacitance they add at the input node.

I'm going over the input protection again: the S1M diodes and BAV199 add some junction capacitance, but at signal levels it's nonlinear and small. The leakage current is tiny enough that its shot noise stays well below the bias-resistor noise, even at higher temperature. I'm also wondering whether the diodes' generation-recombination and surface leakage, which the model doesn't capture, could add 1/f noise.

I'm checking the input protection limits now: the 12 V precharge through 100 Ω gives a surge of around 120 mA, which the S1M diodes can handle. The BAV199 clamp behind the 4.7 Ω isolation resistor could carry roughly 85 mA if the input sits at about 1 V while the clamp is at 0.6 V, so I want to compare that against its rated forward current.

I'm checking the JFE2140's gate current limit, and whether its rating would be exceeded when the power is off and the gate junction sees the unpowered rails. I'm also looking at how the input protection handles an ESD event, and whether SPICE models the S1M diodes' forward recovery overshoot at all.

I'm considering whether SPICE's standard diode model captures forward recovery, the overshoot that PIN-type rectifiers show during fast turn-on. It doesn't, so the S1M's ESD clamping is not something the simulation can confirm. At nanosecond edges the BAV199 would likely take most of the stress through the 4.7 Ω isolation resistor, and package inductance adds to that.

I'm checking the 12 V hot-plug case now: with the coupling caps starting at 0 V, the 100 Ω precharge path holds the surge to about 120 mA, but once the run-mode switch bypasses it, the surge into the S1M diodes could reach several amps. I'm about to see whether the relay timing covers that.

I'm checking how the BAV199 and the JFE2140's gate share the current once the protection is conducting: at high current the gate-source junction would also forward-bias around 0.5–0.6 V, so the gate would draw part of the surge alongside the clamp.

I'm checking how the JFE2140's gate would handle a 23 mA surge, since I recall its absolute maximum gate current is around 10 mA, and the simulation's diode parameters may not reflect the real sharing. Then I'm looking at the 12 V hot-plug timing: the coupling caps charge almost instantly through the S1M clamp, and the slower decay through the bias resistors happens on a time constant of roughly a second.

I'm checking the S1M clamp's slow recovery tail: a residual of a few hundred millivolts decaying on the roughly one-second time constant would reach the 40× front end and push the output toward saturation. I'm also wondering whether leakage through the capacitor's insulation resistance would put DC on the JFET gate.

I'm looking at whether the 220 kΩ bias resistor turns the coupling capacitor's leakage into a DC offset at the input, roughly 11 mV at VIN_AC and about 0.46 V at the output after the 40× gain. I'm also considering whether the X7R dielectric's leakage noise and slow drift under 12 V bias matter here, since the model doesn't capture them.

I'm checking the JFE2140's gate leakage at elevated temperature against the 220 kΩ bias, and whether the DC coupling with a gain of 40 could push the output toward its rails. I'm also wondering whether the noise simulation's input-referred figure, taken from the gain at V2 with zero source resistance, still holds once the input network is included.

I'm checking the stability margin next: the 49° phase margin on the U5 composite doesn't line up with the 5.76% overshoot I'd expect from a 2nd-order system, so the measurement point or loop-break method may be the difference.

I'm checking whether the Tian probe point breaks both the inner U5 loop around C2 and the outer loop through R2, since the 49° margin and the 5.76% overshoot don't agree and the injection location may explain it.

I'm checking the signoff script to see which loop the Tian probe actually breaks. The OPA843 stage is decompensated, so I'm looking at whether its gain of 21 is safely above the minimum stable gain, and what happens to the gain leg's 470 µF capacitor at low frequency, where the closed-loop gain drops toward 1.

I'm now checking the 10 MHz branch's input network: the 220 Ω resistor in series with the BAV99 clamp and the OPA843's input capacitance could form a pole that limits phase margin, so I want to estimate where it falls.

I'm checking the 10 MHz branch's output range against the stated load: the OPA843 swing is about ±1.45 V into 50 Ω, which leaves plenty of margin over the 3.5 mV peak signal. I'm also confirming that the 0.886 V differential input stays inside the ±1.2 V absolute maximum.

I'm checking the 10 MHz branch's DC offset: the feedback gain is unity at DC because of the 470 µF capacitor, so the output offset comes mostly from the amplifier's input bias current flowing through the 2 kΩ feedback resistor, around 32 mV. The 220 Ω input resistor adds only a few millivolts, so the halved offset at the 50 Ω load is still in the tens of millivolts.

I'm checking the supply rails now: the 4S pack is center-tapped, so each 2S stack gives 6.0–8.4 V. At the 3.0 V/cell end of discharge the 6.0 V stack can't hold a 6.0 V output through LDO dropout, but with the roughly 7.0 V low-battery alarm and about 0.3 V dropout at 10 mA, the 6.3 V minimum input still works. I'm also unsure whether the ±5 V post-regulators draw from the same 2S stacks, since the positive LDOs would sit on the upper stack and the negative ones on the lower.

I'm checking the power rails next: the net ground current of about 1.5 mA and the MCU drawing only from the upper 2S stack would slowly unbalance the pack, though it's minor. I'm also looking at the TPS7A47's 4 µVrms noise and whether supply ripple on the 6 V JFET rail reaches the output through the drain-resistor mismatch, which should be small.

I'm checking the LDO's noise and the 1/f contribution against the RC filter on the 6 V JFET rail, and the result is negligible. The 128 dB versus 110 dB PSRR gap in the mismatched simulation is a concern, though the JFE2140 gm and Cgd mismatch might explain it. Next I want to look at the tail current source.

I'm checking the tail current source: supply noise on the ±6 V filtered rails modulates the tail current, and its common-mode rejection depends on how well the JFET pair matches. Then I'm turning to the MCU, which shares ground with the front end, though that is outside what the simulation covers.

I'm checking whether G6KU-2 is actually a latching relay, since that would mean it doesn't open on power loss, which contradicts the "drops out immediately" claim.

Now I'm thinking about whether the relay's thermal EMF at the contacts could cause DC offset and slow drift into the DC-coupled JFET gate, since the relay sits between the input coupling caps and the gate.

I'm checking whether the relay's thermal EMF could add a slow, microvolt-scale drift at the input. The relay sits in series with the signal path, between the coupling network and the JFET gate, so nothing shunts that voltage. At low frequencies that drift could dwarf the amplifier's few-nanovolt-per-root-hertz noise.

I'm comparing the two channels' noise, since averaging only gains √2 if their noise is uncorrelated, and shared supply noise on the 6 V JFET rail would correlate them. I'm also checking the shared 7 Ω input resistances, which contribute roughly 7% of the noise power.

I'm checking whether the 1.3 nV figure holds at 10 MHz, where the JFET's gate capacitance could start to matter, and whether the noise referred to input is still valid there.

I'm working out where the input pole falls: the 60 pF from the S1M side, the BAV199 and relay capacitances, and the JFET gate capacitance all add up against a 50 Ω source, and I want to see how that limits bandwidth near 10 MHz.

I'm going through the noise model now: I'll check whether the OPA161x and OPA843 models include 1/f and current noise properly, then read the JFE2140 library file to see if its KF parameter matches TI's official model.

I'm going to check the JFE2140 PSpice model next, so I'll open the model files to see how they're set up.

</details>

**工具调用（5）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\jfex140.lib"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\BCM847.lib"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\BAV199.lib"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\OPA843_LT2410.lib"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\README.md"
}
``````

</details>

---

## 步骤 12 — 工具输出  <sub>2026-12-20T17:20:19Z</sub>

``````
Created At: 2026-12-20T12:20:19-05:00
Completed At: 2026-12-20T12:20:19-05:00
Showing lines 1-62 of 62
1: * PSpice Model Editor - Version 17.4.0
2: * JFE2140
3: *****************************************************************************
4: * (C) Copyright 2021 Texas Instruments Incorporated. All rights reserved.                                            
5: *****************************************************************************
6: ** This model is designed as an aid for customers of Texas Instruments.
7: ** TI and its licensors and suppliers make no warranties, either expressed
8: ** or implied, with respect to this model, including the warranties of 
9: ** merchantability or fitness for a particular purpose.  The model is
10: ** provided solely on an "as is" basis.  The entire risk as to its quality
11: ** and performance is with the customer
12: *****************************************************************************
13: *
14: * This model is subject to change without notice. Texas Instruments
15: * Incorporated is not responsible for updating this model.
16: *
17: *****************************************************************************
18: *
19: ** Released by: Online Design Tools, Texas Instruments Inc.
20: * Part: JFE2140
21: * Date: 16AUG2021
22: * Model Type: Generic (suitable for all analysis types)
23: * EVM Order Number: N/A 
24: * EVM Users Guide:  N/A 
25: * Datasheet: SLPS730
26: * Created with Shichman and Hodges JFET SPICE modeling
27: *
28: * Model Version: Final 1.0
29: *
30: *****************************************************************************
31: *
32: * Final 1.0
33: * Release to Web.
34: *****************************************************************************
35: * Model Usage Notes:
36: * The following parameters are modeled: 
37: *      Static, large and small signals, and noise parameters
38: *
39: * Use 2 Symbols of JFEx140 to match one unit of JFE2140 device.
40: *
41: *****************************************************************************
42: *$
43: .SUBCKT JFEx140 D G S VCH VCL
44: *****************************************************************************
45: .model DJFEx140 D Is=1e-12 Cjo=0.1pF Rs=190k BV=10
46: .model NJFEx140 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)
47: *
48: J_J1         D G S NJFEx140 
49: D_D1         G D   DJFEx140
50: X_U1         D VCH VCL ESD_OUT_JFEx140
51: X_U2         G VCH VCL ESD_OUT_JFEx140
52: X_U3         S VCH VCL ESD_OUT_JFEx140
53: .ENDS JFEx140
54: *$
55: *
56: .SUBCKT ESD_OUT_JFEx140 OUT VCH VCL
57: .MODEL ESD_SW VSWITCH(RON=50 ROFF=1E12 VON=700E-3 VOFF=100E-3)
58: S1 VCH OUT OUT VCH ESD_SW
59: S2 OUT VCL VCL OUT ESD_SW
60: .ENDS  ESD_OUT_JFEx140
61: *$
62: *
``````


---

## 步骤 13 — 工具输出  <sub>2026-12-20T17:20:19Z</sub>

``````
Created At: 2026-12-20T12:20:19-05:00
Completed At: 2026-12-20T12:20:19-05:00
Showing lines 1-75 of 75
1: **********************************************************
2: *
3: * BCM847DS
4: *
5: * Nexperia
6: *
7: * Matched double NPN/NPN Transistor
8: * IC   = 100 mA
9: * VCEO = 45 V 
10: * hFE  = 200 - 450 @ 5V/2mA
11: *
12: *
13: *
14: *
15: * Package pinning does not match Spice model pinning.
16: * Package: SOT 457
17: * 
18: * Package Pin 1;4: Emitter     	TR1;TR2
19: * Package Pin 2;5: Base        	TR1;TR2
20: * Package Pin 3;6: Collector   	TR2;TR1
21: *
22: *
23: * Extraction date (week/year): 14/2006
24: * Spicemodel does not include temperature dependency
25: *
26: **********************************************************
27: *#
28: * Please note: The following model is to be used twice in 
29: * schematic due to equality of both Transistors.
30: *
31: .SUBCKT BCM847DS 1 2 3
32: Q1 1 2 3 MAIN
33: .MODEL MAIN NPN
34: +     IS = 1.822E-14 
35: +     NF = 0.9932 
36: +     ISE = 2.894E-16 
37: +     NE = 1.4 
38: +     BF = 324.4 
39: +     IKF = 0.109 
40: +     VAF = 82 
41: +     NR = 0.9931 
42: +     ISC = 9.982E-12 
43: +     NC = 1.763 
44: +     BR = 8.29 
45: +     IKR = 0.09 
46: +     VAR = 17.9 
47: +     RB = 10 
48: +     IRB = 5E-06 
49: +     RBM = 5 
50: +     RE = 0.649 
51: +     RC = 0.7014 
52: +     CJE = 1.244E-11 
53: +     VJE = 0.7579 
54: +     MJE = 0.3656 
55: +     TF = 4.908E-10 
56: +     XTF = 9.51 
57: +     VTF = 2.927 
58: +     ITF = 0.3131 
59: +     PTF = 0 
60: +     CJC = 3.347E-12 
61: +     VJC = 0.5463 
62: +     MJC = 0.391 
63: +     XCJC = 0.6193 
64: +     TR = 9E-08 
65: +     CJS = 0 
66: +     VJS = 0.75 
67: +     MJS = 0.333 
68: +     XTB = 0 
69: +     XTI = 3 
70: +     EG = 1.11 
71: +     FC = 0.979
72: +     KF = 1.44E-14
73: +     AF = 1
74: .ENDS
75: *
(no newline at end of file)
``````


---

## 步骤 14 — 工具输出  <sub>2026-12-20T17:20:19Z</sub>

``````
Created At: 2026-12-20T12:20:19-05:00
Completed At: 2026-12-20T12:20:19-05:00
Showing lines 1-17 of 17
1: * Nexperia BAV199 SOT-23 Dual Series Diode
2: .SUBCKT BAV199 P1_A1 P2_K2 P3_COM
3: D1 P1_A1 P3_COM BAV199_CHIP
4: D2 P3_COM P2_K2 BAV199_CHIP
5: .MODEL BAV199_CHIP D
6: + IS=805.84E-18
7: + N=1.0246
8: + RS=50.000E-3
9: + IKF=362.16E-6
10: + CJO=1.9002E-12
11: + M=.35193
12: + VJ=1.2722
13: + ISR=298.95E-15
14: + BV=113.30
15: + IBV=10
16: + TT=1.0230E-6
17: .ENDS BAV199
``````


---

## 步骤 15 — 工具输出  <sub>2026-12-20T17:20:19Z</sub>

``````
Created At: 2026-12-20T12:20:19-05:00
Completed At: 2026-12-20T12:20:19-05:00
Encountered error in step execution: file "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\OPA843_LT2410.lib" appears to be a binary file (text/plain; charset=utf-8, 4311 bytes) and cannot be read as text
``````

**错误**：file "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\models\\OPA843_LT2410.lib" appears to be a binary file (text/plain; charset=utf-8, 4311 bytes) and cannot be read as text


---

## 步骤 16 — 工具输出  <sub>2026-12-20T17:20:19Z</sub>

``````
Created At: 2026-12-20T12:20:19-05:00
Completed At: 2026-12-20T12:20:19-05:00
Showing lines 1-14 of 14
1: # 共享 LTspice 模型库 (`Simulation/models/`)
2: 
3: 本目录是整个工程唯一的器件模型与符号库，所有仿真版本分支共用，不再按实验文件夹重复复制。
4: 
5: ## 重要说明
6: 1. **已修复的绝对路径**：`BAV199.asy`、`BC847.asy`、`JFE150.asy`、`OPA2822.asy`、`OPA855.asy` 原先硬编码指向已归档的 `Simulation/LTspice/`，现已改为相对同目录的文件名。
7: 2. **`jfex140.lib` 的版本差异**：
8:    - `sim/v1-supply-change`、`sim/v2-no-out4` 保留当时的 `KF=0.2e-18`；
9:    - `sim/v3-low-id-high-rd`、`sim/v4-psrr-measure`、`sim/v5-3branch`（及 `main`）使用 `KF=0.04e-18`。
10: 3. **在 LTspice GUI 中打开 `.asc` 原理图前（只需配置一次）**：
11:    - 打开 `Settings` → `Sym. & Lib. Search Paths`；
12:    - 将本目录绝对路径（例如 `C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models`）加入 **Symbol Search Path** 和 **Library Search Path**。
13: 4. **运行 `.cir` 网表**：
14:    - 已全部使用相对路径 `.lib ..\models\...`（测试子目录为 `..\..\..\models\...`），无需任何额外配置即可直接运行。
``````


---

## 步骤 17 — Gemini  <sub>2026-12-20T17:20:19Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm checking the JFE2140 netlist: the JFEx140 note says two symbols make one dual unit, so U2 and U3 together are that device. I also see the KF parameter was changed from 0.2e-18 to 0.04e-18, and I'm wondering whether that differs from the original TI model value.

I'm suspicious that someone changed the TI model's KF from 0.2e-18 to 0.04e-18, since the comment claims 0.04e-18 is the default, so I want to check the git history of jfex140.lib. I also work out the NJF operating point at 1.96 mA, which gives Vgs ≈ -0.61 V and a transconductance of only about 10.6 mS. From that, the SPICE thermal noise comes to roughly 1 nV/√Hz, before the 8 Ω source resistance adds its own contribution.

I'm checking the noise numbers: the single-JFET estimate lands around 1.17 nV/√Hz, and after the diff pair, resistor, and common-source terms the total comes to about 1.29 nV/√Hz, close to the 1.277 I had. Now I'm comparing that against the JFE2140 datasheet's quoted 0.9 nV/√Hz at 1 kHz, which was taken at a different bias current, and I need to check the exact test condition.

Now I'm working out the 1/f noise from the SPICE flicker term, dividing the KF parameter by the transconductance squared to get the input-referred value. With KF at 0.04e-18 that comes to roughly 0.26 nV/√Hz at 10 Hz, so the corner is negligible, and I'm checking what the 2.6e-18 value would do.

Now I'm checking the JFE2140 datasheet for its 10 Hz noise figure, since my 1/f estimate depends on that.

I'm working out the JFET's saturation current from the model parameters, getting about 13.5 mA, and I want to compare that against the JFE2140 datasheet's IDSS range. I'll also look at the corner definitions for the model's process variants and check whether the ESD clamp structure in the subcircuit matches the real part.

I'm now checking the ESD clamp in the subcircuit against the real part's pinout, since the model uses a VSWITCH with 50 Ω on-resistance to the rails. I recall the JFE150 and JFE2140 have VCH and VCL clamp pins, so the model's protection structure may well match the hardware.

I'm now looking at how the ESD clamp is modeled: a VSWITCH with a 0.7 V on-threshold and 50 Ω on-resistance, which is a crude stand-in for the real diodes. That matters because the power-off backfeed currents (23.69 mA for the JFET, 4.00 mA for U1) rest on this switch, so they may not be reliable. I also notice VON (0.7 V) is set above VOFF (0.1 V), which would introduce hysteresis and could cause history-dependent behavior in transient runs.

I'm looking at the gate-drain diode in the JFET model, which has a 190k series resistance and runs in parallel with the NJF's gate junction. I also want to confirm whether the VCH and VCL clamp pins in the netlist are wired the same way in the KiCad schematic, and how the gate clamps at ±6 V compare with the BAV199 clamping first.

I'm checking whether the OPA843 library file is UTF-16 encoded, so I'll read it through PowerShell.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "$b=[IO.File]::ReadAllBytes(\"Simulation\\models\\OPA843_LT2410.lib\"); ($b[0..20] | % { $_.ToString(\"X2\") }) -join ' '; [Text.Encoding]::UTF8.GetString($b) -replace \"[^\\x09\\x0A\\x0D\\x20-\\x7E]\", \"?\"",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Read OPA843 model bytes"
}
``````

</details>
<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "git log --oneline -n 40; git log --oneline --follow -- Simulation/models/jfex140.lib; git tag",
  "WaitMsBeforeAsync": 8000,
  "toolSummary": "Git history check"
}
``````

</details>

---

## 步骤 18 — 工具输出  <sub>2026-12-20T17:20:46Z</sub>

``````
Created At: 2026-12-20T12:20:46-05:00
Completed At: 2026-12-20T12:20:50-05:00
Command exited with code 0.

Command output:
2A 20 4C 6F 63 61 6C 20 77 6F 72 6B 61 72 6F 75 6E 64 20 66 6F
* Local workaround for LTspice 24.1.0 POLY evaluation regression.
* Only six algebraically linear dependent sources rewritten; all other content retained.
* OPA843
*****************************************************************************
* (C) Copyright 2011 Texas Instruments Incorporated. All rights reserved.                                            
*****************************************************************************
** This model is designed as an aid for customers of Texas Instruments.
** TI and its licensors and suppliers make no warranties, either expressed
** or implied, with respect to this model, including the warranties of 
** merchantability or fitness for a particular purpose.  The model is
** provided solely on an "as is" basis.  The entire risk as to its quality
** and performance is with the customer.
*****************************************************************************
*
* This model is subject to change without notice. Texas Instruments
* Incorporated is not responsible for updating this model.
*
*****************************************************************************
*
** Released by: Analog eLab Design Center, Texas Instruments Inc.
* Part: OPA843
* Date: 08JUL2011
* Model Type: ALL IN ONE
* Simulator: PSPICE
* Simulator Version: 16.0.0.p001
* EVM Order Number: N/A
* EVM Users Guide: N/A
* Datasheet: SBOS268C ? DECEMBER 2002 ? DECEMBER 2008
*
* Model Version: 1.0
*
*****************************************************************************
* 
* Updates:
*
* Version 1.0 : 
* Release to Web
*
*****************************************************************************
* NOTES:
*   1- Uses a multiple pole-zero topology
*   2- For better convergence during transient analysis set:
*        .OPTIONS  ITL4=40
*   3- This macromodel predicts room temperature performance
*      (T = 27 deg C) for: DC, small-signal AC, noise, and
*      transient simulations
*   4- This macromodel does not predict: distortion
*      (harmonic, intermod, diff. gain & phase, ...),
*      temperature effects, board parasitics, differences
*      between package styles, and process changes
*
* CONNECTIONS:
*              Non-Inverting Input         
*              | Inverting Input
*              | |  Positive Power Supply    
*              | |  |  Negative Power Supply
*              | |  |  |  Output
*              | |  |  |  |  
*              | |  |  |  |  
*****************************************************************************
.SUBCKT OPA843 + - V+ V- Out 
V_V1         V+ 10 DC 1.4  
D_D1         16 15 DX 1
I_I1         15 V- DC 3.1mA  
V_V2         16 V- DC 1.5  
D_D4         22 Out DX 1
I_I2         V+ V- DC 15.7mA  
R_R16         21 V+  45  
R_R17         V- 25  45  
B_E2 20 0 V={-0.5+0.5*V(V+,V-)}
B_E1 19 0 V={0.05+0.5*V(V-,V+)}
R_R12         15 13  37.5  
R_R13         15 14  37.5  
R_R10         11 10  400  
R_R11         12 10  400  
Q_Q1         11 + 13 NPN8 16
Q_Q2         12 - 14 NPN8 15.812
R_R14         17 0  1000K  
C_C2         17 0  70p  
B_E3 21 22 V={-0.785-V($N_0001)+0.5*V(V+,V-)}
B_E4 24 25 V={-0.785+V($N_0001)+0.5*V(V+,V-)}
D_D2         19 $N_0001 DX 1
D_D3         $N_0001 20 DX 1
L_L8         18 $N_0001  1mH  
C_C15         0 $N_0001  .07F  
G_G4 0 18 17 0 1e-6
G_G3 0 17 12 11 35m
R_R15         18 0  1400K  
C_C16         0 +  1.1p  
D_D5         Out 24 DX 1
C_C13         0 -  500f  
.ENDS OPA843

* DX D model
* updated using Model Editor release 9.2.1 on 02/26/02 at 11:51
* The Model Editor is a PSpice product.
.MODEL DX D
+ IS=1.0000E-15  
*
.MODEL NPN8 NPN 
+ IS = 7.604E-18 BF = 1.570E+02 NF = 1.000E+00 VAF= 7.871E+01 

+ IKF= 3.975E-02 ISE= 3.219E-14 NE = 2.000E+00 BR = 7.614E-01 NR = 1.000E+00 

+ VAR= 1.452E+00 IKR= 8.172E-02 ISC= 7.618E-21 NC = 1.847E+00 RB = 0.800E+02 

+ IRB= 0.000E+00 RBM= 2.400E+00 RE = 2.520E+00 RC = 1.270E+02 CJE= 0.120E-13 

+ VJE= 7.591E-01 MJE= 5.406E-01 TF = 1.213E-11 XTF= 2.049E+00 VTF= 1.813E+00 

+ ITF= 4.293E-02 PTF= 0.000E+00 CJC= 0.608E-14 VJC= 6.666E-01 MJC= 4.509E-01 

+ XCJC=8.450E-02 TR= 4.000E-11 CJS= 1.160E-13 VJS= 5.286E-01 MJS= 4.389E-01 

+ XTB= 1.022E+00 EG= 1.120E+00 XTI= 1.780E+00 KF= 9.5e-15 AF= 1 FC= 8.273E-01

*$

``````

退出码：`0`


---

## 步骤 19 — 工具输出  <sub>2026-12-20T17:20:47Z</sub>

``````
Created At: 2026-12-20T12:20:47-05:00
Completed At: 2026-12-20T12:20:50-05:00
Command exited with code 0.

Command output:
d8af4bd sim(v13): freeze 5 P0 fixes + 2 P1 polish upgrades and P1 envelope suite
0abb17c docs(v12): close all P0 checks (high-gm/open-input/secondary-loops/Direct PTC) and update cross-PC handoff
a2b9467 docs(v12): add post-stage IC split comments, common-GND power spec, and detailed P1 hardware/BOM guide
d93da09 docs(v12): sync README/HANDOFF to v12 and add P0/P1/P2 open-issues tracker
b1aef32 sim(v12): 2x2.2uF CL23B, Rbias=220K, R_iso_in=4.7R, R_in_post=470R + self-contained signoff
8264b2a docs(v11): add V11_Freeze_Report and finalize v11 signoff docs
eaec285 sim(v11): integrate 2.2R+S1M+BAV199 input clamp, remove C10/C16, retune C2/C14 to 3.9pF
1489f03 sim(v10): switch to dual-domain +-6.0V FE / +-5.0V Post, Rd=1.3K, GND-bypassed VG, realistic ESR
83a36ea v9: document C2/C10/C14/C16 Miller compensation and C5/C6/C12/C13 parasitic caps in sim files
b9373d4 docs(handoff): update HANDOFF_CONTEXT.md for cross-PC v9 handoff and ignore *.net
8849169 sim(v9): integrate +7V 22R RC decoupling and realistic Cg_B ESR, refresh bias and sign off
841d10f sim(v9-signoff): add final v8 sign-off tests (overload, PCB+mismatch+7V RC, temp, 115pF step)
71d9106 sim(v8): add 4x2.2uF film input DC-blocking, precharge, signal relay, and BAV199 clamp
7d79eca sim(v7): add 50R OUT_10M source termination and archive evaluation report docs
586c827 sim(v6): Rd=1.5K+VG=0.88V, B2 2x OPA1612 cascade, B3 OPA1612 buffer + OPA843
6994d31 sim(v5): add MMBFJ309 cascode mismatch evaluation (DC/AC/Noise/PSRR)
20fd58f sim(v5): add 3-branch ASC schematic and named-only OP bias file
54c9f82 sim(v5): 新方案 三路分级后级 100k/1M/10M + 噪声拆解 + PSRR失配扫描 (shared models/)
25f4147 sim(v4): 粗改供电电源_减小jfet电流，提高Rd_测量PSRR (KF=0.04e-18)
612a6a1 sim(v3): 粗改供电电源_减小jfet电流，提高Rd (KF=0.04e-18)
aa785ca sim(v2): 粗改供电电源_取消同相放大OUT4 (KF=0.2e-18)
044b6e8 sim(v1): archive deprecated LTspice, centralize models/ (KF=0.2e-18), version 粗改供电电源
0d86696 Add HANDOFF_CONTEXT.md and new 3-branch post-stage simulation
ef4fb8e 衡量PSRR
af2abc5 终于想起来推了
4c4e06e 虚拟地是错误的，几个不同电位的地平面还要低阻抗，你就lay吧，能lay出来就nm有鬼了
97b4a51 仿真：以本地文件为准
117fe2f sfad
a82feb5 ss
43f3514 合并
d9f56dd 优化仿真
981b542 simulation
0183697 catI
b0c4397 原理图
cfa7e05 原理图
60ecbb0 指标微调，器件选型
ea06270 3
6c70c38 Final Version Simulation?
2f1c370 1.45nV//hz
14cfe22 secnond
612a6a1 sim(v3): 粗改供电电源_减小jfet电流，提高Rd (KF=0.04e-18)
044b6e8 sim(v1): archive deprecated LTspice, centralize models/ (KF=0.2e-18), version 粗改供电电源
6c70c38 Final Version Simulation?
6d74f69 first commit
backup-pre-reorg-20261219
sim-v10-dual-rail
sim-v11-signoff
sim-v12-signoff
sim-v13-signoff
sim-v8-baseline
sim-v9-signoff

``````

退出码：`0`


---

## 步骤 20 — Gemini  <sub>2026-12-20T17:20:50Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm checking the OPA843 model: it's a 2011 TI part with two BJT inputs, and its only noise sources are the shot and thermal noise of Q1 and Q2. I'm also looking at its supply behavior, since the output stage seems to track the supply midpoint.

Now I'm noticing the model's output is referenced to ground internally, so supply variations wouldn't couple through, and a few component values look odd enough to check. I also want to verify the hand-converted behavioral sources against the original model, and pull the original JFET KF value from the first commit.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "git log --all --format=\"%h %ad %s\" --date=short -- \"*jfex140.lib\" | Select-Object -First 20; foreach($c in (git log --all --format=\"%h\" -- \"*jfex140.lib\")) { $f = git show --name-only --format=\"\" $c | Select-String \"jfex140\"; foreach($p in $f){ $line = git show \"${c}:$($p.Line)\" 2>$null | Select-String \"KF=\"; \"$c $($p.Line) :: $line\" } }",
  "WaitMsBeforeAsync": 10000,
  "toolSummary": "Trace KF changes in history"
}
``````

</details>

---

## 步骤 21 — 工具输出  <sub>2026-12-20T17:21:01Z</sub>

``````
Created At: 2026-12-20T12:21:01-05:00
Completed At: 2026-12-20T12:21:05-05:00
Command exited with code 0.

Command output:
612a6a1 2026-12-19 sim(v3): 粗改供电电源_减小jfet电流，提高Rd (KF=0.04e-18)
044b6e8 2026-12-19 sim(v1): archive deprecated LTspice, centralize models/ (KF=0.2e-18), version 粗改供电电源
0d86696 2026-12-19 Add HANDOFF_CONTEXT.md and new 3-branch post-stage simulation
ef4fb8e 2026-12-14 衡量PSRR
af2abc5 2026-12-07 终于想起来推了
6c70c38 2026-11-16 Final Version Simulation?
6d74f69 2026-11-04 first commit
612a6a1 Simulation/models/jfex140.lib :: .model NJFEx140 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)
044b6e8 Simulation/LTspice/blueprint_bias_handoff/JFEx140.asy :: 
044b6e8 Simulation/LTspice/blueprint_bias_handoff/blueprint_bias_handoff/JFEx140.asy :: 
044b6e8 Simulation/LTspice/blueprint_bias_handoff/jfex140.lib :: 
044b6e8 Simulation/LTspice/jfex140.lib :: 
044b6e8 "Simulation/No_Virtual_GND/\346\226\260\346\226\271\346\241\210_\344\270\211\350\267\257\345\210\206\347\272\247\345\220\216\347\272\247_100k_1M_10M/JFEx140.asy" :: 
044b6e8 "Simulation/No_Virtual_GND/\346\226\260\346\226\271\346\241\210_\344\270\211\350\267\257\345\210\206\347\272\247\345\220\216\347\272\247_100k_1M_10M/jfex140.lib" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220/JFEx140.asy" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220/jfex140.lib" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd/JFEx140.asy" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd/jfex140.lib" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd_\346\265\213\351\207\217PSRR/JFEx140.asy" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd_\346\265\213\351\207\217PSRR/jfex140.lib" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\217\226\346\266\210\345\220\214\347\233\270\346\224\276\345\244\247OUT4/JFEx140.asy" :: 
044b6e8 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\217\226\346\266\210\345\220\214\347\233\270\346\224\276\345\244\247OUT4/jfex140.lib" :: 
044b6e8 Simulation/models/JFEx140.asy :: 
044b6e8 Simulation/models/jfex140.lib :: .model NJFEx140 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.2e-18 FC=0.5)
0d86696 "Simulation/No_Virtual_GND/\346\226\260\346\226\271\346\241\210_\344\270\211\350\267\257\345\210\206\347\272\247\345\220\216\347\272\247_100k_1M_10M/JFEx140.asy" :: 
0d86696 "Simulation/No_Virtual_GND/\346\226\260\346\226\271\346\241\210_\344\270\211\350\267\257\345\210\206\347\272\247\345\220\216\347\272\247_100k_1M_10M/jfex140.lib" :: 
ef4fb8e "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd_\346\265\213\351\207\217PSRR/JFEx140.asy" :: 
ef4fb8e "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd_\346\265\213\351\207\217PSRR/jfex140.lib" :: 
af2abc5 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220/JFEx140.asy" :: 
af2abc5 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220/jfex140.lib" :: 
af2abc5 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd/JFEx140.asy" :: 
af2abc5 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\207\217\345\260\217jfet\347\224\265\346\265\201\357\274\214\346\217\220\351\253\230Rd/jfex140.lib" :: 
af2abc5 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\217\226\346\266\210\345\220\214\347\233\270\346\224\276\345\244\247OUT4/JFEx140.asy" :: 
af2abc5 "Simulation/No_Virtual_GND/\347\262\227\346\224\271\344\276\233\347\224\265\347\224\265\346\272\220_\345\217\226\346\266\210\345\220\214\347\233\270\346\224\276\345\244\247OUT4/jfex140.lib" :: 
6c70c38 Simulation/LTspice/blueprint_bias_handoff/JFEx140.asy :: 
6c70c38 Simulation/LTspice/blueprint_bias_handoff/blueprint_bias_handoff/JFEx140.asy :: 
6c70c38 Simulation/LTspice/blueprint_bias_handoff/blueprint_bias_handoff/jfex140.lib :: .model NJFEx140 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.2e-18 FC=0.5)
6c70c38 Simulation/LTspice/blueprint_bias_handoff/jfex140.lib :: .model NJFEx140 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.2e-18 FC=0.5)
6d74f69 Simulation/LTspice/JFEx140.asy :: 
6d74f69 Simulation/LTspice/jfex140.lib :: .model NJFEx140 NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.2e-18 FC=0.5)

``````

退出码：`0`


---

## 步骤 22 — Gemini  <sub>2026-12-20T17:21:05Z</sub>

<details><summary>思考过程（thinking）</summary>

The first commit used KF=0.2e-18, probably TI's original value, but v3 changed it to 0.04e-18, five times lower. That means the headline model numbers come out more optimistic than TI's own, even though they also cite TI's calibrated KF=2.6e-18. The shared library file itself seems to have been altered, so the headline 10 Hz=1.688 result rests on a modified model. Now I'm going to look at the

I'm going to check the key reports next: the V13 freeze, the V13 signoff, the P1 envelope, the mmbfj309 mismatch, and the noise breakdown. I also want to look through the scripts for methodology flaws, such as how THD is measured, where the probe sits, and how the corners are defined. I'll start with the V13 freeze report and the signoff results.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\tests\\signoff_v13\\SIGNOFF_V13_RESULTS.md"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\docs\\V13_Freeze_Report.md"
}
``````

</details>

---

## 步骤 23 — 工具输出  <sub>2026-12-20T17:21:11Z</sub>

``````
Created At: 2026-12-20T12:21:11-05:00
Completed At: 2026-12-20T12:21:12-05:00
Showing lines 1-97 of 97
1: # `v13` 全量 Signoff 回归报告
2: 
3: > **脚本**：[run_signoff_v13.py](run_signoff_v13.py)（直接读取 `v13` 主网表 `New_3Branch_100k_1M_10M.cir`，无补丁脚本）
4: > **仿真耗时**：`515.1 s`（LTspice `solver=alt`，真实负载 `1 MΩ // 115 pF` & `50 Ω`）
5: > **`.asc → .net` vs `.cir` 最大差异**：**`0.000e+00 dB`**（`OUT_100K=70.001573` / `OUT_1M=69.999514` / `OUT_10M=52.363852 dB`）
6: 
7: ## 一、AC 频响、`|Z_in|` 与阶跃
8: 
9: - **`|Z_in| @ 10 Hz`**：**`215.07 kΩ`**（`Rbias_ac = 220 kΩ`）
10: - **`OUT_100K`（`Rs=0 / 50 Ω`）**：`70.0002 dB`，`[3.39 Hz, 103.00 kHz]`
11: - **`OUT_1M`（`Rs=0 / 50 Ω`）**：`69.9981 dB`，`[5.21 Hz, 0.986 MHz]`
12: - **`OUT_10M`（`Rs=0 / 50 Ω`）**：`52.3639 / 52.3618 dB`，`f_hi = 11.947 / 11.727 MHz`，`10 MHz = -1.416 / -1.489 dB`，`pkMid = +0.001 dB`，`pkHF = -26.15 dB`
13: - **`100 µV` 阶跃（`Rs=50 Ω`）**：`OS = 5.76%`，`t_r = 31.72 ns`，`tail = 0.06907 mV`
14: - **四轨磁珠退耦压降**：`+6V_FE_FILT = 5.99365 V`（降 `6.35 mV`）、`-6V_FE_FILT = -5.99391 V`（降 `6.09 mV`）、`+5V_POST_FILT = 4.99127 V`（降 `8.73 mV`）、`-5V_POST_FILT = -4.99137 V`（降 `8.63 mV`）、`6V_JFET = 5.86029 V`
15: 
16: ## 二、全部 7 路闭环 Tian 稳定性（`100 Hz – 500 MHz`）
17: 
18: | 环路 | `T@1kHz` (dB) | 自检差 (dB) | `UGF` (MHz) | **`PM` (°)** | `GM` (dB) |
19: | :--- | ---: | ---: | ---: | ---: | :--- |
20: | `U5` | 88.96 | -0.219 | 11.347 | **49.34** | 无穿越 |
21: | `U1` | 99.09 | +0.000 | 57.847 | **87.53** | 无穿越 |
22: | `U_BUF` | 99.17 | +0.020 | 34.016 | **46.36** | 无穿越 |
23: | `U_B1` | 61.08 | -0.011 | 19.678 | **68.58** | 无穿越 |
24: | `U_B2a` | 79.11 | -0.040 | 20.877 | **71.34** | 无穿越 |
25: | `U_B2b` | 81.00 | -0.094 | 19.631 | **71.60** | 无穿越 |
26: | `U_B3` | 80.58 | -2.703 | 27.042 | **83.73** | 22.45 |
27: 
28: ## 三、工艺角回归（`NOM / M1 / M2 / M3` + `SHG` 浅夹断高 `gm` 参考）
29: 
30: | 工艺角 | 温度 | `Vds(U2)` | `Vds(JF1)` | `U5 CM` | `U1 CM` | `f_hi` (MHz) | `err@10M` (dB) | `pkMid` (dB) | **`PM` (°)** |
31: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
32: | `NOM` | `27°C` | 1.3740 | 1.3516 | +0.6828 | +2.5199 | 11.725 | -1.489 | +0.001 | **49.34** |
33: | `M1` | `27°C` | 1.1738 | 1.5492 | +0.6841 | +2.5199 | 11.849 | -1.367 | +0.001 | **48.52** |
34: | `M2` | `27°C` | 1.1448 | 1.5975 | +0.6665 | +2.5202 | 11.850 | -1.347 | +0.001 | **48.82** |
35: | `M3` | `27°C` | 1.1891 | 1.1282 | +0.6894 | +2.5199 | 9.036 | -3.860 | +0.000 | **54.53** |
36: | `SHG` | `0°C` | 1.5239 | 1.3775 | +0.6827 | +2.5199 | 17.530 | +2.137 | +2.585 | **37.11** |
37: 
38: ## 四、输入等效噪声（`Rs = 0 Ω`, `nV/√Hz`）
39: 
40: | 模型 / 节点 | 1 Hz | 10 Hz | 100 Hz | 1 kHz | 100 kHz | 1 MHz | 10 MHz |
41: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
42: | 模型 `KF=0.04e-18` / `OUT_100K` | 10.019 | 1.688 | 1.291 | 1.278 | 1.277 | 1.278 | 1.294 |
43: | 模型 `KF=0.04e-18` / `OUT_10M` | 11.277 | 2.011 | 1.337 | 1.284 | 1.278 | 1.278 | 1.295 |
44: | TI 手册 `KF=2.6e-18` / `OUT_100K` | 12.075 | 2.697 | 1.452 | 1.296 | 1.278 | 1.278 | 1.294 |
45: | TI 手册 `KF=2.6e-18` / `OUT_10M` | 13.138 | 2.910 | 1.493 | 1.301 | 1.278 | 1.278 | 1.295 |
46: 
47: ## 五、四轨独立 PSRR（`NOM` & `M1` 失配，dB）与磁珠传递函数
48: 
49: - **四轨磁珠传递函数（`10 Hz – 100 MHz`）**：`+6V_FE` 峰化 **`-0.0011 dB`**（`100k/1M/10M = -9.2/-28.3/-58.0 dB`）；`-6V_FE` 峰化 **`-0.0006 dB`**（`-9.1/-28.1/-58.0 dB`）；`+5V_POST` 峰化 **`-0.0000 dB`**（`-9.1/-28.2/-58.0 dB`）；`-5V_POST` 峰化 **`-0.0000 dB`**（`-9.1/-28.1/-58.0 dB`）。
50: 
51: | 模式 / 电源轨 / 节点 | 100 Hz | 1 kHz | 10 kHz | 100 kHz | 1 MHz | 10 MHz |
52: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
53: | `NOM` / `+6V_FE` / `OUT_100K` | 128.2 | 113.6 | 97.7 | 89.0 | 117.2 | 164.0 |
54: | `NOM` / `+6V_FE` / `OUT_10M` | 128.2 | 113.6 | 97.7 | 86.1 | 85.2 | 94.7 |
55: | `NOM` / `-6V_FE` / `OUT_100K` | 139.4 | 120.2 | 101.0 | 92.2 | 120.3 | 165.9 |
56: | `NOM` / `-6V_FE` / `OUT_10M` | 139.4 | 120.2 | 100.9 | 89.3 | 88.3 | 96.6 |
57: | `NOM` / `+5V_POST` / `OUT_100K` | 146.8 | 126.8 | 107.6 | 98.8 | 127.0 | 177.5 |
58: | `NOM` / `+5V_POST` / `OUT_10M` | 114.7 | 114.5 | 106.6 | 95.5 | 94.7 | 108.5 |
59: | `NOM` / `-5V_POST` / `OUT_100K` | 150.1 | 130.1 | 110.9 | 102.1 | 130.3 | 179.0 |
60: | `NOM` / `-5V_POST` / `OUT_10M` | 146.7 | 130.5 | 111.3 | 99.6 | 98.8 | 110.8 |
61: | `M1` / `+6V_FE` / `OUT_100K` | 110.2 | 114.4 | 97.7 | 89.0 | 117.2 | 163.9 |
62: | `M1` / `+6V_FE` / `OUT_10M` | 110.2 | 114.4 | 97.7 | 86.1 | 85.2 | 94.6 |
63: | `M1` / `-6V_FE` / `OUT_100K` | 109.0 | 124.1 | 100.9 | 92.1 | 120.3 | 165.8 |
64: | `M1` / `-6V_FE` / `OUT_10M` | 109.0 | 124.1 | 100.9 | 89.3 | 88.3 | 96.5 |
65: | `M1` / `+5V_POST` / `OUT_100K` | 146.8 | 126.8 | 107.6 | 98.8 | 127.0 | 177.5 |
66: | `M1` / `+5V_POST` / `OUT_10M` | 114.7 | 114.5 | 106.6 | 95.5 | 94.7 | 108.5 |
67: | `M1` / `-5V_POST` / `OUT_100K` | 150.1 | 130.1 | 110.9 | 102.1 | 130.3 | 179.0 |
68: | `M1` / `-5V_POST` / `OUT_10M` | 146.7 | 130.5 | 111.3 | 99.6 | 98.8 | 110.8 |
69: 
70: ## 六、带外开关纹波抑制（延时起振 + 整数周期梯形积分均值）
71: 
72: - `OUT_100K` @ `2 mVpk, 500 kHz`：`B1_AMP ∈ [-1.788, +1.785] V`（零削波），`DC 漂移 = +0.052 mV`
73: - `OUT_100K` @ `5 mVpk, 1 MHz`：`B1_AMP ∈ [-2.306, +2.303] V`（零削波），`DC 漂移 = -0.046 mV`
74: - `OUT_1M` @ `5 mVpk, 5 MHz`：`B2a ∈ [-0.682, +0.678] V`，`B2b ∈ [-0.982, +0.987] V`（零削波），`DC 漂移 = +3.848 mV`
75: 
76: ## 七、大信号、THD 与过载保护核验（`Rs = 50 Ω`, `10 kHz`）
77: 
78: - **`3.5 mVpk` 满量程**：`OUT_10M ∈ [-1.4336, +1.4715] V`，`.four 10k` **THD = `0.000000%`**
79: 
80: | 输入幅值 | `I(R_in_b1)` | `I(R_in_b2)` | `I(R_in_buf)` | **`I(R_in_b2b)`** | **`I(R_in_b3)`** | **`\|V_id(OPA843)\|`** | `±6V_FILT` 弹跳 | `±5V_FILT` 弹跳 | `OUT_10M` (V) |
81: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
82: | `10mVpk` | 0.03 mA | 0.00 mA | 0.00 mA | **3.60 mA** | **0.06 mA** | **0.4550 V** | `0.5/0.5 mV` | `15.4/16.9 mV` | `[-1.930, +1.779]` |
83: | `100mVpk` | 3.36 mA | 2.88 mA | 0.01 mA | **4.51 mA** | **10.41 mA** | **0.8833 V** | `6.4/6.4 mV` | `20.9/20.2 mV` | `[-1.933, +1.785]` |
84: | `1Vpk` | 4.68 mA | 4.21 mA | 1.64 mA | **5.97 mA** | **10.41 mA** | **0.8859 V** | `11.2/11.5 mV` | `26.8/21.3 mV` | `[-1.933, +1.785]` |
85: 
86: - **极端 `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）**：`I(R_in_b1) =` **`8.36 mA`**、`I(R_in_b2) =` **`8.92 mA`**、`I(R_in_buf) = 4.32 mA`、`I(R_in_b2b) = 7.70 mA`、`I(R_in_b3) = 10.40 mA`、`|V_id(OPA843)| = 1.1871 V`（全部 `OPA1612` 输入电流 `< 10 mA`：✅ PASS）。
87: 
88: ## 八、无 `.loadbias` 上电与全工况掉电灌流核验（上限 `±10 mA`）
89: 
90: | 工况 | `I(R_in_b1)` | `I(R_in_b2)` | `I(R_in_buf)` | **`I(U1:IN+)`** | **`I(U15:IN+)`** | 结论 |
91: | :--- | ---: | ---: | ---: | ---: | ---: | :---: |
92: | `B1_simul` | 4.67 mA | 4.18 mA | 1.62 mA | **1.41 mA** | **1.41 mA** | ✅ PASS |
93: | `B2_FE_first` | 4.70 mA | 4.70 mA | 6.78 mA | **1.41 mA** | **1.41 mA** | ✅ PASS |
94: | `B4_post_drop` | 4.64 mA | 4.51 mA | 6.50 mA | **0.00 mA** | **0.00 mA** | ✅ PASS |
95: | `B5_FE_sym_1ms` | 3.63 mA | 3.15 mA | 0.06 mA | **4.00 mA** | **4.00 mA** | ✅ PASS |
96: | `B6_FE_sym_5ms` | 2.93 mA | 2.43 mA | 0.06 mA | **3.69 mA** | **3.69 mA** | ✅ PASS |
97: | `B7_FE_neg_first_1ms` | 2.90 mA | 2.40 mA | 0.06 mA | **0.03 mA** | **0.03 mA** | ✅ PASS |
``````


---

## 步骤 24 — 工具输出  <sub>2026-12-20T17:21:11Z</sub>

``````
Created At: 2026-12-20T12:21:11-05:00
Completed At: 2026-12-20T12:21:12-05:00
Showing lines 1-86 of 86
1: # JFE2140 超低噪声前置放大器 — `v13` 仿真审查加固与封版报告
2: 
3: > **更新日期**：2026-12-20  
4: > **当前状态**：`v13` 已合入 5 项 P0 加固 + 2 项 P1 打磨优化（`R_in_b1/b2 = 680 Ω`、`±5V_POST` 同款对称阻尼磁珠），并通过自包含全量 Signoff 与 `.asc ↔ .cir` 精确一致校验（`0.000e+00 dB`）；已在本地提交并打标签 **`sim-v13-signoff`**（暂未推送远程）。
5: > **额定输入保护范围**：`12 V` 全工况可靠防护（含关机态/`RUN` 态掉电反冲与 `S1M` 正向恢复滞后）+ `24 V` 偶发裕量。
6: > **接地架构（已定案）**：**`STM32G071`（MCU）+ 模拟前端（`4S 2S+2S` 居中抽头 `GND = 0 V`）+ 金属屏蔽机壳三者共地**。
7: > **关联报告**：
8: > - `v13` 自包含全量回归：[SIGNOFF_V13_RESULTS.md](../tests/signoff_v13/SIGNOFF_V13_RESULTS.md)
9: > - `v13` P1 包络与 BOM 红线：[P1_ENVELOPE_V13_RESULTS.md](../tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)
10: > - `v12` 历史封版与细则：[V12_Freeze_Report.md](V12_Freeze_Report.md)
11: > - `v12` P0 盲区核查：[P0_CHECKS_RESULTS.md](../tests/p0_stability_direct/P0_CHECKS_RESULTS.md) | [AUDIT_V12_RESULTS.md](../tests/audit_v12/AUDIT_V12_RESULTS.md)
12: 
13: ---
14: 
15: ## 一、`v12 → v13` 闭环的 5 项 P0 硬伤与 2 项 P1 打磨优化
16: 
17: | 编号 | 改动内容（标准 E12 / 复用 BOM） | `v12` / 优化前实测隐患 | **`v13` 定版实测结果** |
18: | :---: | :--- | :--- | :--- |
19: | **P0-1** | `R_in_u1/u15 = 1 kΩ` + **`C_u1_inp/u15_inp = 10 nF` C0G 接 `-6V_FE_FILT`** | `±6V_FE` 正常关机时 `C3/C11 (22 µF)` 经 `U1/U15 IN+` 倒灌 **`47.97 mA (5 ms) / 105.61 mA (1 ms)`**（超 `±10 mA` 上限 4.8–10.6×） | `B5_FE_sym_1ms` **`4.00 mA`**、`B6_FE_sym_5ms` **`3.69 mA`**（含 `C_u1_inp` 总引脚电流）；且 `Tian U1 PM` 保持 **`87.53°`** |
20: | **P0-2** | `B2a_OUT → U_B2b IN+` 串联 **`R_in_b2b = 680 Ω`** | `10 mVpk` 轻微过载 `I(U_B2b:IN+) =` **`24.43 mA`**、`1 Vpk` 达 **`35.55 mA`** | `10 mV / 100 mV / 1 Vpk`：**`3.60 / 4.51 / 5.97 mA`**（均 `< 10 mA`） |
21: | **P0-3** | `BUF_OUT → U_B3 (OPA843) IN+` 串联 **`R_in_b3 = 220 Ω`** + 反并联 **`BAV99`** | `100 mV / 1 Vpk` 过载 `\|V_id(OPA843)\| =` **`3.16 / 3.19 V`**（超手册 `±1.2 V` 绝对最大值 2.6×） | `100 mV / 1 Vpk`：**`0.8833 / 0.8859 V`**（留 `0.31 V` 裕量），`I(R_in_b3) ≤ 10.41 mA`，`3.5 mVpk` **THD = `0.000000%`** |
22: | **P0-4** | 合入反馈环内有源滤波：**`Cf_B1=120 pF, Clp_B1=5.6 nF`**；**`Cf_B2a=82 pF, Cf_B2b=100 pF, Clp_B2=390 pF`** | `2 mV/500 kHz` 与 `5 mV/1 MHz` 带外纹波将 `B1_AMP/B2b_OUT` 硬削波至 `±4.5 V` 并整流 | `OUT_100K` **`103.00 kHz`**、`OUT_1M` **`0.986 MHz`**（含 `115 pF`）；`2 mV/500 kHz` `B1_AMP ∈ [-1.788, +1.785] V`（`DC` 漂移 **`+0.052 mV`**）；`5 mV/1 MHz` `DC` 漂移 **`-0.046 mV`**；`5 mV/5 MHz` `B2a ∈ [-0.682, +0.678] V`、`B2b ∈ [-0.982, +0.987] V`（零削波，`DC` 漂移 `+3.848 mV`） |
23: | **P0-5** | `+6V_FE` 与 `-6V_FE` 对称加装**阻尼铁氧体磁珠**（`BLM18PG601SN1` / `MPZ1608S601A` 级：`0.25 Ω` DCR + `1.2 µH // 600 Ω` + `22 µF (ESR=0.3 Ω, Lser=2 nH) // 100 nF // 10 nF`） | 旧文档写“`-6V_FE` 对称 `15 Ω`”但从未仿真（`24.25 mA × 15 Ω = 0.364 V` 压降且有共阻抗耦合风险） | 压降仅 **`6.35 / 6.09 mV`**，传递峰化 **`-0.0011 / -0.0006 dB`**；`1 Vpk` 轨弹跳 **`11.2 / 11.5 mVpp`**；`10 MHz` **`PSRR+ = 94.7 dB`（`+58.0 dB`）**、**`PSRR- = 96.6 dB`（`+57.9 dB`）** |
24: | **P1-1** | `R_in_b1 / R_in_b2` 由 `470 Ω` 统一复用 **`680 Ω`**（与 `R_in_b2b` 同料号；`R_in_buf` 维持 `470 Ω`） | 极端 `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）下 `I_b1 = 10.99 mA`、`I_b2 = 11.57 mA`（微超 `10 mA`） | 翻转峰值降至 **`I_b1 = 8.36 mA`、`I_b2 = 8.92 mA`**、`I_buf = 4.32 mA`、`I_b2b = 7.70 mA`（全部 `OPA1612` `< 10 mA` ✅；`\|V_id(OPA843)\| = 1.1871 V`） |
25: | **P1-2** | `+5V_POST` 与 `-5V_POST` 同步加装同款**对称阻尼铁氧体磁珠** | `M1` 失配下 `±5V_POST` `10 MHz PSRR` 仅 `50.5 / 52.8 dB`，对应允许 LDO 噪声红线仅 `96.0 / 125.2 nV/√Hz` | 压降仅 **`8.73 / 8.63 mV`**，传递峰化 **`-0.0000 / -0.0000 dB`**；`1 Vpk` 轨弹跳 **`26.8 / 21.3 mVpp`**；`10 MHz` **`PSRR+ = 108.5 dB`（`+58.0 dB`）**、**`PSRR- = 110.8 dB`（`+58.0 dB`）** |
26: 
27: > **关键设计修正记录**：初版 `v13` 尝试单独加 `R_in_u1 = 1 kΩ` 时，因 `OPA161x` 内部 `C_C_DIFF = 8 pF` 与 `1 kΩ` 形成相移极点导致 `Tian U1 PM` 跌至 `40.95°`；补加 `C_u1_inp / C_u15_inp = 10 nF C0G` 到 `-6V_FE_FILT` 后，**`PM` 完整恢复至 `87.53°`** 且总引脚灌流仍仅 `4.00 mA`。同时 `R_in_b3` 由 `470 Ω` 调至 `220 Ω`（复用 `Rsum1/2` 同料号），将 `OUT_10M` `10 Hz` 噪声（`OPA843` `1/f` 电流噪声 × `R_in_b3`）从 `2.583 / 3.331` 压回 **`2.011 / 2.910 nV/√Hz`**（`100 kHz` 仅 `1.278 nV/√Hz`）。
28: 
29: ---
30: 
31: ## 二、`v13` 定版核心实测指标
32: 
33: - **一致性校验**：`New_3Branch_100k_1M_10M.asc → .net` 与 `.cir` 增益差异 **`0.000e+00 dB`**（`70.001573 / 69.999514 / 52.363852 dB`）。
34: - **AC 频响与 `|Z_in|`**（真实负载 `1 MΩ // 115 pF` & `50 Ω`）：
35:   - `|Z_in| @ 10 Hz`：**`215.07 kΩ`**
36:   - `OUT_100K`：`70.0002 dB`，`[3.39 Hz, 103.00 kHz]`
37:   - `OUT_1M`：`69.9981 dB`，`[5.21 Hz, 0.986 MHz]`
38:   - `OUT_10M`（`50 Ω` 端接）：`52.3639 / 52.3618 dB`，`f_hi =` **`11.947 / 11.727 MHz`**（`Rs = 0 / 50 Ω`），`10 MHz =` **`-1.416 / -1.489 dB`**，`pkMid = +0.001 dB`，`pkHF = -26.15 dB`
39:   - `100 µV` 阶跃（`Rs = 50 Ω`）：`OS = 5.76%`，`t_r = 31.72 ns`，`tail = 0.06907 mV`
40:   - 四轨磁珠退耦压降：`+6V_FE_FILT = 5.99365 V`（降 `6.35 mV`）、`-6V_FE_FILT = -5.99391 V`（降 `6.09 mV`）、`+5V_POST_FILT = 4.99127 V`（降 `8.73 mV`）、`-5V_POST_FILT = -4.99137 V`（降 `8.63 mV`）、`6V_JFET = 5.86029 V`
41: - **全部 7 路闭环 Tian 稳定性**（`100 Hz – 500 MHz`）：
42:   - `U5` **`49.34°`** | `U1` **`87.53°`** | `U_BUF` **`46.36°`** | `U_B1` **`68.58°`** | `U_B2a` **`71.34°`** | `U_B2b` **`71.60°`** | `U_B3 (OPA843)` **`83.73°`**（`GM = 22.45 dB`）
43: - **工艺角（`Rs = 50 Ω`）**：`NOM` `49.34°`、`M1` `48.52°`、`M2` `48.82°`、`M3` `54.53°`（所有角 `pkMid ≤ +0.001 dB`）；极端浅夹断高 `gm` 参考角 `SHG (VTO=-0.6V, BETA=55.6m, 0°C, C2=3.65pF, C10=0.2pF)`：`PM = 37.11°`、`pkMid = +2.585 dB`（实板若遇该极端批次可将 `C2/C14` 贴片微调至 `4.7 pF`）。
44: - **输入等效噪声（`Rs = 0 Ω`, `nV/√Hz`）**：
45: 
46: | 口径 / 节点 | `1 Hz` | `10 Hz` | `100 Hz` | `1 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
47: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
48: | 模型 `KF=0.04e-18` / `OUT_100K` | `10.019` | `1.688` | `1.291` | `1.278` | **`1.277`** | `1.278` | `1.294` |
49: | 模型 `KF=0.04e-18` / `OUT_10M` | `11.277` | `2.011` | `1.337` | `1.284` | **`1.278`** | `1.278` | `1.295` |
50: | **TI `SLPS730` 校准 `KF=2.6e-18` / `OUT_100K`** | `12.075` | **`2.697`** | `1.452` | `1.296` | **`1.278`** | `1.278` | `1.294` |
51: | **TI `SLPS730` 校准 `KF=2.6e-18` / `OUT_10M`** | `13.138` | **`2.910`** | `1.493` | `1.301` | **`1.278`** | `1.278` | `1.295` |
52: 
53: - **四轨独立 PSRR（`OUT_10M`, `dB`, `NOM` / `M1` 失配）**：
54:   - `+6V_FE`：`100 Hz = 128.2 / 110.2`、`100 kHz = 86.1 / 86.1`、`1 MHz = 85.2 / 85.2`、**`10 MHz = 94.7 / 94.6`**
55:   - `-6V_FE`：`100 Hz = 139.4 / 109.0`、`100 kHz = 89.3 / 89.3`、`1 MHz = 88.3 / 88.3`、**`10 MHz = 96.6 / 96.5`**
56:   - `+5V_POST`：`100 Hz = 114.7 / 114.7`、`100 kHz = 95.5 / 95.5`、`1 MHz = 94.7 / 94.7`、**`10 MHz = 108.5 / 108.5`**
57:   - `-5V_POST`：`100 Hz = 146.7 / 146.7`、`100 kHz = 99.6 / 99.6`、`1 MHz = 98.8 / 98.8`、**`10 MHz = 110.8 / 110.8`**
58: - **无 `.loadbias` 上电与全工况掉电灌流（`B1–B7`，均 `< ±10 mA`）**：全部 6 工况 PASS，最大 `6.78 mA`（`B2_FE_first` `I(R_in_buf)`，`I_U1/U15 ≤ 4.00 mA`）。
59: - **大信号、THD 与过载**：`3.5 mVpk @ 10 kHz` `OUT_10M ∈ [-1.4336, +1.4715] V`（`THD = 0.000000%`）；`10 mV / 100 mV / 1 Vpk` 下所有 `OPA1612` 输入电流 `≤ 5.97 mA`、`I(R_in_b3) ≤ 10.41 mA`、`|V_id(OPA843)| ≤ 0.8859 V`、`±6V_FE_FILT` 弹跳 `≤ 11.5 mVpp`、`±5V_POST_FILT` 弹跳 `≤ 26.8 mVpp`。极端 `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）：`I_b1 = 8.36 mA`、`I_b2 = 8.92 mA`、`I_buf = 4.32 mA`、`I_b2b = 7.70 mA`、`I_b3 = 10.40 mA`、`|V_id(OPA843)| = 1.1871 V`（均 `< 10 mA` ✅；`OPA843` 仅余 `12.9 mV` 距 `±1.2 V` 绝对最大值，属极端翻转工况）。
60: 
61: ---
62: 
63: ## 三、`v13` 新增 / 更新 BOM 与 PCB 硬约束（合入 `v12` 与 `P1` 包络红线）
64: 
65: 1. **四轨统一对称阻尼铁氧体磁珠退耦（废止旧 `-6V_FE 15 Ω` 建议）**：`+6V_FE`、`-6V_FE`、`+5V_POST`、`-5V_POST` 均采用 **阻尼铁氧体磁珠 `BLM18PG601SN1` / `MPZ1608S601A`（`600 Ω @ 100 MHz`, `DCR ≤ 0.25 Ω`）+ `22 µF`（高 ESR 钽/铝固态或低 Q 电解 `ESR ≈ 0.2–0.5 Ω` 以保过阻尼）`// 100 nF // 10 nF C0G`**；`+6V_FE_FILT` 后仍保留 `Rfilt_6V = 15 Ω` 专供 `6V_JFET`。
66: 2. **`U1 / U15` 关机防倒灌与环路补偿**：`R_in_u1/u15 = 1 kΩ`（薄膜/MELF），并紧贴 `U1/U15` 引脚布置 **`C_u1_inp / C_u15_inp = 10 nF 50 V C0G`** 至 **`-6V_FE_FILT`**（禁接 GND）。
67: 3. **后级过载保护与复用料号**：
68:    - **`R_in_b1 / R_in_b2 / R_in_b2b = 680 Ω`**（统一复用同料号，保障极端 `Csum` 饱充翻转 `< 10 mA`）、`R_in_buf = 470 Ω`；
69:    - `R_in_b3 = 220 Ω`（复用 `Rsum1/2`）+ **`B3_INP` 对地反并联 `BAV99`**（SOT-23 双串接二极管按反并联连接，保护 `OPA843` `±1.2 V` 差分输入）。
70: 4. **后级环内有源滤波（已入主网表）**：`Cf_B1 = 120 pF C0G`、`Clp_B1 = 5.6 nF C0G`；`Cf_B2a = 82 pF C0G`、`Cf_B2b = 100 pF C0G`、`Clp_B2 = 390 pF C0G`（对齐 `1 m` `115 pF` 同轴线 `0.986 MHz`）。
71: 5. **P1 包络仿真落地红线（详表见 [P1_ENVELOPE_V13_RESULTS.md](../tests/p1_envelope_v13/P1_ENVELOPE_V13_RESULTS.md)）**：
72:    - **输入感性引线阻尼焊盘**：在 `VIN_LIM → GND` 预留 **`0603` 串联 RC 阻尼焊盘（默认 DNP** 以保 `11.73 MHz / 1.295 nV/√Hz`；使用长鳄鱼夹测电源时贴 **`50 Ω + 220/470 pF C0G`**，可将 `1 µH` `OUT_10M` 谐振由 `+16.54 dB` 压至 `+5.57 / +2.56 dB`）。
73:    - **BP 无极性电解选型**：普通音频 BP 无极性电解即可（如 Nichicon `UES/UMW`，`ESR ≤ 0.5 Ω @ 25°C`、`≤ 3.0 Ω @ 0°C`；即使 `3.0 Ω` 下 `Av` 仅降 `-0.24 dB`、`OS = 8.67%`、`n100k = 1.278`）。
74:    - **长窗过载复位按键**：`+1 V / 2 ms` 脉冲后 `OUT_100K` `t_100mV = 8.992 s`、`t_10mV > 15 s`，**必须保留 `1 kΩ` 快充归零复位按键**。
75:    - **继电器硬件互锁铁律**：热态 `55°C / 5 Ω` ESD 模型下，`12V / 24V RUN UNPWR` `I_JFE` 达 **`23.69 / 31.54 mA`**（超 `±20 mA` 上限！），而 `PRE UNPWR` 仅 `12.83 / 14.50 mA` → 严禁依赖 `R_iso_in = 4.7 Ω` 硬扛关机硬插，**`G6KU-2` 必须常开硬件互锁**（上电 `≥ 100 ms` 吸合，掉电立即断开）。
76:    - **LDO 噪声裕量**：`M1` 失配下 `±6V_FE` 全频段允许 `> 5,100 nV/√Hz`，`TPS7A49/30` 或 `TPS7A47/33` 裕量充足；`±5V_POST` 加装磁珠后 `10 MHz PSRR` 提升 `+58 dB` 至 `108.5 / 110.8 dB`。
77: 6. **继承 `v12` 全部硬约束**：`U_B1` 与 `U_BUF` 禁共封装；`BUF_OUT → OPA843` 走线 `< 5 mm`；`R_lim_in = 2.2 Ω` 1206 抗浪涌；`Rd = 1.3 kΩ` `0.1%` 薄膜/MELF；`S1M` 抽检低漏电；`VO1+/VO2+` 远离 `OUT1/OUT2`；`R40/R4` 三焊盘跳线；`OUT_10M` 丝印标注含 DC 偏置须外接 `50 Ω` DC Block；MCU+模拟+机壳共地及外置双 `2S` 充电。
78: 
79: ---
80: 
81: ## 四、剩余实板首测与 P2 清理建议（不阻塞画板）
82: 
83: 1. **`CL23B`（PET）介质吸收实测**：`0.5%–1.0%` 介质吸收需在首版实测阶段重点观测 `1–10 Hz` 过载建立与基线拖尾。
84: 2. **极端浅夹断高 `gm` 角**：若实测 `JFE2140` 批次落在 `VTO = -0.6 V, I_DSS = 20 mA` 且 `0 °C` 下 `OUT_10M` 有明显尖峰，可将 `C2/C14` 贴片由 `3.9 pF` 微调至 `4.7 pF`。
85: 3. **极端 `Csum` 翻转下的 `OPA843` `|V_id|`**：`-1 V × 300 ms → +1 V` 瞬态下为 `1.1871 V`（距 `±1.2 V` 绝对最大值仅 `12.9 mV`），常规 `1 Vpk` 正弦过载仅 `0.8859 V`；首版若需更宽裕量，可实测对比改用低 `V_f` 肖特基/快恢复钳位。
86: 4. **脚本与命名清理（P2）**：历史脚本（`audit_v12`、`comp_v11`、`input_clamp_v11`、`rail_pm6_pm5`）含旧电脑绝对路径；`New_3Branch_with_7V_RC_Filter.cir` 仍沿用旧名；`pm6_pm5_bias_named.txt` 已更新为 `v13` 偏置。
``````


---

## 步骤 25 — Gemini  <sub>2026-12-20T17:21:12Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm going through a list of nitpicks, starting with the CL23B capacitor. The V13 report calls it PET film, and the HANDOFF part number matches a Faratronic C241 series. CL23 as a Chinese designation points to metallized polyester, so it's film rather than ceramic, which checks out.

Next I'm checking the overshoot against the phase margin, which look inconsistent, and I want to find where the 100 µV step measurement came from in the signoff script. The 10 MHz gain error also swings about 6 dB between corners, which would mean the instrument needs per-unit calibration. I still need to confirm how the corners were defined and whether temperature corners cover the JFET, and the PSRR figures look like idealized simulation results.

Next I'm checking the PSRR numbers, which reach about 164 dB and look like simulation artifacts rather than physical coupling, which would realistically sit around 60 to 80 dB at megahertz. I also want to flag that the THD reading of 0.000000% is clearly a broken measurement, and that the overload recovery times, about 9 seconds and over 15 seconds, would need a reset button to be usable.

Next I'm checking the JFE2140's absolute maximum gate current against the 23.69 mA figure, since I'm not sure the 10 mA value I recall is right. I also want to pull its noise, Vgs(off), Idss and gm specs from the datasheet, then go through the signoff script for the probe locations, THD and noise calculations, and how the corners are defined.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "Select-String -Path Simulation\\No_Virtual_GND\\tests\\signoff_v13\\run_signoff_v13.py -Pattern \"tian|Tian|four|THD|M1|M2|M3|SHG|VTO|BETA|\\.noise|step|OS|overshoot|probe|Vi |Ii |temp\" | Select-Object -First 120 | ForEach-Object { \"$($_.LineNumber): $($_.Line.Trim())\" }",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Grep signoff script methods"
}
``````

</details>

---

## 步骤 26 — 工具输出  <sub>2026-12-20T17:21:26Z</sub>

``````
Created At: 2026-12-20T12:21:26-05:00
Completed At: 2026-12-20T12:21:27-05:00
Command exited with code 0.

Command output:
5: symmetric 4-rail ±6V_FE & ±5V_POST damped ferrite-bead decoupling)
6: plus full v12 baseline regression, 7-loop Tian stability, M1 mismatch PSRR,
7: OOB switching ripple rejection, THD, overload protection, and unseeded startup/power-off.
11: import os
32: Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
45: ".model NJFEx140_DS NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
57: ".model NJFEx140_MIS NJF (BETA=14.525m BETATCE=-0.22 VTO=-973m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
69: ".model NJFEx140_HIP NJF (BETA=8.0m BETATCE=-0.22 VTO=-1.5 VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
78: JFEX140_SHG_SUBCKT = [
79: ".SUBCKT JFEx140_SHG D G S VCH VCL",
80: ".model DJFEx140_SHG D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
81: ".model NJFEx140_SHG NJF (BETA=55.6m BETATCE=-0.22 VTO=-600m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
82: "J_J1         D G S NJFEx140_SHG",
83: "D_D1         G D   DJFEx140_SHG",
87: ".ENDS JFEx140_SHG",
91: ".model MMBFJ309_MIS NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-1.875",
92: "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
97: ".model MMBFJ309_HI NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.5",
98: "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
100: ".model MMBFJ309_HIMIS NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.3",
101: "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
105: TIAN_LOOPS = {
149: temp_c=27.0,
150: tian_loop=None,  # (loop_name, "V"|"I")
169: elif nl.startswith("V5 5V_POST 0 ") and v5_line is not None:
171: elif nl.startswith("V6 -5V_POST 0 ") and v6_line is not None:
176: if tian_loop:
177: lname, _ = tian_loop
178: prefix, rcv, drv = TIAN_LOOPS[lname]
189: if corner == "M1":
198: elif corner == "M2":
211: elif corner == "M3":
218: elif corner == "SHG":
220: nl = nl.replace("JFEx140", "JFEx140_SHG")
229: if tian_loop:
230: lname, mode = tian_loop
231: _, rcv, drv = TIAN_LOOPS[lname]
233: out.extend([f"Vi {drv} {rcv} AC 1", f"Ii 0 {rcv} 0"])
235: out.extend([f"Vi {drv} {rcv} 0", f"Ii 0 {rcv} AC 1"])
238: if corner == "M1":
242: elif corner == "M2":
244: elif corner == "M3":
246: elif corner == "SHG":
248: out.extend(JFEX140_SHG_SUBCKT)
249: if temp_c != 27.0:
250: out.append(f".temp {temp_c}")
328: m1k = interp_xy(freqs, mags, 1e3)
329: av1k = 20.0 * math.log10(max(m1k, 1e-30))
330: m10m = interp_xy(freqs, mags, 10e6)
331: err10m = 20.0 * math.log10(max(m10m, 1e-30)) - av1k
336: thr = m1k / math.sqrt(2.0)
362: def run_tian(tag, loop_name="U5", corner=None, temp_c=27.0, fstop="500Meg"):
363: _, rcv, drv = TIAN_LOOPS[loop_name]
364: dv, _ = run_ltspice(f"{tag}_tV", build_netlist(corner=corner, temp_c=temp_c, v2_line="V2 VIN 0 0", tian_loop=(loop_name, "V"),
366: di, _ = run_ltspice(f"{tag}_tI", build_netlist(corner=corner, temp_c=temp_c, v2_line="V2 VIN 0 0", tian_loop=(loop_name, "I"),
397: def run_step():
398: d, _ = run_ltspice("step", build_netlist(rs=50.0, v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)", save_nodes=["V(OUT_10M)"], analysis_lines=".tran 0 1.2u 0 1n"), mode="real")
411: return {"os_pct": round((vpk / abs(dv) - 1.0) * 100.0, 2), "tr_ns": round((t90 - t10) * 1e9, 2), "tail_mv": round(max(abs(v - vf) for v in vf_vals) * 1e3, 5)}
447: except OSError: pass
466: # 2. All 7 Closed-Loop Tian Checks + Step
467: tian7 = {}
469: tian7[lname] = run_tian(f"t7_{lname}", loop_name=lname)
470: print(f"Tian {lname:5s}: {tian7[lname]}", flush=True)
471: step = run_step()
472: print(f"Step 100uV: {step}", flush=True)
474: # 3. Process Corners NOM / M1 / M2 / M3 + SHG (informational)
476: for cn, tc in (("NOM", 27.0), ("M1", 27.0), ("M2", 27.0), ("M3", 27.0), ("SHG", 0.0)):
478: op_d, _ = run_ltspice(f"op_{cn}", build_netlist(corner=ca, temp_c=tc, v2_line="V2 VIN 0 0", analysis_lines=".op"), mode="real")
482: cd, _ = run_ltspice(f"ac_{cn}", build_netlist(corner=ca, temp_c=tc, rs=50.0, save_nodes=["V(OUT_10M)"], analysis_lines=".ac dec 80 1 300Meg"))
484: ct = tian7["U5"] if cn == "NOM" else run_tian(f"tc_{cn}", loop_name="U5", corner=ca, temp_c=tc, fstop="300Meg")
485: corners[cn] = {"op": op, "ac": cac, "tian": ct, "temp_c": tc}
493: dn, _ = run_ltspice(f"n_{kf_lbl}_{nd}", build_netlist(jfe_ds_kf=ds_kf, rs=0.0, analysis_lines=f".noise V({nd}) V2 dec 30 1 20Meg"), mode="real")
500: # 5. 4-Rail PSRR (NOM & M1 mismatch) + Ferrite-bead rail transfer peaking
504: for mode_lbl, ca in (("NOM", None), ("M1", "M1")):
507: ("+5V_POST", {"v5_line": "V5 5V_POST 0 5V AC 1"}), ("-5V_POST", {"v6_line": "V6 -5V_POST 0 -5V AC 1"})):
516: for lbl, kw, node in (("pos_6V", {"v3_line": "V3 6V_FE 0 6V AC 1"}, "6v_fe_filt"),
518: ("pos_5V", {"v5_line": "V5 5V_POST 0 5V AC 1"}, "5v_post_filt"),
519: ("neg_5V", {"v6_line": "V6 -5V_POST 0 -5V AC 1"}, "-5v_post_filt")):
528: print(f"PSRR M1  +6V_FE OUT_10M: {psrr['M1']['+6V_FE']['OUT_10M']}", flush=True)
529: print(f"PSRR M1  -6V_FE OUT_10M: {psrr['M1']['-6V_FE']['OUT_10M']}", flush=True)
533: for lbl, fsw, amp, tstop, tstep, t_b0, t_b1, t_w0, t_w1, nodes in (
539: save_nodes=nodes, analysis_lines=f".tran 0 {tstop} 0 {tstep}"), mode="real")
557: # 7. Large-Signal, THD & Overload Protection
559: save_nodes=["V(OUT_10M)"], extra_lines=[".four 10k V(OUT_10M)"],
562: m_thd = re.search(r"Total Harmonic Distortion:\s*([0-9.eE+-]+)%", log_fs)
563: fs_res = {"swing": [round(min(o10_fs), 4), round(max(o10_fs), 4)], "thd_pct": m_thd.group(1) if m_thd else "?"}
572: "V(6V_FE_FILT)", "V(-6V_FE_FILT)", "V(5V_POST_FILT)", "V(-5V_POST_FILT)"],
576: p5_rail = dol["v(5v_post_filt)"]; n5_rail = dol["v(-5v_post_filt)"]
614: for sn, v3, v4, v5, v6, ub, ts, tstep, v2l in (
617: ("B4_post_drop",      "6", "-6", "PWL(0 5 1m 5 6m 0)", "PWL(0 -5 1m -5 6m 0)", True, "30m", "100u", "V2 VIN 0 PULSE(0 0.5 0.5m 10u 10u 50m 100m)"),
625: v5_line=f"V5 5V_POST 0 {v5}", v6_line=f"V6 -5V_POST 0 {v6}",
628: analysis_lines=f".tran 0 {ts} 0 {tstep}"
641: # Also grab DC drops across all 4 ferrite beads
645: dc_p5 = dop["v(5v_post_filt)"][0]
646: dc_n5 = dop["v(-5v_post_filt)"][0]
665: f"- **`100 µV` 阶跃（`Rs=50 Ω`）**：`OS = {step['os_pct']:.2f}%`，`t_r = {step['tr_ns']:.2f} ns`，`tail = {step['tail_mv']:.5f} mV`",
666: f"- **四轨磁珠退耦压降**：`+6V_FE_FILT = {dc_p6:.5f} V`（降 `{(6.0-dc_p6)*1e3:.2f} mV`）、`-6V_FE_FILT = {dc_n6:.5f} V`（降 `{(dc_n6+6.0)*1e3:.2f} mV`）、`+5V_POST_FILT = {dc_p5:.5f} V`（降 `{(5.0-dc_p5)*1e3:.2f} mV`）、`-5V_POST_FILT = {dc_n5:.5f} V`（降 `{(dc_n5+5.0)*1e3:.2f} mV`）、`6V_JFET = {dc_jf:.5f} V`",
668: "## 二、全部 7 路闭环 Tian 稳定性（`100 Hz – 500 MHz`）",
673: for lname, t in tian7.items():
679: "## 三、工艺角回归（`NOM / M1 / M2 / M3` + `SHG` 浅夹断高 `gm` 参考）",
684: for cn in ("NOM", "M1", "M2", "M3", "SHG"):
686: md.append(f"| `{cn}` | `{int(c['temp_c'])}°C` | {c['op']['Vds_U2']:.4f} | {c['op']['Vds_JF1']:.4f} | +{c['op']['U5_CM']:.4f} | +{c['op']['U1_CM']:.4f} | {c['ac']['f_hi_mhz']:.3f} | {c['ac']['err10m_db']:+.3f} | {c['ac']['pk_mid_db']:+.3f} | **{c['tian']['pm_deg']:.2f}** |")
702: "## 五、四轨独立 PSRR（`NOM` & `M1` 失配，dB）与磁珠传递函数",
704: f"- **四轨磁珠传递函数（`10 Hz – 100 MHz`）**：`+6V_FE` 峰化 **`{fb_xfer['pos_6V']['max_db']:+.4f} dB`**（`100k/1M/10M = {fb_xfer['pos_6V']['at_100k']}/{fb_xfer['pos_6V']['at_1m']}/{fb_xfer['pos_6V']['at_10m']} dB`）；`-6V_FE` 峰化 **`{fb_xfer['neg_6V']['max_db']:+.4f} dB`**（`{fb_xfer['neg_6V']['at_100k']}/{fb_xfer['neg_6V']['at_1m']}/{fb_xfer['neg_6V']['at_10m']} dB`）；`+5V_POST` 峰化 **`{fb_xfer['pos_5V']['max_db']:+.4f} dB`**（`{fb_xfer['pos_5V']['at_100k']}/{fb_xfer['pos_5V']['at_1m']}/{fb_xfer['pos_5V']['at_10m']} dB`）；`-5V_POST` 峰化 **`{fb_xfer['neg_5V']['max_db']:+.4f} dB`**（`{fb_xfer['neg_5V']['at_100k']}/{fb_xfer['neg_5V']['at_1m']}/{fb_xfer['neg_5V']['at_10m']} dB`）。",
709: for ml in ("NOM", "M1"):
710: for rn in ("+6V_FE", "-6V_FE", "+5V_POST", "-5V_POST"):
723: "## 七、大信号、THD 与过载保护核验（`Rs = 50 Ω`, `10 kHz`）",
725: f"- **`3.5 mVpk` 满量程**：`OUT_10M ∈ [{fs_res['swing'][0]:+.4f}, {fs_res['swing'][1]:+.4f}] V`，`.four 10k` **THD = `{fs_res['thd_pct']}%`**",

``````

退出码：`0`


---

## 步骤 27 — Gemini  <sub>2026-12-20T17:21:27Z</sub>

**工具调用（1）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "EndLine": 420,
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\tests\\signoff_v13\\run_signoff_v13.py",
  "StartLine": 100
}
``````

</details>

---

## 步骤 28 — 工具输出  <sub>2026-12-20T17:21:30Z</sub>

``````
Created At: 2026-12-20T12:21:30-05:00
Completed At: 2026-12-20T12:21:31-05:00
Showing lines 100-420 of 755
100:     ".model MMBFJ309_HIMIS NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.3",
101:     "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
102:     "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
103: ]
104: 
105: TIAN_LOOPS = {
106:     "U5":    ("X§U5 ",    "OUT1",        "U5_DRV"),
107:     "U1":    ("X§U1 ",    "N018",        "U1_DRV"),
108:     "U_BUF": ("X§U_BUF ", "BUF_OUT",     "UBUF_DRV"),
109:     "U_B1":  ("X§U_B1 ",  "B1_AMP",      "B1_DRV"),
110:     "U_B2a": ("X§U_B2a ", "B2a_OUT",     "B2a_DRV"),
111:     "U_B2b": ("X§U_B2b ", "B2b_OUT",     "B2b_DRV"),
112:     "U_B3":  ("X§U_B3 ",  "OUT_10M_AMP", "B3_DRV"),
113: }
114: 
115: 
116: def load_v13_base():
117:     out = []
118:     for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
119:         if l.startswith(".lib "):
120:             nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
121:             out.append(rf".lib ..\..\..\models\{nm}")
122:         elif l.startswith(".loadbias "):
123:             out.append(rf".loadbias ..\..\{BIAS_FILE.name}")
124:         elif l.startswith((".meas ", ".ac ")) or l.strip() == ".end":
125:             continue
126:         else:
127:             out.append(l)
128:     # Real scope loads for OUT_100K & OUT_1M (Rload_10M 50R already in main deck)
129:     out.extend([
130:         "Rscope_100k OUT_100K 0 1Meg",
131:         "Cscope_100k OUT_100K 0 115pF",
132:         "Rscope_1m OUT_1M 0 1Meg",
133:         "Cscope_1m OUT_1M 0 115pF",
134:     ])
135:     return out
136: 
137: 
138: def build_netlist(
139:     *,
140:     use_bias=True,
141:     rs=0.0,
142:     v2_line="V2 VIN 0 AC 1",
143:     v3_line=None,
144:     v4_line=None,
145:     v5_line=None,
146:     v6_line=None,
147:     jfe_ds_kf=False,
148:     corner=None,
149:     temp_c=27.0,
150:     tian_loop=None,  # (loop_name, "V"|"I")
151:     options_line=None,
152:     extra_lines=None,
153:     save_nodes=None,
154:     analysis_lines,
155: ):
156:     out = []
157:     for l in load_v13_base():
158:         if l.startswith(".loadbias ") and not use_bias:
159:             continue
160:         nl = l
161:         if options_line is not None and nl.lower().startswith(".options "):
162:             nl = options_line
163:         elif nl.startswith("V2 VIN 0 "):
164:             nl = v2_line
165:         elif nl.startswith("V3 6V_FE 0 ") and v3_line is not None:
166:             nl = v3_line
167:         elif nl.startswith("V4 -6V_FE 0 ") and v4_line is not None:
168:             nl = v4_line
169:         elif nl.startswith("V5 5V_POST 0 ") and v5_line is not None:
170:             nl = v5_line
171:         elif nl.startswith("V6 -5V_POST 0 ") and v6_line is not None:
172:             nl = v6_line
173:         elif rs > 0.0 and nl.startswith("R_lim_in VIN VIN_LIM "):
174:             nl = "R_lim_in VIN_SRC VIN_LIM 2.2R"
175: 
176:         if tian_loop:
177:             lname, _ = tian_loop
178:             prefix, rcv, drv = TIAN_LOOPS[lname]
179:             if nl.startswith(prefix):
180:                 toks = nl.split()
181:                 # output pin is always the 2nd-to-last token before subckt name
182:                 if toks[-2] == rcv:
183:                     toks[-2] = drv
184:                     nl = " ".join(toks)
185: 
186:         if jfe_ds_kf and re.match(r"^X§U[2367]\s+", nl):
187:             nl = nl.replace("JFEx140", "JFEx140_DS")
188: 
189:         if corner == "M1":
190:             if re.match(r"^R6 ", nl):
191:                 nl = re.sub(r"1\.3K\s*$", "1.3013K", nl)
192:             elif re.match(r"^R14 ", nl):
193:                 nl = re.sub(r"1\.3K\s*$", "1.3013K", nl)
194:             elif re.match(r"^X§U[26]\s+", nl):
195:                 nl = nl.replace("JFEx140", "JFEx140_MIS")
196:             elif re.match(r"^JF[13]\s+", nl):
197:                 nl = nl.replace("MMBFJ309", "MMBFJ309_MIS")
198:         elif corner == "M2":
199:             if re.match(r"^JF[13]\s+", nl):
200:                 nl = nl.replace("MMBFJ309", "MMBFJ309_HIMIS")
201:             elif re.match(r"^JF[24]\s+", nl):
202:                 nl = nl.replace("MMBFJ309", "MMBFJ309_HI")
203:             elif nl.startswith("R40 6V_JFET N010 "):
204:                 nl = "R40 -6V_FE_FILT N010 10K"
205:             elif nl.startswith("R39 N010 0 "):
206:                 nl = "R39 N010 0 1.1K"
207:             elif nl.startswith("R4 6V_JFET N024 "):
208:                 nl = "R4 -6V_FE_FILT N024 10K"
209:             elif nl.startswith("R3 N024 0 "):
210:                 nl = "R3 N024 0 1.1K"
211:         elif corner == "M3":
212:             if re.match(r"^X§U[2367]\s+", nl):
213:                 nl = nl.replace("JFEx140", "JFEx140_HIP")
214:             elif nl.startswith("R40 6V_JFET N010 "):
215:                 nl = "R40 6V_JFET N010 6.8K"
216:             elif nl.startswith("R4 6V_JFET N024 "):
217:                 nl = "R4 6V_JFET N024 6.8K"
218:         elif corner == "SHG":
219:             if re.match(r"^X§U[2367]\s+", nl):
220:                 nl = nl.replace("JFEx140", "JFEx140_SHG")
221:             elif nl.startswith("C2 VO1- OUT1 "):
222:                 nl = "C2 VO1- OUT1 3.65pF"
223:             elif nl.startswith("C14 VO2- OUT2 "):
224:                 nl = "C14 VO2- OUT2 3.65pF"
225:         out.append(nl)
226: 
227:     if rs > 0.0:
228:         out.append(f"Rs_ext VIN VIN_SRC {rs}")
229:     if tian_loop:
230:         lname, mode = tian_loop
231:         _, rcv, drv = TIAN_LOOPS[lname]
232:         if mode == "V":
233:             out.extend([f"Vi {drv} {rcv} AC 1", f"Ii 0 {rcv} 0"])
234:         else:
235:             out.extend([f"Vi {drv} {rcv} 0", f"Ii 0 {rcv} AC 1"])
236:     if jfe_ds_kf:
237:         out.extend(JFEX140_DS_SUBCKT)
238:     if corner == "M1":
239:         out.extend(["Cpar_vo1m VO1- 0 0.5pF", "Cpar_vo2m VO2- 0 0.5pF"])
240:         out.extend(JFEX140_MIS_SUBCKT)
241:         out.extend(MMBFJ309_MIS_MODEL)
242:     elif corner == "M2":
243:         out.extend(MMBFJ309_HI_BATCH_MODELS)
244:     elif corner == "M3":
245:         out.extend(JFEX140_HIPINCH_SUBCKT)
246:     elif corner == "SHG":
247:         out.extend(["C10 VO1+ OUT1 0.2pF", "C16 VO2+ OUT2 0.2pF"])
248:         out.extend(JFEX140_SHG_SUBCKT)
249:     if temp_c != 27.0:
250:         out.append(f".temp {temp_c}")
251:     if extra_lines:
252:         out.extend(extra_lines)
253:     if save_nodes:
254:         out.append(".save " + " ".join(save_nodes))
255:     out.extend(analysis_lines if isinstance(analysis_lines, list) else [analysis_lines])
256:     out.append(".end")
257:     return "\n".join(out) + "\n"
258: 
259: 
260: def parse_raw_ascii(raw_p: Path, mode="mag"):
261:     lines = raw_p.read_text(encoding="utf-8", errors="replace").splitlines()
262:     nvars = npts = 0
263:     names = []
264:     i = 0
265:     while i < len(lines):
266:         if lines[i].startswith("No. Variables:"):
267:             nvars = int(lines[i].split(":", 1)[1].strip())
268:         elif lines[i].startswith("No. Points:"):
269:             npts = int(lines[i].split(":", 1)[1].strip())
270:         elif lines[i].startswith("Variables:"):
271:             i += 1
272:             for _ in range(nvars):
273:                 names.append(lines[i].strip().split()[1].lower())
274:                 i += 1
275:             continue
276:         elif lines[i].startswith("Values:"):
277:             i += 1
278:             break
279:         i += 1
280:     data = {n: [] for n in names}
281:     is_cplx = mode in ("mag", "complex")
282:     for _ in range(npts):
283:         if i >= len(lines):
284:             break
285:         tok0 = lines[i].strip().split()[1]
286:         data[names[0]].append(float(tok0.split(",")[0] if is_cplx else tok0))
287:         i += 1
288:         for v in range(1, nvars):
289:             tok = lines[i].strip().split()[0]
290:             if mode == "complex":
291:                 rv, iv = tok.split(",")
292:                 data[names[v]].append(complex(float(rv), float(iv)))
293:             elif mode == "mag":
294:                 rv, iv = tok.split(",")
295:                 data[names[v]].append(math.hypot(float(rv), float(iv)))
296:             else:
297:                 data[names[v]].append(float(tok))
298:             i += 1
299:     return data
300: 
301: 
302: def run_ltspice(tag, netlist, mode="mag", want_log=False):
303:     cir = THIS_DIR / f"_tmp_{tag}.cir"
304:     cir.write_text(netlist, encoding="utf-8")
305:     t0 = time.monotonic()
306:     r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(THIS_DIR), capture_output=True, text=True, timeout=TIMEOUT_S)
307:     dt = time.monotonic() - t0
308:     raw_p, log_p = cir.with_suffix(".raw"), cir.with_suffix(".log")
309:     log_txt = log_p.read_text(encoding="utf-8", errors="replace") if log_p.exists() else ""
310:     if r.returncode != 0 or not raw_p.exists() or "Simulation Failed" in log_txt or "Fatal Error" in log_txt:
311:         raise RuntimeError(f"{tag} failed: rc={r.returncode} err={log_txt[-300:]}")
312:     d = parse_raw_ascii(raw_p, mode=mode)
313:     return (d, log_txt, dt) if want_log else (d, dt)
314: 
315: 
316: def interp_xy(xs, ys, xt):
317:     if xt <= xs[0]: return ys[0]
318:     if xt >= xs[-1]: return ys[-1]
319:     for j in range(len(xs) - 1):
320:         x0, x1 = xs[j], xs[j + 1]
321:         if x0 <= xt <= x1:
322:             t = (math.log(xt) - math.log(x0)) / (math.log(x1) - math.log(x0)) if (x0 > 0 and x1 > 0) else (xt - x0) / max(x1 - x0, 1e-30)
323:             return ys[j] + t * (ys[j + 1] - ys[j])
324:     return ys[-1]
325: 
326: 
327: def ac_metrics(freqs, mags):
328:     m1k = interp_xy(freqs, mags, 1e3)
329:     av1k = 20.0 * math.log10(max(m1k, 1e-30))
330:     m10m = interp_xy(freqs, mags, 10e6)
331:     err10m = 20.0 * math.log10(max(m10m, 1e-30)) - av1k
332:     hi1 = [m for f, m in zip(freqs, mags) if 100e3 <= f <= 30e6]
333:     hi2 = [m for f, m in zip(freqs, mags) if 30e6 <= f <= 300e6]
334:     pk_mid = 20.0 * math.log10(max(max(hi1), 1e-30)) - av1k
335:     pk_hf = 20.0 * math.log10(max(max(hi2), 1e-30)) - av1k
336:     thr = m1k / math.sqrt(2.0)
337:     f_lo, f_hi = freqs[0], freqs[-1]
338:     for j in range(len(freqs) - 1, 0, -1):
339:         if freqs[j] <= 1e3 and mags[j] >= thr and mags[j - 1] < thr:
340:             t = (thr - mags[j]) / (mags[j - 1] - mags[j])
341:             f_lo = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j - 1]) - math.log(freqs[j])))
342:             break
343:     for j in range(len(freqs) - 1):
344:         if freqs[j] >= 1e3 and mags[j] >= thr and mags[j + 1] < thr:
345:             t = (thr - mags[j]) / (mags[j + 1] - mags[j])
346:             f_hi = math.exp(math.log(freqs[j]) + t * (math.log(freqs[j + 1]) - math.log(freqs[j])))
347:             break
348:     return {"av1k_db": round(av1k, 4), "f_lo_hz": round(f_lo, 2), "f_hi_mhz": round(f_hi / 1e6, 3),
349:             "err10m_db": round(err10m, 3), "pk_mid_db": round(pk_mid, 3), "pk_hf_db": round(pk_hf, 2)}
350: 
351: 
352: def unwrap_deg(ph):
353:     out = [ph[0]]
354:     for p in ph[1:]:
355:         d = p - out[-1]
356:         while d > 180.0: d -= 360.0
357:         while d < -180.0: d += 360.0
358:         out.append(out[-1] + d)
359:     return out
360: 
361: 
362: def run_tian(tag, loop_name="U5", corner=None, temp_c=27.0, fstop="500Meg"):
363:     _, rcv, drv = TIAN_LOOPS[loop_name]
364:     dv, _ = run_ltspice(f"{tag}_tV", build_netlist(corner=corner, temp_c=temp_c, v2_line="V2 VIN 0 0", tian_loop=(loop_name, "V"),
365:                                                    save_nodes=[f"V({rcv})", f"V({drv})", "I(Vi)"], analysis_lines=f".ac dec 80 100 {fstop}"), mode="complex")
366:     di, _ = run_ltspice(f"{tag}_tI", build_netlist(corner=corner, temp_c=temp_c, v2_line="V2 VIN 0 0", tian_loop=(loop_name, "I"),
367:                                                    save_nodes=[f"V({rcv})", "I(Vi)"], analysis_lines=f".ac dec 80 100 {fstop}"), mode="complex")
368:     freqs = dv["frequency"]
369:     mag_db, raw_ph = [], []
370:     for v1, i1, v2, i2 in zip(dv[f"v({rcv.lower()})"], dv["i(vi)"], di[f"v({rcv.lower()})"], di["i(vi)"]):
371:         s = 2.0 * (v1 * i2 - v2 * i1) + v1 + i2
372:         t = -s / (1.0 + s) if abs(1.0 + s) > 1e-30 else complex(1e30, 0.0)
373:         mag_db.append(20.0 * math.log10(max(abs(t), 1e-30)))
374:         raw_ph.append(math.degrees(cmath.phase(t)))
375:     ph_unw = unwrap_deg(raw_ph)
376:     idx_1k = min(range(len(freqs)), key=lambda k: abs(freqs[k] - 1e3))
377:     while ph_unw[idx_1k] >= 180.0: ph_unw = [p - 360.0 for p in ph_unw]
378:     while ph_unw[idx_1k] < -180.0: ph_unw = [p + 360.0 for p in ph_unw]
379:     simple_1k = 20.0 * math.log10(max(abs(dv[f"v({drv.lower()})"][idx_1k] / dv[f"v({rcv.lower()})"][idx_1k]), 1e-30))
380:     ugf = pm = gm = None
381:     for j in range(len(freqs) - 1):
382:         if freqs[j] >= 1e3 and mag_db[j] >= 0.0 and mag_db[j + 1] < 0.0:
383:             tl = -mag_db[j] / (mag_db[j + 1] - mag_db[j])
384:             ugf = math.exp(math.log(freqs[j]) + tl * (math.log(freqs[j + 1]) - math.log(freqs[j])))
385:             pm = 180.0 + ph_unw[j] + tl * (ph_unw[j + 1] - ph_unw[j])
386:             break
387:     for j in range(len(freqs) - 1):
388:         if freqs[j] >= 10e3 and ph_unw[j] >= -180.0 and ph_unw[j + 1] < -180.0:
389:             tl = (-180.0 - ph_unw[j]) / (ph_unw[j + 1] - ph_unw[j])
390:             gm = -(mag_db[j] + tl * (mag_db[j + 1] - mag_db[j]))
391:             break
392:     return {"t_1k_db": round(mag_db[idx_1k], 2), "diff_db": round(mag_db[idx_1k] - simple_1k, 3),
393:             "ugf_mhz": round(ugf / 1e6, 3) if ugf else None, "pm_deg": round(pm, 2) if pm is not None else None,
394:             "gm_db": round(gm, 2) if gm is not None else None}
395: 
396: 
397: def run_step():
398:     d, _ = run_ltspice("step", build_netlist(rs=50.0, v2_line="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)", save_nodes=["V(OUT_10M)"], analysis_lines=".tran 0 1.2u 0 1n"), mode="real")
399:     ts, vs = d["time"], d["v(out_10m)"]
400:     v0 = sum(v for t, v in zip(ts, vs) if t <= 90e-9) / max(1, sum(1 for t in ts if t <= 90e-9))
401:     vf_vals = [v for t, v in zip(ts, vs) if 0.90e-6 <= t <= 1.05e-6]
402:     vf = sum(vf_vals) / len(vf_vals)
403:     dv = vf - v0
404:     vpk = max((v - v0) * (1 if dv > 0 else -1) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)
405:     t10 = t90 = None
406:     for j in range(len(ts) - 1):
407:         if ts[j] < 95e-9: continue
408:         r0, r1 = (vs[j] - v0) / dv, (vs[j + 1] - v0) / dv
409:         if t10 is None and r0 <= 0.1 <= r1: t10 = ts[j] + (0.1 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j])
410:         if t90 is None and r0 <= 0.9 <= r1: t90 = ts[j] + (0.9 - r0) / max(r1 - r0, 1e-30) * (ts[j + 1] - ts[j]); break
411:     return {"os_pct": round((vpk / abs(dv) - 1.0) * 100.0, 2), "tr_ns": round((t90 - t10) * 1e9, 2), "tail_mv": round(max(abs(v - vf) for v in vf_vals) * 1e3, 5)}
412: 
413: 
414: def check_asc_consistency():
415:     subprocess.run([LTSPICE, "-netlist", str(SRC_ASC)], cwd=str(NVG), capture_output=True, text=True, timeout=60, check=True)
416:     net_p = SRC_ASC.with_suffix(".net")
417:     try:
418:         def parse_m(log_p):
419:             res = {}
420:             for l in log_p.read_text(encoding="utf-8", errors="replace").splitlines():
``````


---

## 步骤 29 — Gemini  <sub>2026-12-20T17:21:31Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm checking whether breaking the loop at U5's output pin really measures the full composite loop, since the two channels might also be coupled through the summing node.

I'm checking the Tian formula against the script's sign convention, since the cross term in the script looks flipped compared with the Wiedmann reference.

I'm comparing the script's cross term against Wiedmann's reference formula, and the two expressions don't reduce to each other just by flipping a sign, so the orientation of the injection sources has to be the difference.

I'm comparing the script's sign convention against the Wiedmann formula, which has the summed terms in a different arrangement, so a simple sign flip doesn't account for the difference. I'm also checking the injection orientation: the voltage source runs from drv to rcv, and the current source pushes into rcv, so the orientation may be what reconciles the two. A self-check against the simple ratio V(drv)/V(rcv) at 1 kHz should settle it, since the formula ought to match there where bidirectional effects are negligible.

I'm checking the self-test result at U_B3, where the gap is about -2.7 dB, and wondering whether bidirectional coupling at 1 kHz is what causes it. The phase normalization and the PM = 180 + phase convention look fine to me for now.

I'm looking at why the output-stage impedance at OUT_10M_AMP could explain the 2.7 dB gap at U_B3, even though the Tian measurement itself is exact. The simple ratio isn't, so that gap isn't by itself a flaw. I also notice U5 shows 49° phase margin while the measured step overshoot is 5.76%, which I want to reconcile through the buffer and OPA843 bandwidth in the chain.

I'm wondering whether the closed-loop response should peak here, since a 49° phase margin would normally give a couple of dB of peaking. The reported flat response from 100 kHz to 30 MHz might be explained if the feedback factor isn't frequency-independent, so the signal path and the loop don't behave as a simple A/(1+T).

I'm checking whether the 49° phase margin at U5 should give some closed-loop peaking near the crossover, around 1.6 dB at about 11 MHz. The buffer and OPA843 stages in the OUT_10M chain also have their own roll-off and peaking, which could account for the flat response I'm seeing.

I'm checking whether the 49° phase margin really gives the 1.6 dB peaking near 11 MHz, and whether the OPA843 and buffer roll-off in the OUT_10M chain absorb it so the measured response stays flat.

I'm looking at the corner cases now, starting with M1, where the small parameter mismatches (beta, VTO, Rd) are each only a few percent. M2 is different: it's a high-Vp MMBFJ309 batch with its bias rewired to -6V, so it's a different circuit configuration rather than a simple tolerance case, and I'm still working through M3.

I'm working through the remaining corner case, M3, and checking whether the JFE2140 with its high pinch-off would still bias correctly at the as-designed R40 value. The concern is that the corners appear to require resistor changes per batch, which points to the BOM not covering the full datasheet range without hand-sorting.

I'm working out the JFE2140's drain-source voltage with the low-|Vp| MMBFJ309 bias, which comes to about 0.53 V against a saturation voltage near 0.37 V, so it's only barely saturated. I'm wondering whether the resulting gm drop, the larger Cgd and the impact-ionization behaviour at that low Vds matter here, since the SPICE model likely doesn't capture noise increasing near the saturation edge.

I'm checking whether the JFE2140 at high pinch-off would fall into triode once it's cascoded over a low-|Vp| MMBFJ309, since its source would sit near +1 V and leave only about 0.13 V across it. That would collapse the gain, so the corner only works if R40 is changed, which is what the M3 case does.

I'm going to look up the JFE2140 datasheet for its Vgs(off) and Idss spread, since the corner analysis depends on it. I'm also noting that the design only checks 0 °C, with no hot corner, even though the JFE2140's gate current roughly doubles every 10 °C and the enclosure might add 15–25 °C.

I'm checking the THD figure of 0.000000% at 10 MHz, which looks suspicious since LTspice's .four output on compressed transient data can give misleading results. I'm wondering whether the timestep or the print resolution is hiding real harmonics.

I'm checking whether the OPA843 macromodel's output stage is linear, since that would explain why the simulated THD comes out so close to zero.

I'm noting that the OPA843 macromodel is linear and explicitly doesn't predict distortion, so the 0.000000% THD reflects the model rather than the circuit. I'm also checking whether the .four analysis on a compressed transient is hiding real harmonics, and whether the .save and plotwinsize settings around lines 557–560 play into it.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "EndLine": 640,
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\tests\\signoff_v13\\run_signoff_v13.py",
  "StartLine": 486
}
``````

</details>

---

## 步骤 30 — 工具输出  <sub>2026-12-20T17:22:20Z</sub>

``````
Created At: 2026-12-20T12:22:20-05:00
Completed At: 2026-12-20T12:22:20-05:00
Showing lines 486-640 of 755
486:         print(f"Corner {cn:3s} ({int(tc)}C): op={op} | f_hi={cac['f_hi_mhz']} err10M={cac['err10m_db']} pkMid={cac['pk_mid_db']} | PM={ct['pm_deg']}", flush=True)
487: 
488:     # 4. Input-Referred Noise (model KF & TI DS KF=2.6e-18)
489:     noise = {}
490:     for kf_lbl, ds_kf in (("model", False), ("ds", True)):
491:         noise[kf_lbl] = {}
492:         for nd in ("OUT_100K", "OUT_10M"):
493:             dn, _ = run_ltspice(f"n_{kf_lbl}_{nd}", build_netlist(jfe_ds_kf=ds_kf, rs=0.0, analysis_lines=f".noise V({nd}) V2 dec 30 1 20Meg"), mode="real")
494:             noise[kf_lbl][nd] = {
495:                 (f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")): round(interp_xy(dn["frequency"], dn["v(inoise)"], f) * 1e9, 3)
496:                 for f in NOISE_FREQS
497:             }
498:     print(f"Noise: {noise}", flush=True)
499: 
500:     # 5. 4-Rail PSRR (NOM & M1 mismatch) + Ferrite-bead rail transfer peaking
501:     av100 = 10.0 ** (ac0["OUT_100K"]["av1k_db"] / 20.0)
502:     av10m = 10.0 ** (ac0["OUT_10M"]["av1k_db"] / 20.0)
503:     psrr = {}
504:     for mode_lbl, ca in (("NOM", None), ("M1", "M1")):
505:         psrr[mode_lbl] = {}
506:         for rname, kw in (("+6V_FE", {"v3_line": "V3 6V_FE 0 6V AC 1"}), ("-6V_FE", {"v4_line": "V4 -6V_FE 0 -6V AC 1"}),
507:                           ("+5V_POST", {"v5_line": "V5 5V_POST 0 5V AC 1"}), ("-5V_POST", {"v6_line": "V6 -5V_POST 0 -5V AC 1"})):
508:             dp, _ = run_ltspice(f"p_{mode_lbl}_{rname.replace('+','p').replace('-','m')}", build_netlist(corner=ca, v2_line="V2 VIN 0 0", save_nodes=["V(OUT_100K)", "V(OUT_10M)"], analysis_lines=".ac dec 40 10 20Meg", **kw))
509:             psrr[mode_lbl][rname] = {"OUT_100K": {}, "OUT_10M": {}}
510:             for f in PSRR_FREQS:
511:                 lbl = f"{int(f)}Hz" if f < 1e3 else (f"{int(f/1e3)}kHz" if f < 1e6 else f"{int(f/1e6)}MHz")
512:                 psrr[mode_lbl][rname]["OUT_100K"][lbl] = round(20.0 * math.log10(av100 / max(interp_xy(dp["frequency"], dp["v(out_100k)"], f), 1e-30)), 1)
513:                 psrr[mode_lbl][rname]["OUT_10M"][lbl] = round(20.0 * math.log10(av10m / max(interp_xy(dp["frequency"], dp["v(out_10m)"], f), 1e-30)), 1)
514:     # Rail transfer peaking (10 Hz - 100 MHz) — all 4 filtered rails
515:     fb_xfer = {}
516:     for lbl, kw, node in (("pos_6V", {"v3_line": "V3 6V_FE 0 6V AC 1"}, "6v_fe_filt"),
517:                           ("neg_6V", {"v4_line": "V4 -6V_FE 0 -6V AC 1"}, "-6v_fe_filt"),
518:                           ("pos_5V", {"v5_line": "V5 5V_POST 0 5V AC 1"}, "5v_post_filt"),
519:                           ("neg_5V", {"v6_line": "V6 -5V_POST 0 -5V AC 1"}, "-5v_post_filt")):
520:         dr, _ = run_ltspice(f"fb_{lbl}", build_netlist(v2_line="V2 VIN 0 0", save_nodes=[f"V({node.upper()})"], analysis_lines=".ac dec 100 10 100Meg", **kw))
521:         fs, ms = dr["frequency"], dr[f"v({node})"]
522:         pk_db = 20.0 * math.log10(max(ms))
523:         fb_xfer[lbl] = {"max_db": round(pk_db, 4), "at_100k": round(20.0 * math.log10(interp_xy(fs, ms, 100e3)), 1),
524:                         "at_1m": round(20.0 * math.log10(interp_xy(fs, ms, 1e6)), 1), "at_10m": round(20.0 * math.log10(interp_xy(fs, ms, 10e6)), 1)}
525:     print(f"FB xfer: {fb_xfer}", flush=True)
526:     print(f"PSRR NOM +6V_FE OUT_10M: {psrr['NOM']['+6V_FE']['OUT_10M']}", flush=True)
527:     print(f"PSRR NOM -6V_FE OUT_10M: {psrr['NOM']['-6V_FE']['OUT_10M']}", flush=True)
528:     print(f"PSRR M1  +6V_FE OUT_10M: {psrr['M1']['+6V_FE']['OUT_10M']}", flush=True)
529:     print(f"PSRR M1  -6V_FE OUT_10M: {psrr['M1']['-6V_FE']['OUT_10M']}", flush=True)
530: 
531:     # 6. Out-of-Band Switching Ripple Rejection (delayed start + exact integer-cycle trapz mean)
532:     oob = {}
533:     for lbl, fsw, amp, tstop, tstep, t_b0, t_b1, t_w0, t_w1, nodes in (
534:         ("B1_2mV_500kHz", "500k", "2m", "120u", "0.05u", 10e-6, 19e-6, 80e-6, 120e-6, ["V(B1_AMP)", "V(OUT_100K)"]),
535:         ("B1_5mV_1MHz",   "1Meg", "5m", "100u", "0.02u", 10e-6, 19e-6, 60e-6, 100e-6, ["V(B1_AMP)", "V(OUT_100K)"]),
536:         ("B2_5mV_5MHz",   "5Meg", "5m", "30u",  "0.01u", 2e-6,  9e-6,  20e-6, 30e-6,  ["V(B2a_OUT)", "V(B2b_OUT)", "V(OUT_1M)"]),
537:     ):
538:         do, _ = run_ltspice(f"oob_{lbl}", build_netlist(v2_line=f"V2 VIN 0 SINE(0 {amp} {fsw} {t_b1 + 1e-6:.2e})",
539:                                                         save_nodes=nodes, analysis_lines=f".tran 0 {tstop} 0 {tstep}"), mode="real")
540:         ts = do["time"]
541:         if lbl.startswith("B1_"):
542:             b1w = [v for t, v in zip(ts, do["v(b1_amp)"]) if t_w0 <= t <= t_w1]
543:             o_base = trapz_mean(ts, do["v(out_100k)"], t_b0, t_b1)
544:             o_mean = trapz_mean(ts, do["v(out_100k)"], t_w0, t_w1)
545:             oob[lbl] = {"amp_min": round(min(b1w), 3), "amp_max": round(max(b1w), 3),
546:                         "dc_shift_mv": round((o_mean - o_base) * 1e3, 3)}
547:         else:
548:             b2aw = [v for t, v in zip(ts, do["v(b2a_out)"]) if t_w0 <= t <= t_w1]
549:             b2bw = [v for t, v in zip(ts, do["v(b2b_out)"]) if t_w0 <= t <= t_w1]
550:             o_base = trapz_mean(ts, do["v(out_1m)"], t_b0, t_b1)
551:             o_mean = trapz_mean(ts, do["v(out_1m)"], t_w0, t_w1)
552:             oob[lbl] = {"b2a_min": round(min(b2aw), 3), "b2a_max": round(max(b2aw), 3),
553:                         "b2b_min": round(min(b2bw), 3), "b2b_max": round(max(b2bw), 3),
554:                         "dc_shift_mv": round((o_mean - o_base) * 1e3, 3)}
555:         print(f"OOB {lbl}: {oob[lbl]}", flush=True)
556: 
557:     # 7. Large-Signal, THD & Overload Protection
558:     dfs, log_fs, _ = run_ltspice("fs_3m5", build_netlist(rs=50.0, v2_line="V2 VIN 0 SINE(0 3.5m 10k)",
559:                                                          save_nodes=["V(OUT_10M)"], extra_lines=[".four 10k V(OUT_10M)"],
560:                                                          analysis_lines=".tran 0 500u 0 0.2u"), mode="real", want_log=True)
561:     o10_fs = [v for t, v in zip(dfs["time"], dfs["v(out_10m)"]) if t >= 200e-6]
562:     m_thd = re.search(r"Total Harmonic Distortion:\s*([0-9.eE+-]+)%", log_fs)
563:     fs_res = {"swing": [round(min(o10_fs), 4), round(max(o10_fs), 4)], "thd_pct": m_thd.group(1) if m_thd else "?"}
564:     print(f"FS 3.5mVpk: {fs_res}", flush=True)
565: 
566:     ol_res = {}
567:     for amp in ("10m", "100m", "1"):
568:         dol, _ = run_ltspice(f"ol_{amp}", build_netlist(
569:             rs=50.0, v2_line=f"V2 VIN 0 SINE(0 {amp} 10k)",
570:             save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)",
571:                         "V(B3_INP)", "V(B3_FB)", "V(VSUM)", "V(OUT_10M)",
572:                         "V(6V_FE_FILT)", "V(-6V_FE_FILT)", "V(5V_POST_FILT)", "V(-5V_POST_FILT)"],
573:             analysis_lines=".tran 0 300u 0 0.5u"
574:         ), mode="real")
575:         p_rail = dol["v(6v_fe_filt)"]; n_rail = dol["v(-6v_fe_filt)"]
576:         p5_rail = dol["v(5v_post_filt)"]; n5_rail = dol["v(-5v_post_filt)"]
577:         ol_res[amp] = {
578:             "I_b1_ma": round(max(abs(x) for x in dol["i(r_in_b1)"]) * 1e3, 2),
579:             "I_b2_ma": round(max(abs(x) for x in dol["i(r_in_b2)"]) * 1e3, 2),
580:             "I_buf_ma": round(max(abs(x) for x in dol["i(r_in_buf)"]) * 1e3, 2),
581:             "I_b2b_ma": round(max(abs(x) for x in dol["i(r_in_b2b)"]) * 1e3, 2),
582:             "I_b3_ma": round(max(abs(x) for x in dol["i(r_in_b3)"]) * 1e3, 2),
583:             "Vid_843_v": round(max(abs(a - b) for a, b in zip(dol["v(b3_inp)"], dol["v(b3_fb)"])), 4),
584:             "p6v_bnc_mv": round((max(p_rail) - min(p_rail)) * 1e3, 2),
585:             "n6v_bnc_mv": round((max(n_rail) - min(n_rail)) * 1e3, 2),
586:             "p5v_bnc_mv": round((max(p5_rail) - min(p5_rail)) * 1e3, 2),
587:             "n5v_bnc_mv": round((max(n5_rail) - min(n5_rail)) * 1e3, 2),
588:             "out10m": [round(min(dol["v(out_10m)"]), 3), round(max(dol["v(out_10m)"]), 3)],
589:         }
590:         print(f"OL {amp:4s}: {ol_res[amp]}", flush=True)
591: 
592:     # 7B. Soaked Csum Polarity-Flip (-1V x 300ms -> +1V)
593:     dfl, _ = run_ltspice("ol_flip", build_netlist(
594:         rs=50.0,
595:         v2_line="V2 VIN 0 PWL(0 0 1m -1 300m -1 300.01m 1 320m 1)",
596:         options_line=".options solver=alt method=gear trtol=7",
597:         save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(R_in_b2b)", "I(R_in_b3)", "V(B3_INP)", "V(B3_FB)"],
598:         analysis_lines=".tran 0 315m 0 100u"
599:     ), mode="real")
600:     ts_f = dfl["time"]
601:     def _pk_f(k): return round(max(abs(x) for t, x in zip(ts_f, dfl[k]) if t >= 0.299) * 1e3, 2)
602:     flip_res = {
603:         "I_b1_ma": _pk_f("i(r_in_b1)"),
604:         "I_b2_ma": _pk_f("i(r_in_b2)"),
605:         "I_buf_ma": _pk_f("i(r_in_buf)"),
606:         "I_b2b_ma": _pk_f("i(r_in_b2b)"),
607:         "I_b3_ma": _pk_f("i(r_in_b3)"),
608:         "Vid_843_v": round(max(abs(a - b) for t, a, b in zip(ts_f, dfl["v(b3_inp)"], dfl["v(b3_fb)"]) if t >= 0.299), 4),
609:     }
610:     print(f"OL Flip: {flip_res}", flush=True)
611: 
612:     # 8. Unseeded Startup & Full Power-Off Suite (insert 0V sense at U1/U15 IN+ pins to capture total pin current incl. C_u1_inp/C_u15_inp)
613:     startup = {}
614:     for sn, v3, v4, v5, v6, ub, ts, tstep, v2l in (
615:         ("B1_simul",          "PWL(0 0 100u 0 5.1m 6)", "PWL(0 0 100u 0 5.1m -6)", "PWL(0 0 100u 0 5.1m 5)", "PWL(0 0 100u 0 5.1m -5)", False, "100m", "100u", "V2 VIN 0 0"),
616:         ("B2_FE_first",       "PWL(0 0 100u 0 5.1m 6)", "PWL(0 0 100u 0 5.1m -6)", "PWL(0 0 50.1m 0 55.1m 5)", "PWL(0 0 50.1m 0 55.1m -5)", False, "100m", "100u", "V2 VIN 0 0"),
617:         ("B4_post_drop",      "6", "-6", "PWL(0 5 1m 5 6m 0)", "PWL(0 -5 1m -5 6m 0)", True, "30m", "100u", "V2 VIN 0 PULSE(0 0.5 0.5m 10u 10u 50m 100m)"),
618:         ("B5_FE_sym_1ms",     "PWL(0 6 1m 6 2m 0)", "PWL(0 -6 1m -6 2m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
619:         ("B6_FE_sym_5ms",     "PWL(0 6 1m 6 6m 0)", "PWL(0 -6 1m -6 6m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
620:         ("B7_FE_neg_first_1ms", "6", "PWL(0 -6 1m -6 2m 0)", "5", "-5", True, "15m", "20u", "V2 VIN 0 0"),
621:     ):
622:         nl_s = build_netlist(
623:             use_bias=ub, v2_line=v2l,
624:             v3_line=f"V3 6V_FE 0 {v3}", v4_line=f"V4 -6V_FE 0 {v4}",
625:             v5_line=f"V5 5V_POST 0 {v5}", v6_line=f"V6 -5V_POST 0 {v6}",
626:             extra_lines=["V_sens_u1 U1_INP U1_PINP 0", "V_sens_u15 U15_INP U15_PINP 0"],
627:             save_nodes=["I(R_in_b1)", "I(R_in_b2)", "I(R_in_buf)", "I(V_sens_u1)", "I(V_sens_u15)"],
628:             analysis_lines=f".tran 0 {ts} 0 {tstep}"
629:         )
630:         nl_s = nl_s.replace("X§U1 U1_INP N017 ", "X§U1 U1_PINP N017 ", 1).replace("X§U15 U15_INP N031 ", "X§U15 U15_PINP N031 ", 1)
631:         ds, _ = run_ltspice(sn, nl_s, mode="real")
632:         startup[sn] = {
633:             "I_B1_ma": round(max(abs(x) for x in ds["i(r_in_b1)"]) * 1e3, 2),
634:             "I_B2_ma": round(max(abs(x) for x in ds["i(r_in_b2)"]) * 1e3, 2),
635:             "I_BUF_ma": round(max(abs(x) for x in ds["i(r_in_buf)"]) * 1e3, 2),
636:             "I_U1_ma": round(max(abs(x) for x in ds["i(v_sens_u1)"]) * 1e3, 2),
637:             "I_U15_ma": round(max(abs(x) for x in ds["i(v_sens_u15)"]) * 1e3, 2),
638:         }
639:         print(f"Startup/Off {sn:20s}: {startup[sn]}", flush=True)
640: 
``````


---

## 步骤 31 — Gemini  <sub>2026-12-20T17:22:20Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm checking the measurement setup: the current through R_in_b1 should equal the op-amp input pin current, since that resistor feeds only U_B1's IN+. I_U1 also picks up the C_u1_inp current, which is already accounted for. The 10.41 mA reading on R_in_b3 looks suspicious, because most of that current seems to go into the BAV99 rather than the OPA843 pin.

I'm moving on to the OPA843's own input pin current, which hasn't been measured. The BAV99 clamps the B3 input to about ±0.88 V, and with the feedback through Rf and Rg the differential input works out to roughly 0.886 V, which looks fine. Next I'm checking the OPA1612's ±10 mA input current limit and whether its macro-model includes the internal protection diodes, since the mA-level readings suggest it does.

I'm now looking at the transient tests: the 300 µs runs can't capture the slow charging of Csum and Cg, which is why the separate 300 ms flip test exists. The THD measurement is also questionable, since the waveform compression may limit the `.four` accuracy. Finally, the PSRR figures use the midband gain at 1 kHz instead of the actual gain at each test frequency, so the input-referred values at higher frequencies are off.

The 164 dB figure comes from dividing the output by the 1 kHz midband gain, even though the 100 kHz filter already attenuates the output at 1 MHz and 10 MHz, so that is a methodology error to flag. The OUT_10M result is only slightly affected until frequencies above 10 MHz. I also want to compare the 128 dB nominal 100 Hz PSRR against the 110 dB M1 case, since a 2% β mismatch alone seems to be the source of that gap, and I need to check whether that matching assumption fits the JFE2140.

I'm checking whether the JFE2140 pair actually matches as well as the model assumes, since the Vgs mismatch is the main thing I still need to look up. The 0.1% Rd tolerance and 22 µF coupling caps are minor next to that. On the low-frequency noise at 1 Hz, the roughly 10 nV/√Hz figure looks dominated by the 220k bias resistor and coupling cap rather than the JFET, so I'll set the M1 corner aside and confirm the mismatch values first.

I'm going to look up the JFE2140's matching specs, especially the Vgs mismatch, to see whether the model's assumed pair matching holds up.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>search_web</code></summary>

``````
{
  "query": "JFE2140 datasheet IDSS VGS(off) gate-to-source voltage mismatch noise 1/f 10 Hz transconductance absolute maximum gate current"
}
``````

</details>
<details><summary>工具调用：<code>search_web</code></summary>

``````
{
  "query": "Omron G6KU-2 single-winding latching relay G6K-2 non-latching"
}
``````

</details>

---

## 步骤 32 — 工具输出  <sub>2026-12-20T17:22:47Z</sub>

``````
Created At: 2026-12-20T12:22:47-05:00
Completed At: 2026-12-20T12:22:56-05:00
The search for "JFE2140 datasheet IDSS VGS(off) gate-to-source voltage mismatch noise 1/f 10 Hz transconductance absolute maximum gate current" returned the following summary:
Based on the Texas Instruments **JFE2140** dual N-channel JFET datasheet, here are the specifications for the parameters you requested:

### 1. Drain-to-Source Saturation Current ($IDSS$)
* **Typical / Range:** **18 mA** typical ($I_{DSS}$ range typically specified from **12 mA to 23 mA** at $V_{GS} = 0\text{V}$, $V_{DS} = 10\text{V}$)[1].
* **$IDSS$ Ratio (Matching):** $0.95 \text{ (min)} / \mathbf{1} \text{ (typ)} / 1.05 \text{ (max)}$[1].

### 2. Gate-to-Source Cutoff / Mismatch Voltage ($V_{GS(off)}$ / $\Delta V_{GS}$)
* **Gate-to-Source Cutoff Voltage ($V_{GSC} / V_{GS(off)}$):** **$-1.15\text{V}$ typical** (Min: $-1.5\text{V}$, Max: $-0.9\text{V}$ at $V_{DS} = 10\text{V}, I_{DS} = 0.1\mu\text{A}$)[1].
* **Gate-to-Source Voltage ($V_{GS}$ operating points):** 
  * At $I_{DS} = 100\mu\text{A}$: $-0.85\text{V}$ typ[1]
  * At $I_{DS} = 2\text{mA}$: $-0.6\text{V}$ typ[1]
* **$V_{GS}$ Mismatch ($\Delta V_{GS}$ / Offset):** **$\pm 4\text{ mV}$ max** tested ($\sim 1\text{ mV}$ typical at $I_{DS} = 2\text{mA}$)[1].

### 3. Noise ($1/f$ and $10\text{ Hz}$)
Input-referred voltage noise ($e_n$) depends on the quiescent bias current ($I_{DS}$). At standard operating points:
* **At $I_{DS} = 2\text{mA}$:**
  * **$10\text{ Hz}$ Noise:** **$2.4\text{ nV}/\sqrt{\text{Hz}}$**[1]
  * **$1\text{ kHz}$ (White Noise):** $1.1\text{ nV}/\sqrt{\text{Hz}}$[1]
  * **$0.1\text{ Hz}$ to $10\text{ Hz}$ Peak-to-Peak:** $0.12\ \mu\text{V}_{\text{PP}}$[1]
* **At $I_{DS} = 100\mu\text{A}$:**
  * **$10\text{ Hz}$ Noise:** **$5.4\text{ nV}/\sqrt{\text{Hz}}$**[1]
  * **$1\text{ kHz}$ (White Noise):** $2.5\text{ nV}/\sqrt{\text{Hz}}$[1]
  * **$0.1\text{ Hz}$ to $10\text{ Hz}$ Peak-to-Peak:** $0.26\ \mu\text{V}_{\text{PP}}$[1]

### 4. Transconductance ($g_{fs}$ / $g_m$)
* **At $I_{DS} = 100\mu\text{A}$:** $2.1\text{ mS}$ typ[1]
* **At $I_{DS} = 2\text{mA}$:** $10\text{ mS}$ typ[1]
* **Full Conduction Transconductance ($V_{GS} = 0\text{V}$):** **$30\text{ mS}$ typical** (Min: $24\text{ mS}$)[1]

### 5. Absolute Maximum Gate Current & Ratings
* **Input Gate Current ($I_G$ - Operating):** $\le \pm 10\text{ pA}$ max at room temperature ($V_{DS} = 2\text{V}$)[1].
* **Absolute Maximum Ratings Table Limits:**
  * **Gate-to-Source / Gate-to-Drain Current ($I_{GS}, I_{GD}$):** **$\pm 20\text{ mA}$**[2]
  * **Drain-to-Source Current ($I_{DS}$):** $\pm 50\text{ mA}$[2]
  * **Gate-to-Source / Gate-to-Drain Voltage ($V_{GS}, V_{GD}$):** $-40\text{V}$ to $0.1\text{V}$[2]
  * **Drain-to-Source Voltage ($V_{DS}$):** $-40\text{V}$ to $40\text{V}$[2]
  * **Clamp Diode Current ($I_{VCL}, I_{VCH}$):** $\pm 20\text{ mA}$ (DC), $\pm 200\text{ mA}$ ($50\text{-ms}$ pulse)[2]

Sources:
[1] [ti.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGddm4GsteBc2Fb2m5VGBTScdRMbEf804WqlZvHxUVoSNbSruFi9R_WmQrEqF1SwIyRIsCjEIcNIJTEDGFZxGzC7ikqU3A5oNC-S7kqu88LrcXNAVL40lrCv1hLA5lNNg-hvjA=)
[2] [ti.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHnWDRocrez81w6ubKIVCJUYzf3pwVDUfVU5FTziLSIGwVLIZmRQTAbVQLG_ygOT0eX_RiIYUo5vRM9Cqs5Pvj8Vjus3sZkv8MEMgsaeZ0IM282Z6r27KLjBtxUlZfBOvP7oo4=)

Note: Source URLs are HTTP redirects; check where they resolve if you need the direct link.
``````


---

## 步骤 33 — 工具输出  <sub>2026-12-20T17:22:47Z</sub>

``````
Created At: 2026-12-20T12:22:47-05:00
Completed At: 2026-12-20T12:23:03-05:00
The search for "Omron G6KU-2 single-winding latching relay G6K-2 non-latching" returned the following summary:
The terms **G6KU-2** and **G6K-2** refer to popular families of subminiature, low-profile DPDT (2-pole, 2 Form C) surface-mount and through-hole signal relays manufactured by Omron[1][2]. 

The primary distinction between them lies in their **relay function (latching vs. non-latching)**[1]:

### 1. Omron G6K-2 (Non-Latching / Single-Side Stable)
* **Function:** Standard non-latching relay[1][2]. 
* **Operation:** When voltage is applied to the coil, the relay switches states (contacts change position). When power is removed from the coil, the relay **springs back to its default (rest) state**.
* **Power Consumption:** Requires continuous coil current/power to maintain the energized state.
* **Use Case:** General signal switching where default fallback behavior upon power loss is required.

### 2. Omron G6KU-2 (Single-Winding Latching)
* **Function:** Latching (magnetic holding) relay[3]. The "U" designation specifically denotes a single-winding latching model[1].
* **Operation:** 
  * It uses a polarized magnetic structure[4]. Applying a voltage pulse of one polarity **sets** the relay, closing the contacts. 
  * Even when power is completely removed, the internal permanent magnet **holds** the contacts in that position indefinitely[4].
  * To return (reset) the contacts to their original state, a voltage pulse of **reversed polarity** must be applied to the single coil.
* **Power Consumption:** Highly energy-efficient. It draws power *only* during the brief switching pulse, making it ideal for battery-operated or power-sensitive devices[4].
* **Thermal Benefit:** Because it doesn't require continuous coil current, it eliminates coil self-heating issues, preventing thermal degradation or contact film buildup during long periods of continuous "ON" time[3].

---

### Common Shared Specifications
Aside from their internal magnetic/latching configurations, both families share physical and electrical traits (typically denoted by suffixes like `-Y` for enhanced impulse withstand voltage[1] and `-F`, `-G`, or `-P` for terminal types[1]):

* **Contact Form:** DPDT (2-pole, 2 Form C)[5][6]
* **Dimensions:** Ultra-compact subminiature footprint (typically 10.0 × 6.5 × 5.2 mm)[1]
* **Contact Ratings:** Low-signal switching (typically max carrying current up to 1A–2A depending on the specific series/sub-type, max switching voltage of 125 VAC / 60 VDC)[1][7].
* **Applications:** Telecommunications, test and measurement equipment, security systems, medical equipment, and automation controls[1][3].

Sources:
[1] [aratas.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQErphePiznYbFPHEcnp2Fu2Vq28iWxhFvDUlX2xaY2YMRujAeOfdgdn10uGqV7OioMZhQapA2EU2_FSiE2hSg3YPNAO4QINjYyKpgjdgnjR1KRR9a-rQMGmnYk8FHsf)
[2] [conrad.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFK8a7FfasSRY5QRPTsmvtM7qMIfJIPQXM6-1VteR_HfF53eUdG6cEW3r5jPYroHoVAzdtKazzI4JbRUtxa6mWxfXzm6goE4G1BwZreYO-zkK1-vGyjtAcXi4FH_2cDaER-lFC3V4a1xIqQk-ZmawqEl5gftflpeV2uy5O86NIaijG2Vrxwq7HRT5SKaGLlSGcjrazId4HJlv3ikVMdRhsH1cMXbD3Nx36EMTrceYqpu7bt9ENuAKw2AbusQAVLibWXawZKzF_s_i8pEtdYcKi92trr)
[3] [digikey.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHlQ4DI7-_aKpgzNjaQcb0z7pHUB6vBJEF2z7D3Bj1dR-uzzEGf7NLAU0vhN2NrTWf2bsCMRmxguulDWdHaQuvh0A7Qs817i8NEAmI8G1f8cre_IgPuCKVxrDrReLTdm54ni1zGsmmxDqpzpsuvVw9p6hGYP7mHOjq5Ma8sGRGP99etBkPnv5KYOF0=)
[4] [jlcpcb.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGm_S6mqBhcaot2WdqN9pArfI2WqfMjbvc-PmgVcGv1klENQtkmNFxgoLSouRKZLDwoz6NAlejwRlHN5-jiz96-TewjteG5Qu2StlRmPBsmraqHL1yp6_uabyaSoD0c1KhOrmRZKGmMrw==)
[5] [jinftry.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEBna-R1qdBy6_oiDSXAuvxpyCYMfnBkL-kZWb6fh21Ozbi4yM-xwbLayNB7G-DlMC1-BTvEEvVrHH0LlYBXza59GSL5fDBud_tMp0gzsXEnU8UtYVImdzbaUwSKTG1x-nuUioP4tCisYgrkVc-hyQoRhT0xohy2z500tBu7JojHLQ=)
[6] [datasheet.technology](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF2fKgpWfOD_gl4CQgsgoJwPNM9dKhsRUyUD4QeFINwNxdE7LvOP77Wk9hRV7nzj7W-QeflKM3-F0D7XXCprKg4MOtgVqN4ji32xCJiP-jq1awFousUgGc3FwpjKFV8Y93mxdagdB912HHpdCBZDBm5ewjwha9gCy1WMkqPboA=)
[7] [hakur.ru](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHJeLb5Q2TV27O9uG21v2BcnCceoWWOm10MwZZ7NnzF1m4tIgzucoO3e6LsacNlloC8mYpiTeio5bB_xnOtL-bQQtgY4rlmdh1b_etLSMQLXitAadPbCxvRl_ncpw==)

Note: Source URLs are HTTP redirects; check where they resolve if you need the direct link.
``````


---

## 步骤 34 — Gemini  <sub>2026-12-20T17:23:03Z</sub>

<details><summary>思考过程（thinking）</summary>

Confirmed the G6KU-2 latching, which is a useful result. Next I'm pulling together the JFE2140 figures from the search: drain current around 12 to 23 mA, pinch-off voltage between -0.9 and -1.5 V, and noise of about 2.4 nV at 10 Hz and 1.1 nV at 1 kHz.

Now I'm checking the model's parameters against the datasheet: a typical IDSS of 18 mA with Vgs(off) of -1.15 V gives a similar transconductance, about 10 mS, though the model's IDSS of 13.5 mA sits at the low end of the range. I'm also weighing the harsher corners: the one with a pinch-off near -0.6 V falls outside the datasheet limits, while a -0.9 V corner with 23 mA would push the gm up and cut the phase margin.

Checking the 2.4 nV figure against the KF calibration: the 1/f part comes to about 2.14 nV and the white part is 1.1 nV, which combine to the 2.4 nV spec, so the model matches the typical datasheet number. The datasheet value is only typical, though, and 1/f noise can vary by two or three times from lot to lot.

I'm checking the noise calibration here: the KF value that the 2.4 nV figure was matched against comes out close, with the remaining question being lot-to-lot variation in the 1/f component.

Now I'm checking the JFE2140 transconductance against the model, and the 10 mS datasheet figure lines up with the model's 10.6 mS. Next I'm working out how the OPA1612's input noise carries through the JFET stage, where the gain is gm times Rd.

Working through the noise budget, I'm checking whether the resistor noise from the drain loads was left out of the earlier totals. Each 1.3k drain resistor contributes about 0.36 nV per channel once referred to the input, which is significant against the 2.4 nV figure, so I need to recompute the white noise term with it included.

I'm checking the drain-resistor noise next, since it's the piece I hadn't folded into the white-noise term yet. Each 1.3k drain resistor adds noise that, once referred to the input through the stage gain, is large enough to matter against the 2.4 nV target, so the total needs recomputing with it included.

Now I'm working through the drain-resistor contribution, which turns out to be larger than I'd assumed. Referred to the input, each 1.3k drain resistor adds about 0.37 nV, and with both included the per-channel total comes to roughly 1.71 nV.

I'm working out the overall noise of the design: each JFE2140 runs at 2 mA and contributes about 1.1 nV/√Hz, so four of them give roughly 1.28 nV/√Hz in total. The differential pair costs a factor of √2, and putting two channels in parallel recovers it.

I'm considering whether a single-ended common-source stage with both JFE2140 halves paralleled would beat the differential layout on noise, since that would give roughly 0.6–0.7 nV/√Hz against the current 1.28 nV/√Hz, which makes the present design look somewhat noise-inefficient for its device count.

Now I'm checking the remaining gaps: the ground is idealized with no return-path inductance, and the global feedback runs through shared ground and supply paths from the output stage.

Now I'm noting the remaining gaps in the simulation: the supply rails are ideal sources, so LDO noise and battery noise never enter the noise run, and the electrolytic capacitors' own noise is still unaccounted for.

Now I'm checking the stability margins: the composite loop gives about 49° of phase margin nominally and 37° at the SHG corner, and the high-gm corner hasn't been simulated yet, so I'd estimate it somewhere around 42–45°. The result also depends on the 3.9 pF compensation capacitor C2.

Next I'm looking at the stability margins and what they hinge on: the OPA1612's gain-bandwidth is only given as a typical figure, with no min/max spread, so a 49° nominal margin hasn't been checked against GBW variation. The compensation capacitor C2 at 3.9 pF also carries tolerance and PCB parasitics, and the worst case I ran (C2 down 0.25 pF with 0.2 pF added) still dropped the margin to about 41°. Separately, the OPA1611 follower sits at about 46° of phase margin with no added capacitance.

Next I'm checking the OPA1611 follower, which sits at about 46° of phase margin and should give only modest peaking near 30 MHz, so the output flatness looks fine. The tail-servo stage has a comfortable 87.5° margin. The remaining question is whether the two composite channels couple through the shared VSUM network via the 440 Ω link, since the cascode bias nodes are separate per channel.

Now I'm looking at the shared 15Ω filter node feeding both channels, which looks like a minor common-impedance coupling path. I'm also noting that the Tian analysis assumed an ideal ground and a single-temperature operating point. On the model side, the 10 MHz behavior near the OPA1612's GBW is where macro-model accuracy starts to fall off, so the phase margin at 11 MHz needs care, and the OPA1611 follower's 46° margin at around 34 MHz sits in the same uncertain region.

Now I'm checking the input protection: the S1M diode's forward recovery isn't really captured by the SPICE model, which only handles reverse recovery, so the ESD and hot-plug conclusions drawn from it aren't trustworthy yet.

Now I'm checking the input protection, since the S1M diode's forward recovery isn't modeled by SPICE, and the ESD clamp is only a crude switch model.

Now I'm checking the ESD clamp numbers: the 23.69 mA transient I'd flagged against the ±20 mA DC limit may actually sit within the 200 mA pulse rating, so that comparison looks overly conservative. The behavioral switch model behind that current figure can't really be trusted for magnitude either.

I'm checking how the input clamp behaves at power-off: the JFE2140 clamps tie to rails that sit at zero volts when unpowered, so a hot-plugged 12 V source could push current through that path. If the latching G6KU was left closed when power dropped, the interlock wouldn't protect against it, so the 23.69 mA and 31.54 mA figures depend on that state.

Now I'm checking the bias robustness of the J309 stage: across the spec range, VGS(off) runs from -1 to -4 V and IDSS from 12 to 30 mA, but the netlist fixes VG at 0.535 V, so the corners would need circuit changes (R40 and R39 values) to hold the operating point.

Checking the J309 case at the low-|Vp| end against the JFE2140 at the high-|Vp| end: the JFE2140 source sits near 1.06 V, which leaves only about 0.07 V across it, well into triode, so the gain would collapse.

Now I'm checking whether LTspice is installed so I can run a few targeted sims instead of only analysing the circuit on paper. Then I'm working through the high-|Vp| corner of the MMBFJ309: with IDSS of 30 mA and VGS(off) at -4 V, the source sits near 3.5 V and the drain falls below it, so the cascode would end up in an inverted, triode-like state.

Now I'm checking the cascode bias at the high-|Vp| corner: with the MMBFJ309 at about -3.5 V pinch-off, the R40/R39 divider sets the gate around -0.6 V, so the J309 source lands well above the drain and the cascode slips into triode.

Now I'm weighing the bias scheme itself: the handoff already plans per-lot hand-selection of R39/R40 with jumper pads, but the cascode gate is referenced to the fixed 6V_JFET rail rather than tracking the JFE2140's Vgs. A bootstrapped gate tied to the common-source node would follow the JFET's spread and avoid relying on that selection.

Now I'm checking the cascode gate at the high-|Vp| end: with the MMBFJ309's spec range, the gate bias is fixed to the 6V_JFET rail, so a bootstrapped gate referenced to the common-source node might track the JFE2140's spread instead. The OPA1612's common-mode margin is about 0.68 V, which I'd keep in mind if the battery sags toward cutoff and the LDO dropout matters.

Now I'm reviewing the low-frequency behavior: the high-pass corners at about 3.4 Hz and 5.2 Hz could shift the 10 Hz noise readings by roughly half a dB to over a dB, so I want an AC sim to pin that down rather than estimate it.

Now I'm checking whether the KiCad schematic matches the simulated netlist, since the notes say the LNA_Test changes aren't merged into v10–v12 yet. I'll also look at the evaluation report's targets and the earlier envelope and mismatch results.

I'm going to check whether the KiCad schematic matches the simulated values, starting with a few components like Rd and C2, since the hardware changes may not be merged yet. Then I'll see whether LTspice is available for a few targeted simulations.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "$p=@(\"$env:LOCALAPPDATA\\Programs\\ADI\\LTspice\\LTspice.exe\",\"C:\\Program Files\\ADI\\LTspice\\LTspice.exe\",\"C:\\Program Files\\LTC\\LTspiceXVII\\XVIIx64.exe\"); $p | % { \"$_ : $(Test-Path $_)\" }; Select-String -Path Simulation\\No_Virtual_GND\\tests\\signoff_v13\\run_signoff_v13.py -Pattern \"LTSPICE|NOISE_FREQS|PSRR_FREQS\" | Select -First 8 | % { $_.Line }",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Check LTspice install"
}
``````

</details>
<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\docs\\LNA_Evaluation_Report.md"
}
``````

</details>

---

## 步骤 35 — 工具输出  <sub>2026-12-20T17:24:19Z</sub>

``````
Created At: 2026-12-20T12:24:19-05:00
Completed At: 2026-12-20T12:24:20-05:00
Command exited with code 0.

Command output:
C:\Users\GoodUser\AppData\Local\Programs\ADI\LTspice\LTspice.exe : False
C:\Program Files\ADI\LTspice\LTspice.exe : True
C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe : False
PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
NOISE_FREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]
def find_ltspice() -> str:
        Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
    raise FileNotFoundError("LTspice.exe not found in standard install paths")
LTSPICE = find_ltspice()
def run_ltspice(tag, netlist, mode="mag", want_log=False):

``````

退出码：`0`


---

## 步骤 36 — 工具输出  <sub>2026-12-20T17:24:19Z</sub>

``````
Created At: 2026-12-20T12:24:19-05:00
Completed At: 2026-12-20T12:24:20-05:00
Showing lines 1-116 of 116
1: # JFE2140 三路分级后级超低噪声前置放大器 — 仿真评估总报告
2: 
3: > **测试基准**：`Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.cir`（分支 `sim/v5-3branch` / `main`，`20fd58f` / `6994d31`）  
4: > **仿真环境**：LTspice 24.1.10 (`solver=alt`)，所有曲线均由真实 `.raw` 仿真数据绘制。
5: 
6: ---
7: 
8: ## 1. 整体性能水平与幅频/噪声曲线
9: 
10: 本方案采用**双路并联差分 `JFE2140 + MMBFJ309 Cascode + OPA161x` 复合前端**（增益 `40 V/V = 32.04 dB`），后级移除原 `BCM847DS` 射随缓冲，改用无源平均合路 `VSUM` 驱动三档输出。
11: 
12: ![三路输出幅频响应与输入等效电压噪声密度](./fig1_freq_response_noise.png)
13: 
14: | 支路 | 中频增益 (1 kHz) | -3 dB 带宽 | 10 Hz 噪声 | 100 Hz 噪声 | 10 kHz–1 MHz 白噪平台 | 10 MHz 噪声 | 一阶积分噪声 (估算) |
15: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
16: | **`OUT_100K`** (`OPA161x`) | `70.00 dB` (3162×) | `3.5 Hz – 100 kHz` | `1.430 nV/√Hz` | `1.233 nV/√Hz` | **`1.211 nV/√Hz`** | `1.226 nV/√Hz` | `0.48 µVrms` |
17: | **`OUT_1M`** (`OPA843`) | `70.00 dB` (3162×) | `3.5 Hz – 1.00 MHz` | `1.564 nV/√Hz` | `1.249 nV/√Hz` | **`1.211 nV/√Hz`** | `1.227 nV/√Hz` | `1.52 µVrms` |
18: | **`OUT_10M`** (`OPA843`) | `58.39 dB` (831×) | `3.4 Hz – 13.18 MHz` | `1.559 nV/√Hz` | `1.248 nV/√Hz` | **`1.211 nV/√Hz`** | `1.227 nV/√Hz` | `5.5 µVrms` |
19: 
20: - **等效热噪声电阻**：`88.5 Ω`（低于单只 `100 Ω` 电阻热噪声）。
21: - **`VSUM` 低频截止频率说明**：两路 `220 µF // 100 nF` + `220 Ω` 与 `10 kΩ` 构成的一阶高通截止频率为 **`0.036 Hz`**（`1 Hz` 处仅衰减 `-0.006 dB`）；你在 `[1 Hz, 20 MHz]` 看到的 `3.4 Hz` 滚降来自后级反馈接地腿 **`Rg = 100 Ω` + `Cg = 470 µF`**。
22: - **对比商用标杆**：底噪明显优于 `SRS SR560`（`4 nV/√Hz`, 1 MHz）、`FEMTO DLPVA-100-F-S`（`5.5 nV/√Hz`, 100 kHz）和 `Picotest J2180A`（`~2.4 nV/√Hz`, 100 MHz）；距顶级单端 FET 前放 `NF SA-220F5`（`0.5 nV/√Hz`, 80 MHz）差约 `7.7 dB`。
23: 
24: ---
25: 
26: ## 2. 分频段噪声贡献拆解与 `VSUM` 低频串扰
27: 
28: 在 LTspice `.noise` 导出全器件 RTO 噪声后，剔除带 `.` 的子机理避免重复计算，逐频点验证 **`Sum/Tot = 1.0000`**。
29: 
30: ![分频段噪声功率占比与 OUT_100K 反向串扰验证](./fig2_noise_breakdown_stacked.png)
31: 
32: ### 关键结论
33: 1. **中高频平台（`100 Hz – 10 MHz`）完全由前级决定**：
34:    - `JFE2140` 占 **`77.9% – 79.9%`**（其中沟道热噪声 `.sid` 占 `70.8%`，模型内置源极电阻 `RS = 8 Ω` 占 `9.1%`）；
35:    - `R6/R7/R14/R17 (1.8 kΩ)` 占 **`6.6%`**；
36:    - 输入/反馈 `10 Ω` 电阻（`R12/R22` + `R1/R23`）合计占 **`10.8% – 11.0%`**；
37:    - 前级 `OPA161x (U5/U14)` 占 **`2.2%`**（`10 MHz` 升至 `3.8%`）；
38:    - 后级 `OPA843`、`MMBFJ309`、合路电阻 `Rsum` 合计 `< 0.5%`。
39: 2. **发现低频隐患：`1 Hz – 10 Hz` 处 `OPA843` 反向串扰污染 `OUT_100K`**：
40:    - 三路后级并联在同一个无源节点 `VSUM` 上，`1 Hz` 时 `220 µF` 容抗较大，两颗 `OPA843` 的 **`1/f` 输入基极电流噪声（`.fib`）** 在 `VSUM` 上产生大压降并回灌到 `OUT_100K`。
41:    - `1 Hz` 时 `OUT_100K` 噪声功率的 **`90.1%`**（`B2` `45.05%` + `B3` `45.05%`）来自两颗 `OPA843`，本支路 `B1 (OPA161x)` 仅占 `0.16%`！若将 `B2/B3` 与 `VSUM` 隔离，`1 Hz` 底噪可从 `6.30` 降到约 `1.99 nV/√Hz`。
42: 
43: ---
44: 
45: ## 3. PSRR 曲线与失配敏感度（`JFE2140` & `MMBFJ309`）
46: 
47: ![+7V PSRR+ 与 -3V PSRR- 频响对比曲线](./fig3_psrr_curves.png)
48: 
49: ### 3.1 `JFE2140` / `Rd` 失配敏感度摘要（`OUT_10M`）
50: 
51: | 工况 | `PSRR+` [10 / 1k / 100k / 1M / 10M] | `PSRR-` [10 / 1k / 100k / 1M / 10M] | 说明 |
52: | :--- | :---: | :---: | :--- |
53: | `00_Nominal` | `115.5 / 108.0 / 68.8 / 48.9 / 31.6` | `141.4 / 123.3 / 83.3 / 63.3 / 40.6` | 无失配基线 |
54: | `JFE ΔVTO +10 mV` 单独 | `115.5 / 108.0 / 68.8 / 48.9 / 31.6` | `141.3 / 123.3 / 83.3 / 63.4 / 40.6` | **几乎零影响 (`≤ 0.1 dB`)** |
55: | `JFE Δβ +2%` / `+5%` | `83.3` / `75.6` (`@10 Hz`), 高频不变 | `82.2` / `74.4` (`@10 Hz`), `93.5` / `85.7` (`@1k`) | 每翻倍掉 `~6 dB` |
56: | `JFE Δλ +30%` 单独 | `79.3 / 105.8 / 68.8 / 48.9 / 31.6` | **`64.6 / 64.1 / 64.1 / 60.5 / 40.3`** | **`-3V` 低中频最敏感** |
57: | `Rd +1%` (`R6/R14`) | `87.7 / 108.8 / 68.6 / 48.7 / 31.5` | `86.8 / 99.4 / 83.0 / 63.2 / 40.7` | 建议 `0.1%` 电阻 |
58: | **极端失配 + `22Ω/MLCC`** | `69.2 / 111.5 /` **`79.2 / 59.1 / 35.7`** | `68.2 / 80.6 / 78.8 / 63.4 / 41.0` | **高频稳赚 `+10.4 dB`** |
59: 
60: - **`+7V` 的 `100 kHz–10 MHz` PSRR+ 对 JFET 失配几乎免疫**（瓶颈在 `U5/U14 OPA161x` 的高频 CMRR）。
61: - 电池供电场景下**无需 LT3042 / LT3093**；普通低噪 LDO + 给 JFET 漏极加 `22 Ω + 10 µF // 100 nF // 10 nF` RC 退耦即可在 `10 kHz–3 MHz` 额外赚回 `9–11 dB`（压降仅 `0.172 V`）。
62: 
63: ---
64: 
65: ## 4. `MMBFJ309` 失配、`10 MHz` 峰化根因与 `Rd=1.5 kΩ + VG=0.88 V` 优化
66: 
67: ![两端管压降 Vds 裕量对比与 10 MHz 峰化根因](./fig4_mmbfj309_headroom_and_peaking.png)
68: 
69: ### 4.1 为什么 `VG` 不能盲目抬高（跷跷板效应）
70: - 原版 `Rd = 1.8 kΩ` 下，`U2 + JF1` 总共有约 `2.88 V` 可分压（`VO1- = 3.476 V`，`N015 = 0.592 V`）。
71: - **`VG = 0.55 V`（原版）**：标称对半分（`1.39 V` / `1.49 V`），但 `ΔVto = +1.0 V` 时底管 `Vds(U2)` 被压到 **`0.398 V`**，`-3V PSRR-` 断崖崩至 **`34.5 dB`**；再叠加 `Beta -30%` 甚至无法收敛。
72: - **仅抬高 `VG` 至 `1.05 V`**：救活了 `+1.0 V` 极端工况，但在 `ΔVto = -1.0 V` 时把顶管 **`Vds(JF1)` 压到了 `0.269 V`**，反而引发 **`+2.48 dB`（极端 `+3.63 dB`）** 的 `10 MHz` 峰化！
73: 
74: ### 4.2 `10 MHz` 峰化的实测根因：Cascode 漏穿
75: - 当 `Vds(JF1)` 掉到 `0.269 V` 时，`JF1` 进入线性区失去恒流源隔离作用，`VO1-`（`+21.9 dB @ 10 MHz`）直接穿通灌回 `U2` 漏极 `N011`：**`V(N011)` 从 `+0.97 dB` 暴涨 `+18.6 dB` 至 `+19.57 dB`**（对侧 `N012` 仅 `+1.90 dB`）。
76: - 密勒效应复活 + 差分两支路严重失配，吃掉了 `U5 (OPA161x)` 复合环路的相位裕度，于是前级 `OUT1` 自身出现 **`+2.81 dB`** 欠阻尼峰化。
77: 
78: ### 4.3 推荐优化方案对比：`Rd = 1.5 kΩ + VG = +0.88 V`（`R39/R3 = 3.92K, R40/R4 = 6.19K`）
79: 
80: | 指标（最坏工况覆盖 `ΔVto = ±1.0 V`） | 原版 (`Rd=1.8K, VG=0.55V`) | 推荐 (`Rd=1.5K, VG=0.88V`) | 改善幅度 |
81: | :--- | :---: | :---: | :---: |
82: | 标称 `Vds(U2) / Vds(JF1)` | `1.392 V / 1.492 V` | **`1.720 V / 1.751 V`** | 两端各多出 `+0.3 V` |
83: | `±1.0 V` 极端最小 `Vds` | `0.398 V`（且 `hiVto` 崩） | **`0.618 V / 0.636 V`** | 全收敛，稳留饱和区 |
84: | 标称 / 极端 `10 MHz` 峰化 | `+0.48 dB` / `+1.79 dB` | **`+0.04 dB` / `+0.18 dB`** | **几乎完全拉平** |
85: | `±1.0 V` 极端 `PSRR+ @ 10 Hz` | `51.9 dB` | **`86.6 – 89.1 dB`** | **`+34.7 dB` 以上** |
86: | `±1.0 V` 极端 `PSRR- @ 1 kHz` | `34.5 dB` | **`86.6 – 88.7 dB`** | **`+52.1 dB` 以上** |
87: | `100 kHz` 白噪声底 `e_n,in` | `1.2111 nV/√Hz` | **`1.2185 nV/√Hz`** | 仅 **`+0.007 nV/√Hz` (`+0.6%`)** |
88: 
89: ---
90: 
91: ## 5. 下一步工程落地建议
92: 1. **同步更新主电路**（待确认）：将 `Rd = 1.5 kΩ` + `R39/R3 = 3.92 kΩ`、`R40/R4 = 6.19 kΩ`（`VG = +0.88 V`）及 `+7V` JFET 支路 `22 Ω + MLCC` RC 退耦同步到 `.cir` / `.asc` 与偏置文件。
93: 2. **`VSUM` 串扰消除**：若关注 `1–10 Hz` 超低频噪声，把 `B2/B3 (OPA843)` 与 `VSUM` 隔离（缓冲或开关接入），再视需要调整 `Csum` 截止频率。
94: 3. **`MMBFJ309` 简单筛选**：用 `SOT-23-3 翻盖测试座` + 简易 `2 mA` 恒流源（塑料镊子夹放避开体温）配对到 **`|ΔVgs| ≤ 0.2 V`**，即可获得极佳一致性与低频 PSRR。
95: 4. **原始数据索引**：
96:    - [PSRR_MISMATCH_RESULTS.md](../tests/psrr_jfet_mismatch/PSRR_MISMATCH_RESULTS.md)
97:    - [MMBFJ309_MISMATCH_RESULTS.md](../tests/mmbfj309_mismatch/MMBFJ309_MISMATCH_RESULTS.md)
98:    - [README.md](../README.md)
99: 
100: ---
101: 
102: ## 6. `v6` / `v7` 真实负载验证记录（`sim/v7-real-loads`）
103: 
104: 在 `v6`（`Rd = 1.5 kΩ`、`VG = +0.88 V`、`B2` 双 `OPA1612` 级联 `10×8`、`B3` 为 `OPA1612` 跟随缓冲 + `OPA843`）基础上，正式加入 `Rser_10M = 50 Ω` 源端匹配电阻并验证真实仪器负载：
105: 
106: | 支路 / 负载工况 | `1 kHz` 增益 | `-3 dB` 带宽 | `10 MHz` 误差 | 峰化 | `100 µV` 阶跃过冲 |
107: | :--- | :---: | :---: | :---: | :---: | :---: |
108: | `OUT_100K`（`1 MΩ // 15 pF` / `115 pF`） | `70.00 dB` | `[3.3 Hz, 0.10 MHz]` | `-62.9 dB` | **`-0.00 dB`** | 无振铃 |
109: | `OUT_1M`（`1 MΩ // 15 pF`） | `70.01 dB` | `[5.2 Hz, 1.00 MHz]` | `-26.3 dB` | **`+0.00 dB`** | **`+0.03%`** |
110: | `OUT_1M`（`1 MΩ // 115 pF`, `1 m` 线） | `70.01 dB` | `[5.2 Hz, 0.93 MHz]` | `-27.1 dB` | **`+0.00 dB`** | 单调无振铃 |
111: | `OUT_1M`（`115 pF`, `Clp_B2 = 820 pF`） | `70.01 dB` | `[5.2 Hz, 1.08 MHz]` | `-25.5 dB` | **`+0.00 dB`** | — |
112: | **`OUT_10M`（`50 Ω → 50 Ω` 匹配）** | **`52.37 dB`** (415×) | **`[3.3 Hz, 13.08 MHz]`** | **`-0.07 dB`** | **`+0.15 dB`** | **`+9.5%`** |
113: | `OUT_10M`（误接 `1 MΩ // 115 pF`） | `58.39 dB` | `[3.3 Hz, 13.08 MHz]` | `+0.01 dB` | `+0.23 dB` | — |
114: 
115: - **`OUT_10M` 匹配输出底噪**：`508.6 nV/√Hz` = **`-112.9 dBm/Hz`**（高于常规频谱仪 `-145 ~ -165 dBm/Hz` 约 `32–52 dB`）；直耦直流偏置 `V(OUT_10M) = +20.9 mV`（`I_load = +0.42 mA`、`P_50Ω = 0.009 mW`）。
116: - **输入等效噪声（带真实负载不变）**：`OUT_100K` `1 Hz = 2.001` / `10 Hz = 1.316` / `100 kHz = 1.218 nV/√Hz`；`OUT_1M` `1 Hz = 2.002` / `10 Hz = 1.316` / `100 kHz = 1.218 nV/√Hz`；`OUT_10M` `1 Hz = 4.492` / `10 Hz = 1.417` / `100 kHz–1 MHz = 1.219` / `10 MHz = 1.234 nV/√Hz`。
``````


---

## 步骤 37 — Gemini  <sub>2026-12-20T17:24:20Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm noting that this report refers back to an earlier study on cascode headroom and Vds sensitivity, and to a VSUM 1/f crosstalk issue where the OPA843 base current noise feeds into VSUM. The v13 revision added U_BUF to isolate B3, but B1 and B2 still share VSUM, and I'm now looking at the input current noise of the OPA1611 buffer.

Now I'm checking whether the VSUM noise from the three OPA1611 input currents matters at low frequency. With roughly 380 Ω of source impedance at VSUM, the contribution comes out to only around 0.1 nV at the output, so it's negligible in this revision.

The cascode headroom picture has changed since the earlier v6 fix. With VG at 0.535 V, the JFE2140 and JF1 Vds sit around 1.37 V and 1.35 V, and a ±1 V spread in J309 Vto would push both close to Vds,sat. That is the same punch-through mechanism they called the root cause of the 10 MHz peaking. So the v10 changes to Rd and VG seem to have given back the v6 headroom margin, leaving robustness to hand-sorting and the jumper. I want to check the M2 corner and the mismatch results next.

I'm planning to run the v13 netlist with the J309 Vto extremes and a JFE2140 Vto of -1.5 V, since the as-built wide-spread case was never part of the v13 signoff. I'll start with a nominal baseline to sanity-check the 10 MHz gain and bandwidth before testing the datasheet extremes.

I'm setting up a set of extreme-corner simulations: MMBFJ309 at its datasheet limits (Vgs(off) −1.0 V with 12 mA, and −4.0 V with 30 mA), then JFE2140 at Vto −1.5 V, and finally the combined worst case with JFE2140 at −1.5 V and J309 at −1.0 V.

I'm going to run a set of measurements on the v13 netlist: the operating-point Vds values, the AC gain at OUT_10M from 1 kHz up to 10 MHz including the peaking, and possibly a Tian phase-margin check. I'm weighing whether to import their existing run functions or write a small script of my own, and I'm also planning a ground-impedance test that adds a little series inductance in the return paths to see whether the shared common ground matters.

I'm now working through how the input ground (the V2 return, the bias resistor, and the feedback ground of R1) relates to the output ground at the 10 MHz load, and whether the load return current shares a path with the input reference.

I'm working out how a load current through a shared ground impedance would feed back into the front-end input. With the load current set by the output voltage across the 100 Ω load, the voltage drop across the shared return inductance would appear in series with the feedback path and act as an extra global loop error term.

Working the shared-ground loop through: the 39 V(GFE) term times the 21 output stage scales to roughly 810 × V(GFE), so a 1 nH return inductance gives a loop gain near 0.5 at 10 MHz. That is large enough to matter, and because the inductive term adds a 90° phase shift, it would shape the peaking and could push the loop toward instability by 20 to 40 MHz. Even a milliohm of shared resistance is worth checking against this.

I'm noting that the shared-ground loop gain grows with frequency, so even a 1 mΩ resistive shared return adds a small but real gain error. SPICE's ideal node 0 hides this, so I'm considering a sensitivity run to show it. I also want to check the PSRR calculation using the frequency-dependent gain, since the OUT_100K numbers at 10 MHz look like they need correcting.

I'm listing a few remaining checks for the temperature corner: the JFET threshold tempco, the beta drop with heat, and how gate leakage roughly doubles every 10 °C at 60 °C.

I'm checking the temperature effects next, but the hot-corner case is mostly moot since the BCM847 and OPA models don't carry temperature dependence. Gate leakage at 60 °C stays negligible, so I'm skipping most of that. I'm also confirming the OUT1 DC offset with the JFE2140 shift is only about 160 mV and that the cascode gate decoupling on C24 is adequate.

I'm checking the input coupling and the low-frequency corner, and the 0.16 Hz high-pass from the film caps and 220k bias is fine, since the post stages set the real limit near 3.4 Hz. I'm also looking at the 50 Ω source assumption for the 10 MHz bandwidth and the OPA1611 buffer's slew rate in front of the OPA843, which both look adequate. I want to confirm the 10 MHz output noise figure, around 508.6 nV/√Hz, against the OPA843 path next.

I'm now checking the noise floor at the 10 MHz output: 1.278 nV/√Hz times the gain of 415 gives about 530 nV/√Hz into 50 Ω, roughly −112.5 dBm/Hz. That leaves plenty of margin over a typical spectrum analyzer's floor, though the extra gain isn't strictly needed. I'm also checking the 1.47 Vpk maximum output into 50 Ω against the dynamic range at OUT_100K.

I'm checking the 50 Hz hum pickup, which works out to about 3.2 mV at the output, and confirming the noise contribution from Rbias. I'm also checking whether the KiCad files match the simulation, since the hardware sits in a different folder from the LNA_Test netlist.

I'm thinking about whether to export the KiCad netlist to compare the hardware against the simulation, since the hardware sits in a separate folder. It's optional, but a quick export would show whether the schematic and the sim have drifted apart. I'll run it alongside the experiments and check the signoff script's main guard and bias file usage before writing my own script.

I'm setting up the experiment script by converting the netlist's relative library and loadbias paths to absolute ones, keeping the loadbias as an initial guess, and stripping the old analysis cards. Then I'll add the scope loads, and build variants that swap in the different JFET and MMBFJ309 models.

I'm planning the analysis steps next: an operating-point check for the drain-source voltage, AC sweeps of the OUT_10M gain from 1 kHz to 10 MHz, and a Tian loop calculation reusing their formula. I'll also set up a ground experiment that moves the R1, R23 and load returns onto the GFE node with a series inductance, and I want to look at how the JFET subcircuit definitions are written in the v13 script before copying their format.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "EndLine": 99,
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\tests\\signoff_v13\\run_signoff_v13.py",
  "StartLine": 1
}
``````

</details>
<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "Get-Content Simulation\\No_Virtual_GND\\tests\\signoff_v13\\run_signoff_v13.py -Tail 8; python --version; Get-Content Simulation\\No_Virtual_GND\\pm6_pm5_bias_named.txt -TotalCount 15",
  "WaitMsBeforeAsync": 5000,
  "toolSummary": "Inspect script tail and bias file"
}
``````

</details>

---

## 步骤 38 — 工具输出  <sub>2026-12-20T17:25:15Z</sub>

``````
Created At: 2026-12-20T12:25:15-05:00
Completed At: 2026-12-20T12:25:15-05:00
Showing lines 1-99 of 755
1: """Self-contained v13 full signoff regression directly consuming New_3Branch_100k_1M_10M.cir (v13).
2: 
3: Verifies all 5 P0 upgrades + 2 P1 polish upgrades (R_in_u1/u15=1K+10nF,
4: R_in_b1/b2/b2b=680R, R_in_b3=220R+BAV99, active in-loop Cf_B1/B2a/B2b,
5: symmetric 4-rail ±6V_FE & ±5V_POST damped ferrite-bead decoupling)
6: plus full v12 baseline regression, 7-loop Tian stability, M1 mismatch PSRR,
7: OOB switching ripple rejection, THD, overload protection, and unseeded startup/power-off.
8: """
9: import cmath
10: import math
11: import os
12: import re
13: import subprocess
14: import time
15: from pathlib import Path
16: 
17: THIS_DIR = Path(__file__).resolve().parent
18: NVG = THIS_DIR.parent.parent
19: SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
20: SRC_ASC = NVG / "New_3Branch_100k_1M_10M.asc"
21: BIAS_FILE = NVG / "pm6_pm5_bias_named.txt"
22: REPORT_MD = THIS_DIR / "SIGNOFF_V13_RESULTS.md"
23: 
24: TIMEOUT_S = 150
25: PSRR_FREQS = [100.0, 1e3, 10e3, 100e3, 1e6, 10e6]
26: NOISE_FREQS = [1.0, 10.0, 100.0, 1e3, 100e3, 1e6, 10e6]
27: 
28: 
29: def find_ltspice() -> str:
30:     candidates = [
31:         Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
32:         Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/ADI/LTspice/LTspice.exe",
33:     ]
34:     for p in candidates:
35:         if p.exists():
36:             return str(p)
37:     raise FileNotFoundError("LTspice.exe not found in standard install paths")
38: 
39: 
40: LTSPICE = find_ltspice()
41: 
42: JFEX140_DS_SUBCKT = [
43:     ".SUBCKT JFEx140_DS D G S VCH VCL",
44:     ".model DJFEx140_DS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
45:     ".model NJFEx140_DS NJF (BETA=14.24m BETATCE=-0.22 VTO=-975m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=2.6e-18 FC=0.5)",
46:     "J_J1         D G S NJFEx140_DS",
47:     "D_D1         G D   DJFEx140_DS",
48:     "X_U1         D VCH VCL ESD_OUT_JFEx140",
49:     "X_U2         G VCH VCL ESD_OUT_JFEx140",
50:     "X_U3         S VCH VCL ESD_OUT_JFEx140",
51:     ".ENDS JFEx140_DS",
52: ]
53: 
54: JFEX140_MIS_SUBCKT = [
55:     ".SUBCKT JFEx140_MIS D G S VCH VCL",
56:     ".model DJFEx140_MIS D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
57:     ".model NJFEx140_MIS NJF (BETA=14.525m BETATCE=-0.22 VTO=-973m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
58:     "J_J1         D G S NJFEx140_MIS",
59:     "D_D1         G D   DJFEx140_MIS",
60:     "X_U1         D VCH VCL ESD_OUT_JFEx140",
61:     "X_U2         G VCH VCL ESD_OUT_JFEx140",
62:     "X_U3         S VCH VCL ESD_OUT_JFEx140",
63:     ".ENDS JFEx140_MIS",
64: ]
65: 
66: JFEX140_HIPINCH_SUBCKT = [
67:     ".SUBCKT JFEx140_HIP D G S VCH VCL",
68:     ".model DJFEx140_HIP D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
69:     ".model NJFEx140_HIP NJF (BETA=8.0m BETATCE=-0.22 VTO=-1.5 VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
70:     "J_J1         D G S NJFEx140_HIP",
71:     "D_D1         G D   DJFEx140_HIP",
72:     "X_U1         D VCH VCL ESD_OUT_JFEx140",
73:     "X_U2         G VCH VCL ESD_OUT_JFEx140",
74:     "X_U3         S VCH VCL ESD_OUT_JFEx140",
75:     ".ENDS JFEx140_HIP",
76: ]
77: 
78: JFEX140_SHG_SUBCKT = [
79:     ".SUBCKT JFEx140_SHG D G S VCH VCL",
80:     ".model DJFEx140_SHG D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
81:     ".model NJFEx140_SHG NJF (BETA=55.6m BETATCE=-0.22 VTO=-600m VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
82:     "J_J1         D G S NJFEx140_SHG",
83:     "D_D1         G D   DJFEx140_SHG",
84:     "X_U1         D VCH VCL ESD_OUT_JFEx140",
85:     "X_U2         G VCH VCL ESD_OUT_JFEx140",
86:     "X_U3         S VCH VCL ESD_OUT_JFEx140",
87:     ".ENDS JFEx140_SHG",
88: ]
89: 
90: MMBFJ309_MIS_MODEL = [
91:     ".model MMBFJ309_MIS NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-1.875",
92:     "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
93:     "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
94: ]
95: 
96: MMBFJ309_HI_BATCH_MODELS = [
97:     ".model MMBFJ309_HI NJF(Beta=2.04m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-3.5",
98:     "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
99:     "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)",
``````


---

## 步骤 39 — 工具输出  <sub>2026-12-20T17:25:15Z</sub>

``````
Created At: 2026-12-20T12:25:15-05:00
Completed At: 2026-12-20T12:25:15-05:00
Command exited with code 0.

Command output:

    REPORT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT_MD} in {elapsed} s")
    cleanup_tmp()


if __name__ == "__main__":
    main()
Python 3.14.3
* Named-only DC operating point bias file for v13 (卤6.0V FE + 卤5.0V Post + 4-Rail Sym Ferrite Beads + C_u1/u15_inp)
* Kept 937/957 nodes (auto-named V(n0xx) stripped)
.nodeset V(6v_jfet)=5.860290836 V(-6v_fe_filt)=-5.993914979 V(vo1-)=3.317247217 V(vo1+)=3.317144997 V(6v_fe_filt)=5.993647052 V(u1_inp)=-1.480124781
.nodeset V(vin_int)=2.263244316e-06 V(vin)=0 V(out1)=0.0003102100843 V(vo2-)=3.317247217 V(vo2+)=3.317144997 V(u15_inp)=-1.480124781
.nodeset V(out2)=0.0003102100843 V(6v_fe)=6 V(-6v_fe)=-6 V(5v_post)=5 V(-5v_post)=-5 V(6v_fb1)=5.993672363
.nodeset V(-6v_fb1)=-5.993939222 V(5v_fb1)=4.991308395 V(5v_post_filt)=4.991273628 V(-5v_fb1)=-4.991405774 V(-5v_post_filt)=-4.991371397 V(vin_lim)=2.245539717e-23
.nodeset V(vin_pre)=2.296549206e-23 V(vin_ac)=2.263194883e-06 V(vin_rly)=2.263195913e-06 V(out1_ac)=-0.001799970261 V(vsum)=-0.001799970261 V(out2_ac)=-0.001799970261
.nodeset V(vsum_b1)=-0.001840769586 V(b1_fb)=-0.001742569663 V(b1_amp)=-0.001466061969 V(b1_cg)=-0.001742569663 V(out_100k)=-0.001466061969 V(vsum_b2)=-0.001840769586
.nodeset V(b2a_fb)=-0.001742569167 V(b2a_out)=-0.001711068291 V(b2a_cg)=-0.001742569167 V(b2b_inp)=-0.001751867617 V(b2b_fb)=-0.001653667249 V(b2b_out)=-0.001629166567
.nodeset V(b2b_cg)=-0.001653667249 V(out_1m)=-0.001629166567 V(vsum_buf)=-0.001828169795 V(buf_out)=-0.001729975996 V(b3_inp)=-0.006716598577 V(b3_fb)=-0.006394111769
.nodeset V(out_10m_amp)=0.03893173699 V(b3_cg)=-0.006394111769 V(out_10m)=0.0194658685 V(u5:n24458)=0.0004055919479 V(u5:n24659)=-0.0001301235733 V(u5:n37029)=0.01568952465
.nodeset V(u5:n37037)=-7.55273079e-05 V(u5:mid)=-0.0001339634695 V(u5:n39473)=0.01568952061 V(u5:n39884)=0.01568793989 V(u5:n39892)=-0.0001193132172 V(u5:n2392253)=5.993641052
.nodeset V(u5:n2392113)=-0.0001339634695 V(u5:n2392293)=-5.993908979 V(u5:n56849)=-0.0001339634695 V(u5:n57325)=-0.0001339634695 V(u5:n59747)=-0.0001339634695 V(u5:n59865)=-0.0001339634695
.nodeset V(u5:n25921)=-0.6937336021 V(u5:n25929)=-0.0001345140693 V(u5:n65579)=-0.0001339634695 V(u5:n65697)=-0.0001339634695 V(u5:n68774)=0.0004880346576 V(u5:n72398)=5.780288387
.nodeset V(u5:n72391)=-5.780418985 V(u5:n81574)=-0.000133977256 V(u5:n81664)=-0.0001339771763 V(u5:sw_ol_opa161x)=-0.0001339634695 V(u5:vclp)=0.0004879151728 V(u5:vimon)=0.0006415616115

``````

退出码：`0`


---

## 步骤 40 — Gemini  <sub>2026-12-20T17:25:15Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm checking the bias file, which lists nodeset values including internal U5 nodes. OUT1 sits at 0.31 mV DC, so the symmetric model shows no offset, which is fine. I'm also noting that the nodesets are only initial hints, so they may be off when the corner changes but won't change the result.

I'm planning a self-contained experiment script in scratch instead of importing the signoff module, since that module would write temp files into the repo. The baseline run checks the operating-point drain-source voltages and the AC metrics, and I'm also setting up a set of datasheet-edge corners with the BOM unchanged.

I'm working out which corner gives the largest gate-source voltage magnitude for the JFET headroom check, which comes out to a high |Vto| paired with a high beta. That points to the JFE_HIP corner with Vto at -1.5 V and Idss at 23 mA. Next I'm defining a few more datasheet-edge corners: a max-gm one for phase margin, plus combined worst cases pairing the JFE and J309 extremes.

I'm setting up a high-gm corner with the JFE paired against the J309 high-Idss extreme, to check the cascode under both limits. Then I'm adding a ground-sharing test: tying the front-end feedback ground and the 10M load return to a separate node, with that node going to ground through a small inductor at 1, 0.5, and 2 nH. I'll check the AC response for peaking, since that should show whether the shared return causes a problem.

I'm going to run a transient step on top of the AC check, since a ringing or growing response would show instability that AC peaking alone might miss. I'm also weighing the physical side: the load return current runs back through the output BNC shield, so any copper shared with the front-end reference ground could couple it in, and a star-ground layout would reduce that. I'll treat the simulation as a way to see how sensitive the result is to that shared return.

I'm going to write a self-contained experiment script in scratch rather than import the signoff module, since that would drop temp files into the repo. I'm planning a baseline run with operating-point voltages, AC metrics, and a direct transient step on OUT1, and I'm also considering a few optional checks like noise and THD that I'm leaning toward skipping.

I'm building the netlist for the script now, pointing the model library and bias file at absolute paths and stripping the original analysis directives. I'm also making the source resistance an explicit 50 Ω and adding a substitution for the JFE devices.

Still writing the netlist substitutions: swapping the ground-node references for the R1, R23, and load resistors over to a separate GSH node, and adding the inductor to ground.

I'm working out the remaining sensitivity checks: a milder shared-return variant at about 0.2 nH, sweeping 0.2, 0.5, 1, and 2 nH to see where the ground coupling starts to matter. I'm also setting up a Tian check on the U5 driver by swapping the OUT1 node for a separate driver node and adding the matching source and current probe.

I'm defining the remaining sensitivity checks now: the ground-sharing variants at 0.2, 0.5, 1, and 2 nH, plus a Tian check on the U5 driver. Then I'll set up the script to run these in the background.

</details>

**工具调用（2）**：

<details><summary>工具调用：<code>update_focus</code></summary>

``````
{
  "focus": "Running targeted LTspice stress experiments"
}
``````

</details>
<details><summary>工具调用：<code>write_file</code></summary>

``````
{
  "Content": "\"\"\"Independent review experiments on v13 netlist (does NOT modify repo files).\nA) datasheet-edge corners with UNCHANGED BOM (no R39/R40 rework)\nB) shared ground impedance between front-end feedback ground and OUT_10M load return\nC) step overshoot observed at OUT1 vs OUT_10M\n\"\"\"\nimport cmath, math, re, subprocess, sys, json\nfrom pathlib import Path\n\nREPO = Path(r\"c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\")\nNVG = REPO / \"No_Virtual_GND\"\nSRC = NVG / \"New_3Branch_100k_1M_10M.cir\"\nBIAS = NVG / \"pm6_pm5_bias_named.txt\"\nMODELS = REPO / \"models\"\nLT = r\"C:\\Program Files\\ADI\\LTspice\\LTspice.exe\"\nWD = Path(__file__).resolve().parent / \"runs\"\nWD.mkdir(exist_ok=True)\n\n\ndef base_lines():\n    out = []\n    for l in SRC.read_text(encoding=\"utf-8\").splitlines():\n        if l.startswith(\".lib \"):\n            nm = Path(l.split(None, 1)[1].strip().replace(\"\\\\\", \"/\")).name\n            out.append(f\".lib {MODELS / nm}\")\n        elif l.startswith(\".loadbias\"):\n            out.append(f\".loadbias {BIAS}\")\n        elif l.startswith((\".meas\", \".ac\")) or l.strip() == \".end\":\n            continue\n        else:\n            out.append(l)\n    out += [\"Rscope_100k OUT_100K 0 1Meg\", \"Cscope_100k OUT_100K 0 115pF\",\n            \"Rscope_1m OUT_1M 0 1Meg\", \"Cscope_1m OUT_1M 0 115pF\"]\n    return out\n\n\ndef jfe_sub(name, beta, vto):\n    return [f\".SUBCKT {name} D G S VCH VCL\",\n            f\".model D_{name} D Is=1e-12 Cjo=0.1pF Rs=190k BV=10\",\n            f\".model N_{name} NJF (BETA={beta} BETATCE=-0.22 VTO={vto} VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)\",\n            f\"J_J1 D G S N_{name}\", f\"D_D1 G D D_{name}\",\n            \"X_U1 D VCH VCL ESD_OUT_JFEx140\", \"X_U2 G VCH VCL ESD_OUT_JFEx140\", \"X_U3 S VCH VCL ESD_OUT_JFEx140\",\n            f\".ENDS {name}\"]\n\n\ndef j309_model(name, beta, vto):\n    return [f\".model {name} NJF(Beta={beta} Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto={vto}\",\n            \"+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u\",\n            \"+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)\"]\n\n\n# datasheet boxes: JFE2140 IDSS 12-23mA, VGS(off) -0.9..-1.5V ; MMBFJ309 IDSS 12-30mA, VGS(off) -1..-4V\nCORNERS = {\n    \"NOM\": {},\n    \"J309_LO(-1V,12mA)\": {\"j309\": (12e-3, -1.0)},\n    \"J309_HI(-4V,30mA)\": {\"j309\": (1.875e-3, -4.0)},\n    \"JFE_HIP(-1.5V,23mA)\": {\"jfe\": (10.22e-3, -1.5)},\n    \"JFE_HIGM(-0.9V,23mA)\": {\"jfe\": (28.4e-3, -0.9)},\n    \"COMBO_HIP+J309LO\": {\"jfe\": (10.22e-3, -1.5), \"j309\": (12e-3, -1.0)},\n    \"COMBO_HIGM+J309HI\": {\"jfe\": (28.4e-3, -0.9), \"j309\": (1.875e-3, -4.0)},\n}\n\n\ndef build(corner=None, rs=50.0, v2=\"V2 VIN 0 AC 1\", tian=False, gnd_L=None, extra=None, save=None, analysis=\"\"):\n    c = CORNERS.get(corner, {}) if corner else {}\n    out = []\n    for l in base_lines():\n        nl = l\n        if nl.startswith(\"V2 VIN 0\"):\n            nl = v2\n        if rs > 0 and nl.startswith(\"R_lim_in VIN VIN_LIM\"):\n            nl = \"R_lim_in VIN_SRC VIN_LIM 2.2R\"\n        if \"jfe\" in c and re.match(r\"^X§U[2367]\\s\", nl):\n            nl = re.sub(r\"JFEx140\\s*$\", \"JFE_C\", nl)\n        if \"j309\" in c and re.match(r\"^JF[1-4]\\s\", nl):\n            nl = nl.replace(\"MMBFJ309\", \"J309_C\")\n        if tian and nl.startswith(\"X§U5 \"):\n            t = nl.split(); assert t[-2] == \"OUT1\"; t[-2] = \"U5_DRV\"; nl = \" \".join(t)\n        if gnd_L is not None:\n            if nl.startswith(\"R1 N014 0 \"): nl = \"R1 N014 GSH 10R\"\n            elif nl.startswith(\"R23 N028 0 \"): nl = \"R23 N028 GSH 10R\"\n            elif nl.startswith(\"Rload_10M OUT_10M 0 \"): nl = \"Rload_10M OUT_10M GSH 50R\"\n        out.append(nl)\n    if rs > 0: out.append(f\"Rs_ext VIN VIN_SRC {rs}\")\n    if \"jfe\" in c: out += jfe_sub(\"JFE_C\", *c[\"jfe\"])\n    if \"j309\" in c: out += j309_model(\"J309_C\", *c[\"j309\"])\n    if gnd_L is not None:\n        out += [f\"Lgsh GSH GSH1 {gnd_L}\", \"Rgsh GSH1 0 1m\"]\n    if extra: out += extra\n    if save: out.append(\".save \" + \" \".join(save))\n    out += [analysis, \".end\"]\n    return \"\\n\".join(out) + \"\\n\"\n\n\ndef parse_raw(p, mode):\n    lines = p.read_text(encoding=\"utf-8\", errors=\"replace\").splitlines()\n    nv = npt = 0; names = []; i = 0\n    while i < len(lines):\n        s = lines[i]\n        if s.startswith(\"No. Variables:\"): nv = int(s.split(\":\")[1])\n        elif s.startswith(\"No. Points:\"): npt = int(s.split(\":\")[1])\n        elif s.startswith(\"Variables:\"):\n            i += 1\n            for _ in range(nv): names.append(lines[i].split()[1].lower()); i += 1\n            continue\n        elif s.startswith(\"Values:\"): i += 1; break\n        i += 1\n    d = {n: [] for n in names}\n    cplx = mode == \"complex\"\n    for _ in range(npt):\n        t0 = lines[i].split()[1]; d[names[0]].append(float(t0.split(\",\")[0])); i += 1\n        for v in range(1, nv):\n            tok = lines[i].split()[0]\n            if cplx:\n                a, b = tok.split(\",\"); d[names[v]].append(complex(float(a), float(b)))\n            else:\n                d[names[v]].append(float(tok))\n            i += 1\n    return d\n\n\ndef run(tag, net, mode=\"complex\"):\n    cir = WD / f\"{tag}.cir\"; cir.write_text(net, encoding=\"utf-8\")\n    r = subprocess.run([LT, \"-b\", \"-ascii\", str(cir)], cwd=str(WD), capture_output=True, text=True, timeout=300)\n    raw = cir.with_suffix(\".raw\"); log = cir.with_suffix(\".log\")\n    lt = log.read_text(encoding=\"utf-8\", errors=\"replace\") if log.exists() else \"\"\n    if not raw.exists():\n        raise RuntimeError(f\"{tag}: {lt[-400:]}\")\n    return parse_raw(raw, mode), lt\n\n\ndef interp(xs, ys, x):\n    for j in range(len(xs) - 1):\n        if xs[j] <= x <= xs[j + 1]:\n            t = (math.log(x) - math.log(xs[j])) / (math.log(xs[j + 1]) - math.log(xs[j]))\n            return ys[j] + t * (ys[j + 1] - ys[j])\n    return ys[-1]\n\n\ndef ac_metrics(f, m):\n    m1k = interp(f, m, 1e3); a1k = 20 * math.log10(m1k)\n    e10 = 20 * math.log10(interp(f, m, 10e6)) - a1k\n    pk = 20 * math.log10(max(v for x, v in zip(f, m) if 100e3 <= x <= 100e6)) - a1k\n    fpk = max(((v, x) for x, v in zip(f, m) if 100e3 <= x <= 100e6))[1]\n    thr = m1k / math.sqrt(2); fhi = None\n    for j in range(len(f) - 1):\n        if f[j] >= 1e3 and m[j] >= thr > m[j + 1]:\n            t = (thr - m[j]) / (m[j + 1] - m[j]); fhi = math.exp(math.log(f[j]) + t * (math.log(f[j + 1]) - math.log(f[j]))); break\n    return {\"A1k_dB\": round(a1k, 3), \"err10M_dB\": round(e10, 2), \"peak_dB\": round(pk, 2), \"f_peak_MHz\": round(fpk / 1e6, 2),\n            \"f_hi_MHz\": round(fhi / 1e6, 2) if fhi else None}\n\n\ndef tian_u5(tag, corner):\n    sv = [\"V(OUT1)\", \"I(Vi)\"]\n    dv, _ = run(tag + \"_tV\", build(corner, rs=0, v2=\"V2 VIN 0 0\", tian=True, extra=[\"Vi U5_DRV OUT1 AC 1\", \"Ii 0 OUT1 0\"], save=sv, analysis=\".ac dec 80 100 500Meg\"))\n    di, _ = run(tag + \"_tI\", build(corner, rs=0, v2=\"V2 VIN 0 0\", tian=True, extra=[\"Vi U5_DRV OUT1 0\", \"Ii 0 OUT1 AC 1\"], save=sv, analysis=\".ac dec 80 100 500Meg\"))\n    f = dv[\"frequency\"]; mag = []; ph = []\n    for v1, i1, v2, i2 in zip(dv[\"v(out1)\"], dv[\"i(vi)\"], di[\"v(out1)\"], di[\"i(vi)\"]):\n        s = 2 * (v1 * i2 - v2 * i1) + v1 + i2; t = -s / (1 + s)\n        mag.append(20 * math.log10(abs(t))); ph.append(math.degrees(cmath.phase(t)))\n    u = [ph[0]]\n    for p in ph[1:]:\n        d = p - u[-1]\n        while d > 180: d -= 360\n        while d < -180: d += 360\n        u.append(u[-1] + d)\n    k = min(range(len(f)), key=lambda q: abs(f[q] - 1e3))\n    while u[k] >= 180: u = [p - 360 for p in u]\n    while u[k] < -180: u = [p + 360 for p in u]\n    for j in range(len(f) - 1):\n        if f[j] >= 1e3 and mag[j] >= 0 > mag[j + 1]:\n            t = -mag[j] / (mag[j + 1] - mag[j])\n            return {\"UGF_MHz\": round(math.exp(math.log(f[j]) + t * (math.log(f[j + 1]) - math.log(f[j]))) / 1e6, 2),\n                    \"PM_deg\": round(180 + u[j] + t * (u[j + 1] - u[j]), 2)}\n    return {\"UGF_MHz\": None, \"PM_deg\": None}\n\n\ndef op_metrics(tag, corner):\n    d, lt = run(tag + \"_op\", build(corner, rs=0, v2=\"V2 VIN 0 0\", analysis=\".op\"), mode=\"real\")\n    g = lambda n: d[f\"v({n.lower()})\"][0]\n    return {\"Vds_U2\": round(g(\"N011\") - g(\"N015\"), 3), \"Vds_U3\": round(g(\"N012\") - g(\"N015\"), 3),\n            \"Vds_JF1\": round(g(\"VO1-\") - g(\"N011\"), 3), \"Vgs_JF1\": round(g(\"N010\") - g(\"N011\"), 3),\n            \"VO1-\": round(g(\"VO1-\"), 3), \"OUT1_DC\": round(g(\"OUT1\"), 4)}\n\n\ndef main():\n    res = {\"corners\": {}, \"ground\": {}, \"step\": {}}\n    for cn in CORNERS:\n        tag = re.sub(r\"[^A-Za-z0-9]\", \"_\", cn)\n        r = {}\n        try:\n            r[\"op\"] = op_metrics(tag, cn)\n            d, _ = run(tag + \"_ac\", build(cn, rs=50, save=[\"V(OUT_10M)\", \"V(OUT1)\"], analysis=\".ac dec 80 10 300Meg\"))\n            r[\"ac_OUT10M\"] = ac_metrics(d[\"frequency\"], [abs(x) for x in d[\"v(out_10m)\"]])\n            r[\"ac_OUT1\"] = ac_metrics(d[\"frequency\"], [abs(x) for x in d[\"v(out1)\"]])\n            r[\"tian_U5\"] = tian_u5(tag, cn)\n        except Exception as e:\n            r[\"error\"] = str(e)[-300:]\n        res[\"corners\"][cn] = r\n        print(cn, json.dumps(r, ensure_ascii=False), flush=True)\n    for L in (\"0.2n\", \"0.5n\", \"1n\", \"2n\"):\n        try:\n            d, _ = run(f\"gnd_{L}\", build(\"NOM\", rs=50, gnd_L=L, save=[\"V(OUT_10M)\"], analysis=\".ac dec 80 10 300Meg\"))\n            res[\"ground\"][L] = ac_metrics(d[\"frequency\"], [abs(x) for x in d[\"v(out_10m)\"]])\n        except Exception as e:\n            res[\"ground\"][L] = {\"error\": str(e)[-300:]}\n        print(\"gnd\", L, res[\"ground\"][L], flush=True)\n    # transient check for the worst ground case: 100uV step, look for growing ringing\n    for L in (\"1n\", \"2n\"):\n        try:\n            d, _ = run(f\"gstep_{L}\", build(\"NOM\", rs=50, gnd_L=L, v2=\"V2 VIN 0 PULSE(0 100u 100n 1n 1n 3u 6u)\", save=[\"V(OUT_10M)\"],\n                                            analysis=\".tran 0 3u 0 0.5n\"), mode=\"real\")\n            ts, vs = d[\"time\"], d[\"v(out_10m)\"]\n            late = [v for t, v in zip(ts, vs) if 2.5e-6 <= t <= 3e-6]\n            early = [v for t, v in zip(ts, vs) if 0.3e-6 <= t <= 0.8e-6]\n            res[\"ground\"][L + \"_tran\"] = {\"pp_early_mV\": round((max(early) - min(early)) * 1e3, 3), \"pp_late_mV\": round((max(late) - min(late)) * 1e3, 3)}\n        except Exception as e:\n            res[\"ground\"][L + \"_tran\"] = {\"error\": str(e)[-300:]}\n        print(\"gstep\", L, res[\"ground\"][L + \"_tran\"], flush=True)\n    # step overshoot at OUT1 vs OUT_10M (nominal)\n    d, _ = run(\"step\", build(\"NOM\", rs=50, v2=\"V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)\", save=[\"V(OUT1)\", \"V(OUT_10M)\"], analysis=\".tran 0 1.2u 0 0.5n\"), mode=\"real\")\n    for node in (\"v(out1)\", \"v(out_10m)\"):\n        ts, vs = d[\"time\"], d[node]\n        v0 = sum(v for t, v in zip(ts, vs) if t <= 90e-9) / max(1, sum(1 for t in ts if t <= 90e-9))\n        vf = [v for t, v in zip(ts, vs) if 0.9e-6 <= t <= 1.05e-6]; vf = sum(vf) / len(vf)\n        dv = vf - v0\n        vpk = max((v - v0) * (1 if dv > 0 else -1) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)\n        res[\"step\"][node] = {\"OS_pct\": round((vpk / abs(dv) - 1) * 100, 2)}\n    print(\"step\", res[\"step\"], flush=True)\n    (Path(__file__).resolve().parent / \"review_results.json\").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding=\"utf-8\")\n\n\nif __name__ == \"__main__\":\n    main()\n",
  "Path": "C:\\Users\\GoodUser\\.gemini\\antigravity\\brain\\49cedb02-56c5-4fa1-8c2f-893263215272\\scratch\\review_exp.py"
}
``````

</details>

---

## 步骤 41 — 工具输出  <sub>2026-12-20T17:25:46Z</sub>

``````
Created At: 2026-12-20T12:25:46-05:00
Completed At: 2026-12-20T12:26:28-05:00
OK
``````


---

## 步骤 42 — 工具输出  <sub>2026-12-20T17:26:28Z</sub>

``````
Created At: 2026-12-20T12:26:28-05:00
Completed At: 2026-12-20T12:26:28-05:00
Created file.
``````


---

## 步骤 43 — Gemini  <sub>2026-12-20T17:26:28Z</sub>

**工具调用（1）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "python C:\\Users\\GoodUser\\.gemini\\antigravity\\brain\\49cedb02-56c5-4fa1-8c2f-893263215272\\scratch\\review_exp.py",
  "NotificationTimeoutSeconds": 1200,
  "WaitMsBeforeAsync": 10000,
  "toolSummary": "Run review experiments"
}
``````

</details>

---

## 步骤 44 — 工具输出  <sub>2026-12-20T17:26:33Z</sub>

``````
Created At: 2026-12-20T12:26:33-05:00
Tool is running as a background task with task id: 49cedb02-56c5-4fa1-8c2f-893263215272/task-44
Task Description: python C:\Users\GoodUser\.gemini\antigravity\brain\49cedb02-56c5-4fa1-8c2f-893263215272\scratch\review_exp.py
Task logs are available at: file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/.system_generated/tasks/task-44.log
Log output:
NOM {"op": {"Vds_U2": 1.374, "Vds_U3": 1.374, "Vds_JF1": 1.352, "Vgs_JF1": -1.433, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -1.49, "peak_dB": 0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 11.73}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -1.73, "peak_dB": -0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 11.45}, "tian_U5": {"UGF_MHz": 11.35, "PM_deg": 49.34}}

``````


---

## 步骤 45 — Gemini  <sub>2026-12-20T17:26:44Z</sub>

<details><summary>思考过程（thinking）</summary>

I've confirmed the baseline matches their numbers. OUT1 shows no peaking even with a 49° phase margin at about 11.45 MHz, which fits since the measured loop isn't a direct map to closed-loop peaking, and the composite closed-loop picks up a zero from the signal path through C2. So a 49° margin and no peaking can coexist, and I want to be careful to keep the 5.76% overshoot figure exact.

I'll check the OS figure against the step response once OUT1 settles. Meanwhile I'm going to export the Hardware/LNA_Test netlist with kicad-cli and grep for the key component values like Rd, C2, and R_in, so I need to locate kicad-cli first.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "$k = Get-ChildItem \"C:\\Program Files\\KiCad\" -Recurse -Filter kicad-cli.exe -ErrorAction SilentlyContinue | Select -First 1; $k.FullName; $out=\"C:\\Users\\GoodUser\\.gemini\\antigravity\\brain\\49cedb02-56c5-4fa1-8c2f-893263215272\\scratch\"; & $k.FullName sch export netlist --format kicadxml -o \"$out\\lna_test.xml\" \"Hardware\\LNA_Test\\LNA.kicad_sch\" 2>&1 | Select -Last 3; & $k.FullName sch export netlist --format kicadxml -o \"$out\\lna.xml\" \"Hardware\\LNA\\LNA.kicad_sch\" 2>&1 | Select -Last 3",
  "WaitMsBeforeAsync": 10000,
  "toolSummary": "Export KiCad netlists"
}
``````

</details>

---

## 步骤 46 — 工具输出  <sub>2026-12-20T17:26:52Z</sub>

``````
Created At: 2026-12-20T12:26:52-05:00
Completed At: 2026-12-20T12:26:55-05:00
Command exited with code 0.

Command output:
C:\Program Files\KiCad\10.0\bin\kicad-cli.exe
Warning: schematic has annotation errors, please use the schematic editor to fix them
Warning: schematic has annotation errors, please use the schematic editor to fix them

``````

退出码：`0`


---

## 步骤 47 — Gemini  <sub>2026-12-20T17:26:55Z</sub>

**工具调用（1）**：

<details><summary>工具调用：<code>run_command</code></summary>

``````
{
  "CommandLine": "$out=\"C:\\Users\\GoodUser\\.gemini\\antigravity\\brain\\49cedb02-56c5-4fa1-8c2f-893263215272\\scratch\"; foreach($f in \"lna_test.xml\"){ [xml]$x = Get-Content \"$out\\$f\" -Encoding UTF8; \"== $f : $($x.export.components.comp.Count) comps\"; $x.export.components.comp | % { \"{0}`t{1}`t{2}`t{3}\" -f $_.ref, $_.value, $_.libsource.part, $_.sheetpath.names } | Sort-Object | Out-String -Width 250 }",
  "WaitMsBeforeAsync": 8000,
  "toolSummary": "List KiCad components"
}
``````

</details>

---

## 步骤 48 — 工具输出  <sub>2026-12-20T17:27:00Z</sub>

``````
Created At: 2026-12-20T12:27:00-05:00
Completed At: 2026-12-20T12:27:02-05:00
Command exited with code 0.

Command output:
== lna_test.xml : 218 comps
BT1	Battery_Cell	Battery_Cell	/Power/
BT2	Battery_Cell	Battery_Cell	/Power/
BT3	Battery_Cell	Battery_Cell	/Power/
BT4	Battery_Cell	Battery_Cell	/Power/
BT5	Battery_Cell	Battery_Cell	/Power/
BT6	Battery_Cell	Battery_Cell	/Power/
C10	10uF	C	/Composite_AMP/
C11	10uF	C	/Composite_AMP/
C12	10uF	C	/Composite_AMP/
C13	10uF	C	/Composite_AMP/
C14	10uF	C	/Composite_AMP1/
C15	10uF	C	/Composite_AMP1/
C16	10uF	C	/Composite_AMP1/
C17	10uF	C	/Composite_AMP1/
C18	10uF	C	/Composite_AMP1/
C19	0pF	C	/Composite_AMP1/
C2	10nF	C	/Bias/
C20	6pF	C	/Composite_AMP1/
C21	0pF	C	/Composite_AMP1/
C22	470uF	C_Polarized_US	/Bias/
C23	10uF	C	/Bias/
C24	1uF	C	/Bias/
C25	470uF	C_Polarized_US	/Bias/
C26	1uF	C	/Bias/
C27	10uF	C	/Bias/
C28	10nF	C	/Bias/
C29	100nF	C	/Bias/
C3	10uF	C	/Composite_AMP/
C30	4.7uF	C	/Bias/
C31	10uF	C	/GainNet/
C32	100nF C0G	C	/Composite_AMP/
C34	100nF C0G	C	/Composite_AMP1/
C35	4.7uF	C	/Power/
C36	4.7uF	C	/Power/
C37	4.7uF	C	/Bias/
C38	4.7uF	C	/Power/
C39	4.7uF	C	/Power/
C4	100nF	C	/Bias/
C40	0pF	C	/GainNet/
C41	470uF	C_US	/Composite_AMP/
C42	1.5pF	C	/GainNet/
C43	470uF	C_US	/Composite_AMP1/
C44	100nF C0G	C	/Composite_AMP/
C45	100nF C0G	C	/Composite_AMP1/
C46	470uF	C_US	/GainNet/
C47	100nF C0G	C	/GainNet/
C48	120pF	C	/Sallen-Key_Filter/
C49	1200pF	C	/Sallen-Key_Filter/
C5	6pF	C	/Composite_AMP/
C50	100pF	C	/Sallen-Key_Filter/
C51	1000pF	C	/Sallen-Key_Filter/
C52	150pF	C	/Sallen-Key_Filter/
C53	1500pF	C	/Sallen-Key_Filter/
C54	22pF	C	/Sallen-Key_Filter/
C55	220F	C	/Sallen-Key_Filter/
C56	1uF	C	/relay_2-3/
C57	1uF	C	/relay_2-4/
C58	220uF	C_Polarized_US	/IN2_LowFreq/
C59	1uF	C	/relay_2-5/
C6	0pF	C	/Composite_AMP/
C60	39n	C	/IN1_HighFreq/
C61	220uF	C_Polarized_US	/IN1_HighFreq/
C62	47uF	C	/IN2_LowFreq/
C63	100nF	C	/Power/
C64	1uF	C	/Power/
C65	1uF	C	/Power/
C66	1uF	C	/GainNet/relay_2-4/
C67	1uF	C	/Power/
C68	100nF	C	/Power/
C69	10uF	C	/Power/
C7	0pF	C	/Composite_AMP/
C70	10uF	C	/Power/
C71	10uF	C	/Power/
C72	10uF	C	/Power/
C73	100nF	C	/Power/
C74	1uF	C	/Power/
C75	22uF	C	/Power/
C76	22uF	C	/Power/
C77	22uF	C	/Power/
C8	4.7uF	C	/Bias/
C9	4.7uF	C	/Bias/
D1	BAV199DW	BAV199DW	/IN2_LowFreq/
D2	BAV199DW	BAV199DW	/IN2_LowFreq/
D3	BAV199DW	BAV199DW	/Direct/
D4	BAV199DW	BAV199DW	/IN1_HighFreq/
D6	LED	LED	/Power/
J1	Conn_Coaxial	Conn_Coaxial	/IN2_LowFreq/
J2	Conn_Coaxial	Conn_Coaxial	/IN1_HighFreq/
J3	Conn_Coaxial	Conn_Coaxial	/Direct/
J4	Conn_Coaxial	Conn_Coaxial	/
J5	Conn_Coaxial	Conn_Coaxial	/
K3	G6KU-2	G6K-2	/relay_2-3/
K4	G6KU-2	G6K-2	/GainNet/relay_2-4/
K5	G6KU-2	G6K-2	/relay_2-4/
K6	G6KU-2	G6K-2	/relay_2-5/
L1	3.3uH	L	/Power/
Q1	BC847BS	BC847BS	/Composite_AMP/
Q10	MMBFJ309	NJFET	/Composite_AMP1/
Q11	BC847	BC847	/Composite_AMP1/
Q12	MMBFJ309	NJFET	/Composite_AMP1/
Q13	AO3400A	AO3400A	/Power/
Q2	BC847BS	BC847BS	/Composite_AMP1/
Q3	JFE2140D	JFE2140D	/Composite_AMP/
Q4	JFE2140D	JFE2140D	/Composite_AMP1/
Q5	AO3400A	AO3400A	/Power/
Q6	MMBFJ309	NJFET	/Composite_AMP/
Q7	BC847	BC847	/Composite_AMP/
Q8	MMBFJ309	NJFET	/Composite_AMP/
Q9	AO3400A	AO3400A	/Power/
R1	100R	R_US	/Power/
R10	2.2K L	R_US	/Composite_AMP/
R11	6.5K L	R_US	/Composite_AMP/
R12	820R MELF	R_US	/Composite_AMP/
R13	220R MELF	R_US	/Composite_AMP/
R14	820R MELF	R_US	/Composite_AMP/
R15	10R MELF	R_US	/Composite_AMP/
R16	390R MELF	R_US	/Composite_AMP/
R17	390R MELF	R_US	/Composite_AMP/
R18	390R MELF	R_US	/Composite_AMP1/
R19	220R MELF	R_US	/Composite_AMP/
R2	100R	R_US	/Power/
R20	10R MELF	R_US	/Composite_AMP/
R21	2K	R_US	/Bias/
R22	3.5K L	R_US	/Composite_AMP/
R23	7.8K L	R_US	/Composite_AMP1/
R24	2.2K L	R_US	/Composite_AMP1/
R25	6.5K L	R_US	/Composite_AMP1/
R26	3.5K L	R_US	/Composite_AMP1/
R27	10R MELF	R_US	/IN1_HighFreq/
R28	10R MELF	R_US	/Composite_AMP1/
R29	820R MELF	R_US	/Composite_AMP1/
R3	7K L	R_US	/Bias/
R30	220R MELF	R_US	/Composite_AMP1/
R31	820R MELF	R_US	/Composite_AMP1/
R32	10R MELF	R_US	/Composite_AMP1/
R33	390R MELF	R_US	/Composite_AMP1/
R34	2.5K	R_US	/IN2_LowFreq/
R35	10Meg THT	R_US	/IN1_HighFreq/
R36	10R MELF	R_US	/Bias/
R37	100R	R_US	/Bias/
R38	10R MELF	R_US	/Bias/
R39	10R MELF	R_US	/IN2_LowFreq/
R4	3K L	R_US	/Bias/
R40	220R MELF	R_US	/Composite_AMP1/
R41	30R L	R_US	/Composite_AMP/
R42	30R L	R_US	/Composite_AMP1/
R43	470R MELF	R_US	/Composite_AMP/
R44	2.2K	R_US	/GainNet/
R45	3313J-1-102E	3313J-1-201E	/GainNet/
R46	120K	R_US	/Power/
R47	9.1K	R_US	/GainNet/
R48	3313J-1-102E	3313J-1-201E	/GainNet/
R49	3313J-1-201E	3313J-1-201E	/GainNet/
R5	100R	R_US	/Bias/
R50	220R	R_US	/GainNet/
R51	220R	R_US	/GainNet/
R52	470R MELF	R_US	/Composite_AMP1/
R53	10R	R_US	/IN1_HighFreq/
R54	1.68K	R_US	/Sallen-Key_Filter/
R55	1.68K	R_US	/Sallen-Key_Filter/
R56	1.24K	R_US	/Sallen-Key_Filter/
R57	1.24K	R_US	/Sallen-Key_Filter/
R58	4.02K	R_US	/Sallen-Key_Filter/
R59	4.02K	R_US	/Sallen-Key_Filter/
R6	2K	R_US	/Bias/
R60	2.15K	R_US	/Sallen-Key_Filter/
R61	2.15K	R_US	/Sallen-Key_Filter/
R62	470R MELF	R_US	/GainNet/
R63	10R	R_US	/IN1_HighFreq/
R64	100R	R_US	/IN2_LowFreq/
R65	100R	R_US	/IN2_LowFreq/
R66	10R	R_US	/IN2_LowFreq/
R67	10R	R_US	/IN2_LowFreq/
R68	300R	R_US	/Bias/
R69	300R	R_US	/Bias/
R7	5K L	R_US	/Bias/
R70	50mR	R	/Power/
R71	50mR	R	/Power/
R72	50K 0.1%	R_US	/Power/
R73	750K	R_US	/Power/
R74	10R	R_US	/Power/
R75	5mR	R_Shunt	/Power/
R76	24.9K	R_US	/Power/
R77	1K	R_US	/Power/
R78	91K	R_US	/Power/
R79	10R	R_US	/Power/
R8	5K L	R_US	/Bias/
R80	100R	R_US	/Power/
R81	1K	R_US	/Power/
R82	0.5R	R_US	/Power/
R83	100R	R_US	/Power/
R84	100R	R_US	/Power/
R85	100R	R_US	/Power/
R9	7.8K L	R_US	/Composite_AMP/
TP1_Gain1	TestPoint	TestPoint	/GainNet/
TP1_Gain2	TestPoint	TestPoint	/GainNet/
U1	NE5532	NE5532	/Bias/
U10	116B	116B	/relay_2-3/
U11	HR73L33V	HR73L33V	/Power/
U12	116B	116B	/relay_2-4/
U13	116B	116B	/relay_2-5/
U14	HR73L50V	HR73L50V	/Power/
U15	INA226	INA226	/Power/
U16	IP2326	IP2326	/Power/
U17	HY2213-BB3A	HY2213-BB3A	/Power/
U18	LT3042xMSE	LT3042xMSE	/Power/
U19	LT3042xMSE	LT3042xMSE	/Power/
U2	OPA1612AxD	OPA1612AxD	/Composite_AMP/
U20	116B	116B	/GainNet/relay_2-4/
U21	HY2213-BB3A	HY2213-BB3A	/Power/
U22	HY2213-BB3A	HY2213-BB3A	/Power/
U23	STM32G071C8Ux_Software	STM32G071C8Ux_Software	/MCU/
U3	OPA1612AxD	OPA1612AxD	/Composite_AMP1/
U4	OPA1612AxD	OPA1612AxD	/Bias/
U5	OPA843xD	OPA843xD	/GainNet/
U7	OPA843xD	OPA843xD	/GainNet/
U8	OPA1612AxD	OPA1612AxD	/Sallen-Key_Filter/
U9	OPA1612AxD	OPA1612AxD	/Sallen-Key_Filter/


``````

退出码：`0`


---

## 步骤 49 — Gemini  <sub>2026-12-20T17:27:02Z</sub>

<details><summary>思考过程（thinking）</summary>

I'm reviewing the KiCad LNA_Test design, and it's an old architecture that doesn't match v13 at all: a 6-cell battery, an IP2326 charger, and LT3042 regulators instead of the TPS7A ones the v13 doc recommends.

I'm noting that the simulation doesn't match the actual hardware, so the sign-off doesn't correspond to any schematic. Next I'm checking the PSRR normalization at line 512, which uses the 1 kHz gain, and I'm reviewing a few other noise and parasitic points.

I'm going through the remaining review points: the 10 MHz flatness depends on parasitic guesses that should be re-extracted after layout, and I'm checking the MMBFJ309 model and the Tian nodeset. I'm also looking at loop stability with the OPA1612 GBW tolerance, whether the unpowered macro-model tests hold up, and how the 1 Vpk overload case recovers through the clamp and composite-amp saturation.

I'm checking the input coupling more closely: the S1M diode is only forward-biased during precharge, so VIN_AC should settle near its knee voltage and then decay through the 220k bias resistor over about a second.

I'm working out the precharge timing on the input: the relay can't close after a fixed 100 ms, because the coupling node still sits at a few hundred millivolts and takes several seconds to settle below about 1 mV. Closing early would step the JFET gate and drive the composite amp into saturation. A lower-value fast-charge resistor during precharge, switching to 220k afterward, would shorten that settling time.

I'm checking whether the AUDIT_V12 or P1 envelope results already cover the input-node settling after power-up, since the 100 ms relay delay looks too short against the roughly 1 second time constant from the 220k bias resistor.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>read_file</code></summary>

``````
{
  "Path": "c:\\Projects\\JEF2140_Noise_Ampilfer\\Simulation\\No_Virtual_GND\\tests\\p1_envelope_v13\\P1_ENVELOPE_V13_RESULTS.md"
}
``````

</details>

---

## 步骤 50 — 工具输出  <sub>2026-12-20T17:27:22Z</sub>

``````
Created At: 2026-12-20T12:27:22-05:00
Completed At: 2026-12-20T12:27:22-05:00
Showing lines 1-110 of 110
1: # `v13` P1 包络仿真与 BOM 选型红线报告
2: 
3: > **脚本**：[run_p1_envelope_v13.py](run_p1_envelope_v13.py)（直接读取 `v13` 主网表，**未修改**任何 `v13` 主文件或模型库）  
4: > **总耗时**：`250.6 s`（LTspice `solver=alt`，真实负载 `1 MΩ // 115 pF` & `50 Ω`）
5: 
6: ## 《P1 选型红线与最终确认表》
7: 
8: | 检查项 | 实测关键边界 | 可直接落地的选型 / PCB 红线 |
9: | :--- | :--- | :--- |
10: | **1. 输入感性引线阻尼** | 无阻尼 `1 µH`：`OUT_10M` **`+16.54 dB`**、`VIN_INT` **`+25.95 dB`**；加 `S1 (50R+220p)` / `S2 (50R+470p)`：`1 µH OUT_10M` **`+5.57 / +2.56 dB`** | **PCB 在 `VIN_LIM → GND` 预留 `0603` 串联 RC 阻尼焊盘（默认 DNP 保 `11.76 MHz / 1.295 nV/√Hz`；长鳄鱼夹测电源时贴 `50 Ω + 220/470 pF C0G`）** |
11: | **2. BP 无极性电解 ESR** | `ESR = 0.5 Ω` (`25°C` 典型)：`OUT_10M d100 = -0.005 dB`, `OS = 6.34%`；`ESR = 3.0 Ω` (`0°C`)：`Av -0.24 dB`, `OS = 8.67%`, `n100k = 1.278` | **普通 BP 音频电解全过关（如 Nichicon `UES/UMW`，`ESR ≤ 0.5 Ω @ 25°C`、`≤ 3.0 Ω @ 0°C`）**，无需高价低 ESR 特种无极性电容 |
12: | **3. 长窗过载恢复 & 极性翻转** | `+1 V / 2 ms`：`OUT_100K` `t_100mV = 8.992 s`、`t_10mV = >15 s`；`-1 V→+1 V` 极性翻转 `I_b1=10.99` / **`I_b2=11.57 mA`**（微超 `10 mA`），`\|V_id(OPA843)\| = 1.184 V` | **必须保留 `1 kΩ` 快充归零复位按键**；建议画板顺手把 `R_in_b1 / R_in_b2` 从 `470 Ω` 统一复用 **`680 Ω`**（与 `R_in_b2b` 同料号）压回 `< 10 mA` |
13: | **4. LDO 噪声红线 & `±5V_POST` 磁珠** | `M1` 失配下 `±6V_FE` 全频段允许 **`> 5,100 nV/√Hz`**；`±5V_POST` `10 MHz` 仅允许 **`96.0 / 125.2 nV/√Hz`**；加同款磁珠后 **`PSRR+ = 108.5 dB`（`+58 dB`）**、压降 `8.7 mV`、弹跳 **`26.8 mVpp`** | `±6V_FE` 普通低噪 LDO（`TPS7A49/30` 或 `TPS7A47/33`）已大幅过剩；**强烈建议 `±5V_POST` 画板同步加装同款 `BLM18PG601SN1` 阻尼磁珠 + `22 µF`** |
14: | **5. 真实 `5 Ω` 热态 ESD** | `12V/24V RUN UNPWR HOT_5R`：`I_JFE =` **`23.69 / 31.54 mA`**（超 `±20 mA`）；`PRE UNPWR` 仅 `12.83 / 14.50 mA`；`OPA161x RON=5Ω`：`B4/B5/OL` 全 `≤ 6.14 mA`（`I_U1/U15 = 4.04 mA`） | **严禁依赖 `R_iso=4.7 Ω` 硬扛关机硬插**：`G6KU-2` **必须常开硬件互锁**（上电 `≥ 100 ms` 再吸合，掉电立即断开）；板内 `OPA161x` 在真实 `5 Ω` ESD 下安全裕量充裕 |
15: 
16: ---
17: 
18: ## 一、感性引线谐振与输入 RC 阻尼（`Rs = 5 Ω`, `100 kHz – 100 MHz`）
19: 
20: | 阻尼方案 | `200 nH`: `OUT_10M` / `VIN_INT` | `500 nH`: `OUT_10M` / `VIN_INT` | `1 µH`: `OUT_10M` / `VIN_INT` | `Rs=50Ω` `f_hi` / `10M` | `en@100k/10M` (`Rs=0`) | `en@100k/10M` (`Rs=50Ω`) |
21: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
22: | `S0_None` | `+0.00dB@0.11M` / `+15.27dB` | `+2.20dB@24.55M` / `+19.75dB` | `+16.54dB@17.38M` / `+25.95dB` | `11.756M / -1.470dB` | `1.278 / 1.2954` | `1.5694 / 1.6171` |
23: | `S1_50R_220p` | `+0.16dB@7.59M` / `+2.46dB` | `+2.25dB@9.77M` / `+4.46dB` | `+5.57dB@8.91M` / `+6.50dB` | `7.314M / -4.987dB` | `1.278 / 1.3141` | `1.5695 / 2.2346` |
24: | `S2_50R_470p` | `+0.00dB@0.12M` / `+0.81dB` | `+1.07dB@7.41M` / `+1.70dB` | `+2.56dB@6.17M` / `+2.97dB` | `3.962M / -6.733dB` | `1.278 / 1.3345` | `1.5698 / 2.685` |
25: | `S3_33R_470p` | `+0.11dB@7.08M` / `+0.93dB` | `+2.03dB@7.59M` / `+2.69dB` | `+4.11dB@6.31M` / `+4.53dB` | `4.115M / -7.585dB` | `1.278 / 1.3381` | `1.5697 / 2.9087` |
26: 
27: ## 二、真实 BP 无极性电解 ESR 扫参（`Csum1/2` & `Cg_B*`）
28: 
29: | 工况 | `OUT_100K` `f_lo` / `f_hi` / `d100` | `OUT_1M` `f_lo` / `f_hi` / `d100` | `OUT_10M` `Av` / `d100` / `d10m` / `f_hi` | `100 µV` 阶跃 `OS / t_r / tail` | 噪声 `10H/100H/1k/100k/10M` |
30: | :--- | :---: | :---: | :---: | :---: | :---: |
31: | `ESR_0p05` | `3.39Hz / 102.5kHz / -0.005dB` | `5.21Hz / 0.986MHz / -0.010dB` | `52.362 / -0.005 / -1.470 / 11.754M` | `5.86% / 31.47ns / 0.0694mV` | `2.011/1.337/1.284/1.278/1.295` |
32: | `ESR_0p5` | `3.38Hz / 102.5kHz / -0.005dB` | `5.19Hz / 0.986MHz / -0.010dB` | `52.325 / -0.005 / -1.433 / 11.789M` | `6.34% / 31.26ns / 0.0019mV` | `2.012/1.337/1.284/1.278/1.295` |
33: | `ESR_1p5` | `3.34Hz / 102.6kHz / -0.004dB` | `5.14Hz / 1.008MHz / -0.009dB` | `52.242 / -0.005 / -1.351 / 11.866M` | `7.33% / 30.85ns / 0.0019mV` | `2.012/1.337/1.284/1.278/1.295` |
34: | `ESR_3p0` | `3.29Hz / 102.9kHz / -0.004dB` | `5.06Hz / 1.057MHz / -0.009dB` | `52.121 / -0.005 / -1.229 / 11.976M` | `8.67% / 30.34ns / 0.0167mV` | `2.014/1.337/1.284/1.278/1.295` |
35: | `ESR_Hybrid` | `3.34Hz / 102.6kHz / -0.004dB` | `5.14Hz / 1.008MHz / -0.009dB` | `52.349 / -0.005 / -1.457 / 11.767M` | `6.05% / 31.39ns / 0.0072mV` | `2.011/1.337/1.284/1.278/1.295` |
36: 
37: ## 三、`v13` 长窗过载恢复（`±1 V / 2 ms`, `0–15 s`）与 `Csum` 极性翻转压力
38: 
39: ### 3A. 长窗恢复（相对脉冲前基线）
40: 
41: | 脉冲 / 节点 | `t_desat` (s) | `t_100mV` (s) | `t_10mV` (s) | `1 s` (V) | `3 s` (V) | `5 s` (V) | `10 s` (V) | `15 s` (V) |
42: | :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
43: | `pos_1V` / `VIN_INT` | 0.0 | 1.202 | 3.435 | -0.1239 | -0.0157 | -0.0020 | -0.0000 | -0.0000 |
44: | `pos_1V` / `OUT1` | 0.931 | 4.78 | 7.015 | -4.9561 | -0.6297 | -0.0801 | -0.0005 | -0.0000 |
45: | `pos_1V` / `OUT_100K` | 3.33 | 8.992 | >15 | +4.7869 | +4.7938 | +0.5397 | +0.0776 | +0.0247 |
46: | `pos_1V` / `OUT_1M` | 1.048 | >15 | >15 | +4.6962 | +1.6758 | +1.2109 | +0.4050 | +0.1317 |
47: | `pos_1V` / `OUT_10M` | 0.151 | 12.871 | >15 | -0.2295 | +0.3366 | +0.3179 | +0.1969 | +0.0620 |
48: | `neg_1V` / `VIN_INT` | 0.0 | 1.202 | 3.436 | +0.1239 | +0.0157 | +0.0020 | +0.0000 | +0.0000 |
49: | `neg_1V` / `OUT1` | 0.931 | 4.78 | 7.013 | +4.9560 | +0.6297 | +0.0801 | +0.0005 | +0.0000 |
50: | `neg_1V` / `OUT_100K` | 3.33 | 8.978 | >15 | -4.7863 | -4.7920 | -0.5386 | -0.0773 | -0.0246 |
51: | `neg_1V` / `OUT_1M` | 1.052 | >15 | >15 | -4.7090 | -1.6669 | -1.2052 | -0.4031 | -0.1311 |
52: | `neg_1V` / `OUT_10M` | 0.172 | 12.851 | >15 | +0.2384 | -0.3300 | -0.3115 | -0.1963 | -0.0618 |
53: 
54: ### 3B & 3C. `+1 V / 2 ms` 细步长峰值 & `Csum` 饱充极性翻转（`-1 V × 300 ms → +1 V`）
55: 
56: - **3B (`+1 V / 2 ms` 脉冲)**: `I(R_in_b1)=6.08 mA`, `I(R_in_b2)=5.47 mA`, `I(R_in_buf)=1.18 mA`, `I(R_in_b2b)=6.06 mA`, `I(R_in_b3)=10.49 mA`, `|V_id(OPA843)|=0.8643 V`。
57: - **3C (`t ≥ 299 ms` 翻转瞬态 / 全程峰值)**: `I_b1=10.99/10.99 mA`, `I_b2=11.57/11.57 mA`, `I_buf=3.48/3.48 mA`, `I_b2b=7.75/7.75 mA`, `I_b3=10.5/10.5 mA`, `|V_id(OPA843)|=1.1837 V`, `|OUT1_AC|_pk=8.12 V`。
58: 
59: ## 四、LDO 噪声红线反推（`M1` 失配，每轨 `< 5%` 噪声功率）与 `±5V_POST` 磁珠验证
60: 
61: ### 4A. 各轨最大允许 LDO 噪声密度 `e_LDO,max`（`nV/√Hz`，括注 `M1 PSRR dB`）
62: 
63: | 节点 / 电源轨 | `10 Hz` | `100 Hz` | `1 kHz` | `10 kHz` | `100 kHz` | `1 MHz` | `10 MHz` |
64: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
65: | `OUT_100K` / `+6V_FE` | 18142.5 (89.7) | 103396.1 (110.2) | 149250.2 (114.4) | 21675.7 (97.7) | 7941.3 (89.0) | 203616.2 (117.2) | 45306917.7 (164.0) |
66: | `OUT_100K` / `-6V_FE` | 17729.1 (89.5) | 90052.2 (109.0) | 457818.4 (124.1) | 31314.2 (100.9) | 11374.9 (92.1) | 290343.6 (120.3) | 56673532.3 (166.0) |
67: | `OUT_100K` / `+5V_POST` | 125381675.1 (166.5) | 6988626.9 (146.8) | 623615.9 (126.8) | 61812.9 (106.8) | 8575.2 (89.7) | 24759.5 (98.9) | 288095.4 (120.1) |
68: | `OUT_100K` / `-5V_POST` | 157058144.9 (168.5) | 10186156.2 (150.1) | 910856.8 (130.1) | 90286.1 (110.1) | 12524.6 (93.0) | 35972.5 (102.2) | 343721.7 (121.6) |
69: | `OUT_10M` / `+6V_FE` | 19580.4 (89.7) | 106352.7 (110.2) | 149951.1 (114.4) | 21625.1 (97.7) | 5702.1 (86.1) | 5106.8 (85.2) | 15262.6 (94.6) |
70: | `OUT_10M` / `-6V_FE` | 19134.3 (89.5) | 92627.2 (109.0) | 459968.5 (124.1) | 31241.1 (100.9) | 8167.5 (89.3) | 7281.9 (88.3) | 19091.7 (96.5) |
71: | `OUT_10M` / `+5V_POST` | 359874.8 (115.0) | 179272.0 (114.7) | 151203.7 (114.5) | 55369.2 (105.9) | 5921.6 (86.5) | 598.0 (66.6) | 96.0 (50.5) |
72: | `OUT_10M` / `-5V_POST` | 18942977.0 (149.4) | 7103370.6 (146.7) | 959647.7 (130.5) | 95125.3 (110.6) | 9497.9 (90.6) | 953.3 (70.6) | 125.2 (52.9) |
73: 
74: ### 4B. `±5V_POST` 加装同款阻尼铁氧体磁珠验证
75: 
76: - **直流压降**：`+5V_POST_FILT` 降 **`8.73 mV`**、`-5V_POST_FILT` 降 **`8.63 mV`**。
77: - **传递函数峰化与衰减**：`+5V` `pk=-0.0000 dB`（`100k/1M/10M = -9.1/-28.2/-58.0 dB`）；`-5V` `pk=-0.0000 dB`（`100k/1M/10M = -9.1/-28.1/-58.0 dB`）。
78: - **`M1` 失配 `OUT_10M` `PSRR`（`100/1k/10k/100k/1M/10M`）**：`+5V` `{100.0: 114.7, 1000.0: 114.5, 10000.0: 106.6, 100000.0: 95.5, 1000000.0: 94.7, 10000000.0: 108.5}`；`-5V` `{100.0: 146.7, 1000.0: 130.5, 10000.0: 111.3, 100000.0: 99.6, 1000000.0: 98.8, 10000000.0: 110.9}`。
79: - **`1 Vpk @ 10 kHz` 过载轨弹跳**：`+5V_POST_FILT = 26.84 mVpp`、`-5V_POST_FILT = 21.1 mVpp`。
80: 
81: ## 五、真实热态（`55 °C`）低 `RON`（`5 Ω`）硅片 ESD 极限核查
82: 
83: ### 5A. 输入端保护对比（TI 默认 `50 Ω / 0.70 V` vs 热态 `5 Ω / 0.58 V`）
84: 
85: | 工况 | `V_int` 峰 (V) | `I_S1` 峰 (A) | `I_BAV` 峰 (A) | **`I_JFE`/管 (mA)** |
86: | :--- | ---: | ---: | ---: | ---: |
87: | `12V_PRE_PWR_TI_50R` | 0.756 | 0.111 | 0.001 | **1.64** |
88: | `12V_PRE_PWR_HOT_5R` | 0.756 | 0.111 | 0.001 | **1.64** |
89: | `12V_PRE_UNPWR_TI_50R` | 0.695 | 0.109 | 0.000 | **6.12** |
90: | `12V_PRE_UNPWR_HOT_5R` | 0.626 | 0.100 | 0.000 | **12.83** |
91: | `12V_RUN_PWR_TI_50R` | 0.908 | 3.998 | 0.023 | **3.04** |
92: | `12V_RUN_PWR_HOT_5R` | 0.908 | 3.998 | 0.023 | **3.04** |
93: | `12V_RUN_UNPWR_TI_50R` | 0.826 | 3.990 | 0.012 | **14.38** |
94: | `12V_RUN_UNPWR_HOT_5R` | 0.748 | 3.979 | 0.004 | **23.69** |
95: | `24V_PRE_PWR_TI_50R` | 0.784 | 0.227 | 0.001 | **2.06** |
96: | `24V_PRE_PWR_HOT_5R` | 0.784 | 0.227 | 0.001 | **2.06** |
97: | `24V_PRE_UNPWR_TI_50R` | 0.715 | 0.224 | 0.000 | **7.36** |
98: | `24V_PRE_UNPWR_HOT_5R` | 0.645 | 0.214 | 0.000 | **14.50** |
99: | `24V_RUN_PWR_TI_50R` | 0.959 | 8.239 | 0.054 | **2.81** |
100: | `24V_RUN_PWR_HOT_5R` | 0.959 | 8.239 | 0.054 | **2.81** |
101: | `24V_RUN_UNPWR_TI_50R` | 0.907 | 8.233 | 0.035 | **18.18** |
102: | `24V_RUN_UNPWR_HOT_5R` | 0.833 | 8.225 | 0.020 | **31.54** |
103: 
104: ### 5B. `OPA161x` 内部 ESD `RON = 5 Ω` 压力测试（使用临时库副本，未改动原厂模型）
105: 
106: | 工况 | `I(R_in_b1)` | `I(R_in_b2)` | `I(R_in_buf)` | `I(R_in_b2b)` | `I(R_in_b3)` | `I(U1:IN+)` | `I(U15:IN+)` |
107: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
108: | `B4_post_drop` | 6.01 mA | 5.96 mA | 6.14 mA | 4.59 mA | 10.48 mA | 0.00 mA | 0.00 mA |
109: | `B5_FE_sym_1ms` | 4.73 mA | 4.08 mA | 0.01 mA | 4.61 mA | 10.48 mA | 4.04 mA | 4.04 mA |
110: | `OL_1Vpk_10k` | 6.07 mA | 5.44 mA | 1.18 mA | 6.10 mA | 10.48 mA | 0.04 mA | 0.04 mA |
``````


---

## 步骤 51 — Gemini  <sub>2026-12-20T17:27:22Z</sub>

<details><summary>思考过程（thinking）</summary>

The ESD scenarios turn out to be hot-plugging of 12V and 24V sources rather than real ESD events, and the "ESD model" means the internal clamp diode with its 5Ω on-resistance. So the JFE2140's gate current in the unpowered state should flow through the gate-to-VCH clamp into the unpowered rails, and its internal gate-channel junction also forward-biases, which is fine.

Now I'm checking the timing figures: the input settles in a few seconds after the 1 V pulse, so the relay delay doesn't matter much, though after a 12V connection the front end saturates for several seconds and users should wait 10–15 s. I also need to look at whether the 1N4007's forward-recovery overshoot during a 12V hot plug could push VIN_AC past 0.9 V briefly and divert some current through the BAV199 and JFET, which the surge rating appears to cover.

Checking the JFE2140 gate clamp pulse against the ±200 mA/50 ms rating; the simulation doesn't model that, so I'll treat it as probably fine for now. Contact bounce during hot-plug is something I still need to account for. Next I'm waiting on the experiment and checking the task log status in the meantime.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>manage_task</code></summary>

``````
{
  "Action": "status",
  "TaskId": "49cedb02-56c5-4fa1-8c2f-893263215272/task-44"
}
``````

</details>

---

## 步骤 52 — 工具输出  <sub>2026-12-20T17:27:34Z</sub>

``````
Created At: 2026-12-20T12:27:34-05:00
Completed At: 2026-12-20T12:27:34-05:00
Task: 49cedb02-56c5-4fa1-8c2f-893263215272/task-44
Status: RUNNING
Log: file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/.system_generated/tasks/task-44.log
Log output:
<truncated 5 lines>
, "peak_dB": 0.45, "f_peak_MHz": 8.91, "f_hi_MHz": 14.26}, "tian_U5": {"UGF_MHz": 12.54, "PM_deg": 43.91}}
COMBO_HIP+J309LO {"op": {"Vds_U2": 0.232, "Vds_U3": 0.232, "Vds_JF1": 2.184, "Vgs_JF1": -0.601, "VO1-": 3.317, "OUT1_DC": 0.0011}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -16.67, "peak_dB": -0.01, "f_peak_MHz": 0.1, "f_hi_MHz": 1.66}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -16.91, "peak_dB": -0.02, "f_peak_MHz": 0.1, "f_hi_MHz": 1.66}, "tian_U5": {"UGF_MHz": 8.48, "PM_deg": 78.62}}
COMBO_HIGM+J309HI {"op": {"Vds_U2": 2.318, "Vds_U3": 2.318, "Vds_JF1": 0.374, "Vgs_JF1": -2.411, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": 1.5, "peak_dB": 1.61, "f_peak_MHz": 9.17, "f_hi_MHz": 13.88}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": 1.27, "peak_dB": 1.41, "f_peak_MHz": 9.17, "f_hi_MHz": 13.66}, "tian_U5": {"UGF_MHz": 11.55, "PM_deg": 41.69}}
gnd 0.2n {'A1k_dB': 52.219, 'err10M_dB': -1.81, 'peak_dB': 0.0, 'f_peak_MHz': 0.1, 'f_hi_MHz': 11.71}

Last progress: 0s ago

``````


---

## 步骤 54 — 系统消息  <sub>2026-12-20T17:27:56Z</sub>

The following is a <SYSTEM_MESSAGE> not actually sent by the user. It is provided by the system as important information to pay attention to.

<SYSTEM_MESSAGE>
[Message] timestamp=2026-12-20T17:27:56Z sender=49cedb02-56c5-4fa1-8c2f-893263215272/task-44 priority=MESSAGE_PRIORITY_HIGH content=Task id "49cedb02-56c5-4fa1-8c2f-893263215272/task-44" finished with result:
Duration: 1m22s
Command exited with code 0.

Command output:
NOM {"op": {"Vds_U2": 1.374, "Vds_U3": 1.374, "Vds_JF1": 1.352, "Vgs_JF1": -1.433, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -1.49, "peak_dB": 0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 11.73}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -1.73, "peak_dB": -0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 11.45}, "tian_U5": {"UGF_MHz": 11.35, "PM_deg": 49.34}}
J309_LO(-1V,12mA) {"op": {"Vds_U2": 0.543, "Vds_U3": 0.543, "Vds_JF1": 2.184, "Vgs_JF1": -0.601, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -1.63, "peak_dB": 0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 11.6}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -1.87, "peak_dB": -0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 11.31}, "tian_U5": {"UGF_MHz": 11.39, "PM_deg": 49.87}}
J309_HI(-4V,30mA) {"op": {"Vds_U2": 2.35, "Vds_U3": 2.35, "Vds_JF1": 0.374, "Vgs_JF1": -2.411, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -1.11, "peak_dB": 0.19, "f_peak_MHz": 7.08, "f_hi_MHz": 11.51}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -1.35, "peak_dB": 0.06, "f_peak_MHz": 6.88, "f_hi_MHz": 11.31}, "tian_U5": {"UGF_MHz": 10.44, "PM_deg": 47.22}}
JFE_HIP(-1.5V,23mA) {"op": {"Vds_U2": 0.917, "Vds_U3": 0.917, "Vds_JF1": 1.352, "Vgs_JF1": -1.433, "VO1-": 3.317, "OUT1_DC": 0.0004}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -2.83, "peak_dB": 0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 10.2}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -3.07, "peak_dB": -0.0, "f_peak_MHz": 0.1, "f_hi_MHz": 9.93}, "tian_U5": {"UGF_MHz": 10.85, "PM_deg": 52.34}}
JFE_HIGM(-0.9V,23mA) {"op": {"Vds_U2": 1.342, "Vds_U3": 1.342, "Vds_JF1": 1.352, "Vgs_JF1": -1.433, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": 0.6, "peak_dB": 0.66, "f_peak_MHz": 9.17, "f_hi_MHz": 14.54}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": 0.36, "peak_dB": 0.45, "f_peak_MHz": 8.91, "f_hi_MHz": 14.26}, "tian_U5": {"UGF_MHz": 12.54, "PM_deg": 43.91}}
COMBO_HIP+J309LO {"op": {"Vds_U2": 0.232, "Vds_U3": 0.232, "Vds_JF1": 2.184, "Vgs_JF1": -0.601, "VO1-": 3.317, "OUT1_DC": 0.0011}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": -16.67, "peak_dB": -0.01, "f_peak_MHz": 0.1, "f_hi_MHz": 1.66}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": -16.91, "peak_dB": -0.02, "f_peak_MHz": 0.1, "f_hi_MHz": 1.66}, "tian_U5": {"UGF_MHz": 8.48, "PM_deg": 78.62}}
COMBO_HIGM+J309HI {"op": {"Vds_U2": 2.318, "Vds_U3": 2.318, "Vds_JF1": 0.374, "Vgs_JF1": -2.411, "VO1-": 3.317, "OUT1_DC": 0.0003}, "ac_OUT10M": {"A1k_dB": 52.362, "err10M_dB": 1.5, "peak_dB": 1.61, "f_peak_MHz": 9.17, "f_hi_MHz": 13.88}, "ac_OUT1": {"A1k_dB": 32.039, "err10M_dB": 1.27, "peak_dB": 1.41, "f_peak_MHz": 9.17, "f_hi_MHz": 13.66}, "tian_U5": {"UGF_MHz": 11.55, "PM_deg": 41.69}}
gnd 0.2n {'A1k_dB': 52.219, 'err10M_dB': -1.81, 'peak_dB': 0.0, 'f_peak_MHz': 0.1, 'f_hi_MHz': 11.71}
gnd 0.5n {'A1k_dB': 52.219, 'err10M_dB': -2.62, 'peak_dB': 0.0, 'f_peak_MHz': 0.1, 'f_hi_MHz': 10.87}
gnd 1n {'A1k_dB': 52.219, 'err10M_dB': -3.91, 'peak_dB': -0.0, 'f_peak_MHz': 0.1, 'f_hi_MHz': 7.27}
gnd 2n {'A1k_dB': 52.219, 'err10M_dB': -6.16, 'peak_dB': -0.0, 'f_peak_MHz': 0.1, 'f_hi_MHz': 4.38}
gstep 1n {'pp_early_mV': 0.267, 'pp_late_mV': 0.01}
gstep 2n {'pp_early_mV': 0.6, 'pp_late_mV': 0.008}
step {'v(out1)': {'OS_pct': 5.32}, 'v(out_10m)': {'OS_pct': 5.75}}

Log: file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/.system_generated/tasks/task-44.log
</SYSTEM_MESSAGE>


---

## 步骤 56 — 用户  <sub>2026-12-21T03:56:19Z</sub>

<USER_REQUEST>
继续
</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-12-20T22:56:19-05:00.
</ADDITIONAL_METADATA>


---

## 步骤 57 — Gemini  <sub>2026-12-21T03:56:19Z</sub>

<details><summary>思考过程（thinking）</summary>

Now I'm reviewing the J309 and JFE results: the J309_LO Vds is 0.543 against a Vdsat around 0.37, which is marginal but the AC looks fine, and J309_HI has its cascode near the edge with a phase margin of 47.

Now I'm checking the combo corners: the JFE2140 drops into triode at about 0.23 V Vds, pulling the 10 MHz error down to -16.7 dB, so the span across in-spec corners is wide. Next I'm looking at the shared ground inductance, which pushes the bandwidth down and the error to -3.9 dB at 1 nH and -6.2 dB at 2 nH, and I want to understand the small midband gain drop before I trust that result.

I'm working through the ground inductance result now: the midband gain drop of about 0.14 dB doesn't fully match my estimate from the 1 mΩ ground resistance, so I'm checking whether the feedback sign depends on how the shared segment is wired. The 1 nH case clearly shifts the 10 MHz response by several dB regardless of that sign question.

Now I'm writing up the final report in Chinese, ordered by severity. The headline small-signal numbers hold up in the nominal model, but I'm going to flag the G6KU-2 latching relay as a real problem, since it undermines the power-off protection, and I'm noting that device spread isn't covered.

Now I'm looking at the cascode bias problem: the M2/M3 corners pushed the cascode headroom from 1.72 V down to 1.37 V, so the fix is a self-tracking gate reference tied to the common-source node rather than relying on resistor rework.

Now I'm going through the remaining review points: the shared ground experiment numbers still assume ideal voltage sources with no noise, and the LDO noise isn't in the .noise analysis at all. I also need to flag the PSRR figures, since the 1 kHz normalization makes the 10 MHz values look like filter attenuation rather than real rejection, and the OPA843 macro's internal reference to node 0 gives it unrealistically infinite PSRR. Those numbers shouldn't be used as a BOM basis.

Now I'm going through the THD figure, which reads 0.000000% but comes from a .four run on a compressed waveform at 10 kHz only, and the OPA843 model itself says it doesn't predict distortion, so that number means nothing and should come out of the report. Next I'm checking the noise model: the shared jfex140 library was changed from 0.2e-18 to 0.04e-18 in the first commit, so the 1.688 nV/√Hz at 10 Hz headline rests on a calibration against a typical 2.4 nV figure with no max spec, and the 1–10 Hz band is dominated by the 220k bias resistor.

Now I'm going through the remaining review points on the reliability side: the 2 nV level of the 10 Hz noise floor is a lower bound, since leakage and contact EMF aren't modeled. I'm also checking the hot-plug and unpowered behavior, where the JFE2140 clamp model and the S1M forward recovery claim don't hold up against the SPICE setup.

Now I'm going through the remaining issues: the 40.99° worst-case margin and the 37° SHG case are tighter than the nominal 49°, the OPA1612 GBW spread hasn't been swept, and the 3 pF parasitic placeholders on C5/C6 could shift the result by about 1.4 dB. That means the 10 MHz response varies from -2.83 to +1.5 dB across in-spec parts, so the precise "52.36 dB / -1.416 dB" figures need per-unit calibration before they mean anything. I'm also noting that only 0°C was simulated, with no hot corner, and the BCM847 and OPA models don't include temperature even though the sealed metal box dissipates about 1 W.

Now I'm looking at the practical side of the report: the 100 ms relay delay against an input time constant near a second means the front end could sit saturated for seconds after a hot-plug, and some of the headline figures like 70.0002 dB and 179 dB PSRR are claiming more precision than the model supports.

Now I'm working out the noise from the 220k bias resistor: its thermal noise floor comes to about 60 nV, scaled by the impedance ratio at that frequency.

Now I'm checking the Rbias noise: at 10 Hz the 220k resistor contributes about 1 nV because the capacitor's impedance is low, but at 1 Hz it climbs to roughly 9.8 nV, which matches their 10 nV figure. So the low-frequency floor is set mostly by that resistor rather than the JFET, and a larger capacitor or a different bias resistor would help. I also want to save the experiment script so the report can reference it.

</details>

**工具调用（1）**：

<details><summary>工具调用：<code>write_file</code></summary>

``````
{
  "ArtifactMetadata": {
    "RequestFeedback": false,
    "Summary": "v13 JFE2140 noise amplifier simulation feasibility review (critical): P0 latching relay G6KU-2, BOM-fixed datasheet corners collapse (0.232V Vds, 1.66MHz), sim/hardware disconnect; P1 ideal ground (1nH shared -> f_hi 7.27MHz), PSRR normalization error and macro-model infinite PSRR, meaningless THD, modified KF in shared library, unpowered model validity, thin PM; P2 recovery time, false precision.",
    "UserFacing": true
  },
  "Content": "# JFE2140 噪声放大器 `v13`：仿真可行性审查（尽量挑刺版）\n\n> 审查对象：`Simulation/No_Virtual_GND/New_3Branch_100k_1M_10M.cir`（标签 `sim-v13-signoff`）、`Simulation/models/`、signoff / P1 脚本与报告、`Hardware/LNA_Test` KiCad 工程。\n> 独立复跑：[review_exp.py](file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/scratch/review_exp.py)（没有改动仓库里的任何文件）。NOM 复现结果与报告一致：`52.362 dB / f_hi 11.73 MHz / U5 PM 49.34°`。\n\n## 总评\n\n- **名义值能复现，小信号指标在物理上说得通**：约 `1.28 nV/√Hz` 白噪、`70 dB`、`~12 MHz` 都和手算对得上。JFE2140 在 2 mA 时 en≈1.1 nV/√Hz；差分对乘 √2，两路并联再除以 √2；再叠加约 17 Ω 串联电阻，以及 Rd 带来的约 9% 噪声功率，合起来就是这个数。\n- **\"Signoff\" 的证据强度被明显高估了。** 名义模型、理想地、理想电源这几个前提下的结论比较扎实。一旦考虑器件分散、接地/布局、模型本身的适用范围、继电器实际行为，就有几处会直接让实物不达标甚至失效。\n- 结论：**架构可行，但目前还不能叫\"定版\"**。下面有 3 个 P0 必须先关掉。\n\n---\n\n## P0：会直接导致实物失效或不达标\n\n### P0-1　`G6KU-2` 是单线圈**自保持（latching）**继电器，\"掉电立即断开\"做不到\n- Omron 命名规则：`G6K-2` 是非自保持，`G6KU-2` 是单线圈自保持（靠永磁体保持，要反极性脉冲才能复位）。\n- 整条关机热插保护链（P1 报告第 5 节：\"`G6KU-2` 必须常开硬件互锁，掉电立即断开\"）都建立在继电器掉电释放这个前提上。实际情况是：电池掉电、拔电池或 MCU 复位时，继电器会**保持在吸合态**。这时再热插 12 V/24 V，正好落入报告自己算出的 `RUN_UNPWR` 工况：`I_JFE = 23.69 / 31.54 mA`。\n- 仿真里把它建成 `R_relay 0.1 Ω` 理想开关，这个问题就被完全掩盖了。\n- KiCad 里同样矛盾：K3–K6 的 value 填的是 `G6KU-2`，符号却引用 `G6K-2`。\n- 修复：改用非自保持的 `G6K-2`（走 NO 触点，线圈断电即释放）；或者给自保持继电器加储能复位电路，并为\"掉电复位\"单独做仿真验证。\n\n### P0-2　BOM 固定时，数据手册范围内的器件分散就能让前端崩溃\nSignoff 里的 `M2` / `M3` 角**都偷偷改了偏置电阻**：`M2` 把 R40 改接到 `-6V`、R39 换成 1.1k；`M3` 把 R40 换成 6.8k。也就是说，签核默认了\"按批次返工\"。我按数据手册边界、**不改 BOM** 重新跑了一遍：\n\n| 角（JFE2140: IDSS 12–23 mA, VGS(off) −0.9…−1.5 V；MMBFJ309: IDSS 12–30 mA, VGS(off) −1…−4 V） | Vds(U2) | Vds(JF1) | OUT_10M f_hi | 10 MHz 误差 | 峰化 | U5 PM |\n| :--- | ---: | ---: | ---: | ---: | ---: | ---: |\n| NOM | 1.374 | 1.352 | 11.73 MHz | −1.49 dB | 0 | 49.3° |\n| J309 低夹断（−1 V, 12 mA） | **0.543** | 2.184 | 11.60 | −1.63 | 0 | 49.9° |\n| J309 高夹断（−4 V, 30 mA） | 2.350 | **0.374** | 11.51 | −1.11 | +0.19 | 47.2° |\n| JFE 高夹断（−1.5 V, 23 mA） | 0.917 | 1.352 | 10.20 | −2.83 | 0 | 52.3° |\n| JFE 高 gm（−0.9 V, 23 mA） | 1.342 | 1.352 | 14.54 | +0.60 | +0.66 | **43.9°** |\n| **JFE 高夹断 + J309 低夹断** | **0.232（三极管区）** | 2.184 | **1.66 MHz** | **−16.7 dB** | — | 78.6° |\n| JFE 高 gm + J309 高夹断 | 2.318 | **0.374** | 13.88 | +1.50 | **+1.61** | **41.7°** |\n\n- 两颗管子各自都在规格内，组合起来就能让 JFE2140 掉进三极管区，带宽塌到 1.66 MHz。\n- `v6` 报告曾经专门把 Vds 裕量做到约 1.7 V（Rd=1.5k、VG=0.88 V）；`v10` 改成 ±6 V 后回退到约 1.37 V，**这个回退至今没有重新覆盖验证**。\n- 修复方向：\n  - 让 cascode 栅极**跟随共源节点 N015**（用固定压差偏置，例如 LED、齐纳或恒流电阻），不要用 `6V_JFET` 分压的固定 0.535 V；\n  - 或者明确写入\"MMBFJ309 / JFE2140 必须分选\"，并给出分选窗口。\n\n### P0-3　仿真和硬件完全脱节\n`kicad-cli` 导出的 `Hardware/LNA_Test` 网表还是**旧架构**，而且有 annotation errors：\n- 6 节电池 BT1–BT6；\n- 板载充电芯片 `IP2326`，恰恰是 v13 明令禁止的\"非隔离板载充电器\"；\n- `LT3042` LDO 和 `NE5532`；\n- 漏极电阻 820 Ω，而 v13 是 1.3 kΩ；\n- 用的是 Sallen-Key 滤波器，没有环内有源滤波；\n- 有两颗 OPA843。\n\nv13 的全部 signoff 结论**目前不对应任何一张原理图**。下一步同步不是\"按清单改值\"，而是重画。\n\n---\n\n## P1：仿真方法或模型让结论的可信度被高估\n\n### P1-1　理想地 / 理想电源掩盖了 10 MHz 级的全局耦合\n- OUT_10M 驱动 50 Ω 负载时，回流最大约 ±29 mA。从输入到输出 52 dB 增益，前端反馈地（R1/R23）只要和负载回流**共用 1 nH**，环路增益在 10 MHz 就能到 0.5 量级。\n- 我把 R1、R23 和 `Rload_10M` 的回流接到一段共享阻抗（L + 1 mΩ）上实测：\n\n| 共享地电感 | 0 | 0.2 nH | 0.5 nH | 1 nH | 2 nH |\n| :--- | ---: | ---: | ---: | ---: | ---: |\n| OUT_10M f_hi | 11.73 MHz | 11.71 | 10.87 | **7.27** | **4.38** |\n| 10 MHz 误差 | −1.49 dB | −1.81 | −2.62 | **−3.91** | **−6.16** |\n\n- 在我假设的这种接法下，它表现为负反馈，吃掉带宽；拓扑反过来就是正反馈，会出现峰化甚至振荡。一个过孔大约就是 0.5–1 nH。\n- 结论：**`f_hi`、10 MHz 平坦度、94–110 dB PSRR 这些数在实板上主要由布局决定，不由网表决定**。必须把\"输出回流不得经过前端参考地\"写成布局硬约束，并在布局后做寄生提取再仿。\n\n### P1-2　PSRR 数字存在方法错误，也超出了模型能力\n- `run_signoff_v13.py` 第 512–513 行用 **1 kHz 增益**做输入折算。OUT_100K 在 1 MHz、10 MHz 处的 \"117–179 dB\" 其实只是 100 kHz LPF 的衰减，应该用同频点增益 A(f) 折算。\n- OPA843 宏模型内部以节点 `0` 为参考（`G_G3 0 17`、`C_C15 0 …`），**本身就是无穷大 PSRR**；OPA161x 的 PSRR 建模也有限。\n- 所以 `±5V_POST` 的 \"108.5 / 110.8 dB @10 MHz\" 以及据此反推的 LDO 噪声红线基本没有依据。报告 P2 里自己承认了模型局限，却依然把这些数当作 BOM 依据。\n- 另外，`.noise` 里的电源是无噪理想源，**LDO 噪声根本不在噪声预算里**。\n\n### P1-3　`THD = 0.000000%` 没有意义\n- OPA843 模型头注释明确写着 \"does not predict distortion\"。\n- `.four` 跑在默认压缩波形上（没有 `plotwinsize=0`），只测了 10 kHz 一个频点，也没有覆盖高频。\n- 建议从报告里删掉，或者改成\"未评估\"。\n\n### P1-4　噪声模型和低频噪声\n- **共享模型库被改过**：首个提交里 `jfex140.lib` 是 `KF=0.2e-18`，v3 起改成了 `0.04e-18`。主网表默认引用这个版本，所以任何人直接在 GUI 里跑出来的 1/f 都偏乐观约 5×（而 0.2e-18 本身就已经比数据手册乐观）。建议恢复原厂文件，把校准值 `2.6e-18` 设为默认。\n- 校准只对齐了数据手册的**典型值**（2 mA 时 10 Hz 为 2.4 nV/√Hz）。手册没有给最大值，JFET 的 1/f 批间差异常见 2–3×。\n- **1 Hz 附近的噪声主要来自 `Rbias_ac = 220 kΩ`，不是 JFET**：它经 4.4 µF 分压后折到输入，10 Hz 约 1.0 nV/√Hz，1 Hz 约 9.8 nV/√Hz，正好对上报告里 1 Hz 的 10.0。\n- 以下低频机理 SPICE 完全不建模，所以 10 Hz 的 2.7 nV/√Hz 只能算**下限**：\n  - 输入 PET 电容的漏电和介质吸收；\n  - **继电器触点热电势**：它在直流耦合到 JFET 栅极的路径上，位于 Rbias 之后，µV 级漂移会直接进入输入；\n  - BP 电解电容的漏电噪声；\n  - S1M 的表面漏电 1/f 噪声。\n\n### P1-5　掉电 / 热插电流结论依赖不可信的模型\n- TI 宏模型没有针对电源为 0 V 的状态做过验证。\n- JFE2140 的钳位二极管被建成**带滞回的 VSWITCH**（`VON=0.7 V / VOFF=0.1 V / RON=50 Ω`），所以 `23.69 mA` 这种数字是\"模型定义值\"。\n- 限值也用混了：手册钳位电流是 ±20 mA DC，**50 ms 脉冲允许 ±200 mA**；报告拿 DC 限值去判瞬态。\n- SPICE 二极管的 `TT` 只描述反向恢复，**不建模正向恢复过冲**。报告里\"含 S1M 正向恢复滞后\"这一说法没有仿真依据；ns–µs 级边沿下，1N4007 类 PIN 管会有数伏的正向过冲。\n\n### P1-6　稳定性裕度偏薄，10 MHz 响应批间分散很大\n- 规格内高 gm 角 PM 只有 43.9°，组合角 41.7°；他们自己的 P0 最坏角是 40.99°，SHG 角 37°。\n- 没有扫的项：OPA1612 GBW 的分散（手册只给典型值）；宏模型在接近 GBW（11–34 MHz 的穿越区）时的相位精度；C5/C6 这两个 3 pF 寄生占位（报告自己说影响 1.4 dB）。\n- 规格内（不含塌陷角）10 MHz 误差从 −2.83 dB 到 +1.5 dB，跨度约 4.3 dB。OUT_10M 需要逐台校准，`52.3639 dB`、`−1.416 dB` 这种精度没有意义。\n- 温度只跑了 0 °C 一个点，没有高温角。整机约 1 W 装在封闭金属壳里，温升不可忽略；而 BCM847、OPA161x、OPA843 模型本来就不带温度特性。\n\n---\n\n## P2：易用性和\"虚假精度\"\n\n- **过载恢复要 9–15 s**（OUT_100K 从 1 V/2 ms 恢复到 `t_10mV` 超过 15 s）。另外，输入节点时间常数约 1 s（`VIN_INT` 的 `t_10mV` = 3.4 s），而继电器\"≥100 ms 后吸合\"：接入 DUT 后吸合时栅极上还残留数百 mV，前端会饱和好几秒。吸合延时应改成按 VIN_AC 电平判定，或者加快充放电通路。\n- 低端截止 3.39 / 5.21 Hz：无法做 LDO / 基准常用的 0.1–10 Hz 测量，10 Hz 处响应也不平。\n- 增益由 `R1 = 10 Ω` 决定：走线或过孔的几 mΩ 就是 0.1% 增益误差。`70.0002 dB`、`0.000e+00 dB`、`PSRR 179 dB` 这类数字建议统一按有效位数报告。\n- **噪声效率**：4 颗 JFET 共约 8 mA 电流，效果约等于\"单管 2 mA + 约 17 Ω 串联电阻\"；保护和门极电阻吃掉了约 17% 的噪声功率，Rd 约 9%。如果目标是更低的底噪，把单端 JFE2140 并联、提高 Id，可以做到 0.7–0.9 nV/√Hz 量级。这是设计取舍，不算硬伤。\n\n### 核查后不成立的疑点\n- PM 49° 与阶跃过冲 5.76% 并不矛盾：我在 OUT1 直接测得 OS = 5.32%，和 OUT_10M 一致。复合环路里 C2 / C55 引入的零点让闭环没有出现峰化。\n\n---\n\n## 建议的收口顺序\n1. 换成非自保持继电器，或补上储能复位电路，并重做掉电热插仿真。\n2. cascode 偏置改成跟随式，然后按**数据手册全盒**（不改 BOM）重跑角点，至少覆盖上表 7 个角加高温角。\n3. 修正 PSRR 折算方法；从 signoff 中删掉 THD 和 PSRR 的\"绝对值\"，只保留趋势比较。\n4. 恢复原厂 `jfex140.lib`，默认使用 `KF=2.6e-18`；10 Hz 指标标注为\"不含热电势和电容漏电的下限\"。\n5. 先画原理图和 4 层板；布局后做地 / 电源寄生提取（至少加入共享回流 L、LDO 输出阻抗和噪声）再签核。\n",
  "Path": "C:\\Users\\GoodUser\\.gemini\\antigravity\\brain\\49cedb02-56c5-4fa1-8c2f-893263215272\\v13_simulation_review.md"
}
``````

</details>

---

## 步骤 58 — 工具输出  <sub>2026-12-21T03:57:54Z</sub>

``````
Created At: 2026-12-20T22:57:54-05:00
Completed At: 2026-12-20T22:57:54-05:00
Created file.
``````


---

## 步骤 59 — Gemini  <sub>2026-12-21T03:57:54Z</sub>

结论：架构可行，名义指标也站得住，但还不能算"定版"。我重跑了名义工况，结果和报告一致（52.362 dB、f_hi 11.73 MHz、U5 PM 49.34°）。白噪约 1.28 nV/√Hz 和手算对得上。问题在于 signoff 只证明了"名义器件 + 理想地 + 理想电源"这一种情况。完整审查报告在 [v13_simulation_review.md](file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/v13_simulation_review.md)，下面是最要紧的几条。

**必须先解决的三个问题**
1. **`G6KU-2` 是自保持继电器**：掉电后它停在原来的状态，"掉电立即断开"做不到。可整条关机热插保护都靠这一点，仿真里只用一个 0.1 Ω 理想开关代替，问题被盖住了。KiCad 里也对不上：value 写 G6KU-2，符号用的却是 G6K-2。
2. **BOM 不改时，规格内的器件组合就能让前端失效**：现有的 M2/M3 角其实都改了 R39/R40。我保持 BOM 不变，按数据手册的极限组合重跑：
   - JFE2140 高夹断 + MMBFJ309 低夹断：Vds(U2) 只有 0.23 V，管子进了三极管区，OUT_10M 带宽掉到 1.66 MHz，10 MHz 处差 −16.7 dB。
   - 高 gm 组合：PM 只剩 41.7°，峰化 +1.6 dB。
   - v6 曾把 Vds 裕量做到约 1.7 V，v10 退回约 1.37 V 之后没有再验证过。
3. **仿真和硬件对不上**：`Hardware/LNA_Test` 还是旧架构。里面有 6 节电池、v13 明确禁止的板载充电芯片 IP2326、LT3042、NE5532、820 Ω 漏极电阻，还有 annotation 错误。v13 的签核结果目前不对应任何一张原理图。

**会让结论显得比实际更可靠的地方**
- **理想地**：我让前端反馈地和 50 Ω 负载回流共用一小段电感。1 nH 时 f_hi 从 11.73 降到 7.27 MHz，2 nH 时降到 4.38 MHz。这意味着 10 MHz 性能实际取决于布局。
- **PSRR**：
  - 脚本第 512–513 行用 1 kHz 的增益去折算所有频点。OUT_100K 那些 164–179 dB 其实只是低通滤波的衰减。
  - OPA843 模型内部以理想地为参考，PSRR 本来就是无穷大。
  - 噪声仿真里电源是无噪声的理想源，完全没有算 LDO 噪声。
- **THD = 0.000000% 没有意义**：OPA843 模型自己注明不预测失真，测试也只跑了 10 kHz 一个频点。
- **共享模型库被改过**：`jfex140.lib` 的 KF 从首次提交时的 0.2e-18 改成了 0.04e-18，默认跑出来的 1/f 噪声偏乐观。
- **低频噪声**：1 Hz 处的噪声主要来自 Rbias 220 kΩ，不是 JFET。10 Hz 的 2.7 nV/√Hz 只能算下限，因为继电器触点热电势、输入电容漏电等都没有建模。
- **掉电电流不可信**：这些数字建立在带滞回的开关模型上，又拿直流限值去判瞬态（手册允许 50 ms 脉冲 ±200 mA）。SPICE 也不模拟 S1M 的正向恢复过冲。
- **稳定裕度偏薄**：规格内 PM 只有 42–44°，10 MHz 响应在不同批次间相差约 4.3 dB，需要逐台校准。温度只仿了 0 °C 一个点。

**次要问题**：过载后恢复要 9–15 s；继电器 100 ms 就吸合，而输入端时间常数约 1 s，接上被测件后前端会饱和好几秒；0.1–10 Hz 的噪声测不了；报告里不少数字给到了没有意义的精度。

另外核查了一个疑点，不成立：PM 49° 对应 5.76% 过冲并不矛盾，我在 OUT1 直接测得 5.32%。

我的复跑脚本是 [review_exp.py](file:///C:/Users/GoodUser/.gemini/antigravity/brain/49cedb02-56c5-4fa1-8c2f-893263215272/scratch/review_exp.py)，仓库里的文件一个都没动。建议先处理继电器和 cascode 偏置，这两处改完需要重跑角点仿真；然后再画原理图和 PCB，布局后带上地和电源的寄生参数重新签核。

<details><summary>思考过程（thinking）</summary>

I've wrapped up the analysis, so the next step is a concise summary listing the top items along with the link.

</details>

---
