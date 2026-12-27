---
name: lna-pcb-layout
description: Precision ultra-low-noise analog & wideband (800MHz) PCB layout skill for KiCad (JFE2140 LNA v13). Enforces strict anti-autorouter rules, deterministic script-based placement, plane keepouts, and physics audits.
---

# Ultra-Low-Noise & Wideband LNA PCB Layout Skill

## 0. Hard Prohibitions (NEVER VIOLATE)
1. **NO AUTOROUTER**: Never invoke Freerouting, TopoR, or any general autorouter on analog, RF, power, or relay-coil nets.
2. **NO BLIND ROUTING**: Never generate traces before Floorplan, Stackup, Placement, and Keepout Zones are explicitly approved by the user.
3. **NO SPLIT ANALOG GND**: Never split the main `GND` plane into isolated islands under analog signal paths. Use **physical zoning + current-return steering** on a solid L2 `GND` plane instead.

## 1. Mandatory 4-Layer Stackup
- **L1 (F.Cu)**: Critical analog/RF signals, component placement, local Kelvin connections.
- **L2 (In1.Cu)**: Unbroken solid `GND` reference plane (with targeted cutouts ONLY under high-Z/wideband sensitive nodes).
- **L3 (In2.Cu)**: Power rail routing (`6V_JFET`, `6V_FE_FILT`, `-6V_FE_FILT`, `5V_POST_FILT`, `-5V_POST_FILT`, `+3V3`) + secondary `GND` fill.
- **L4 (B.Cu)**: Slow control signals (`K1/K2/K3_COIL_P/N`, `CMP_IN`, `BAT_ADC`, `SWD`), relay drivers (`U602-U604`), bottom decoupling if needed.

## 2. Circuit-Specific Zoning & Placement Rules (LNA v13)
Enforce linear left-to-right signal flow and strict domain isolation:
- **Zone A — Input Protection (Left Edge)**: `J101` (`VIN_AC_SMA`), `J102` (`VIN_DIR_SMA`), `C102/C103`, `D101-D104`, `K101-K103`, `R101-R110`.
  - Orient `K101/K102/K103` (`G6KU-2F-Y`) so coil pins (`A1/A2`) face toward Zone E (MCU/Control) and contact pins (`11/12/14/21/22/24`) face the signal path.
  - Place `D103/D104` (`LBAV199LT1G`) directly in-line on `VIN_INT`/`VIN_DIRECT` with zero stub.
- **Zone B — Dual Symmetric Front-End (Center-Left, Shield-Can Ready)**: `FE_CH1` & `FE_CH2`.
  - Split `VIN_INT` symmetrically from `K102` (pins 11/21) to `R201` and `R301` (equal trace length, shortest possible).
  - **Strict Channel Cloning**: Layout `FE_CH1` (`Q201-Q204`, `U201`, `R201-R212`, `C201-C212`) first, then clone/mirror exact relative coordinates to `FE_CH2` (`Q301-Q304`, `U301`, `R301-R312`, `C301-C312`).
  - **Thermal Symmetry**: Keep `Q201/Q301` (`JFE2140D`), `Q202/Q203` (`MMBFJ309`), `R204/R205` (`1.3K 0.1% MELF`), and `Q204/Q304` (`BC847C`, SOT-23) tightly grouped and equidistant from heat sources (`U501-U504`).
  - **Zero-Parasitic Nodes**: Place `C202/C302` (`3.9pF C0G`) spanning directly between `U201/U301` pin 1 and pin 2. Keep `VO_M` and `VO_P` traces ultra-short (<4 mm) and length/geometry-matched.
  - **Stability Critical Return**: Place `C206/C306` (`10nF C0G`) directly between `U201/U301` pin 5 and pin 4 (`-6V_FE_FILT`) with a direct local return (do not route via distant power plane). Place `C213/C313` (`47pF C0G`) tight across `U201/U301` pin 7–pin 6 and `R213/R313` (`1K`) right at `U201/U301` pin 6 (`BC847` tail-servo local HF feedback, `PM ≥ 80°` across BJT corners).
- **Zone C — Summing & 3-Branch Post-Stage (Center-Right to Right Edge)**:
  - Keep `VSUM` (`R401/R402/R403/R404/R408/R415/R420`) as a compact star node.
  - **Branch 1 (`U401A/B` 3rd-Order Butterworth `OUT_100K`, v15)**:
    - Place `R422/R423` (`1.43K 1% 0402`), `C430` (`2.2nF C0G 0402`), and `C431` (`560pF C0G 0402`) tight to `U401` pins 5–7 (short loop across `C430`, direct via to L2 `GND` on `C431`).
    - Place `R407` (`160R 0603`) and `C410` (`1nF C0G 0402`) directly at `J401` (`OUT_100K`) edge to isolate cable capacitance and block HF bypass around the Sallen-Key stage.
  - **800 MHz Danger Zone (`U404` OPA843 + `J403` OUT_10M)**:
    - Add L2/L3 copper **Keepout (plane void)** directly under `U404` pins 2, 3, 6 and feedback pads (`R417`, `R418`, `D402`) to minimize stray capacitance (<0.5 pF).
    - Place `C427` and `C429` (`10nF 0402`) <1.5 mm from `U404` pins 7 and 4; place `C426/C428` (`100nF 1206`) immediately behind them.
    - Route `R419` (`50R 1%`) to `J403` as a short 50-ohm CPWG/microstrip.
  - **Overload Sense Tap (`R421` 330K)**: Place `R421` physically right next to `OUT_CH1` (`U201` pin 1), NOT near `U601`, so the long trace carrying `CMP_IN` to the MCU is behind 330kΩ isolation.
- **Zone D — 4-Rail Low-Noise Power (Top or Bottom Edge, Away from Zone B)**:
  - Group `J501`, `SW501`, `U501-U504` (`TPS7A4901`/`TPS7A3001`), `FB501-FB504`, `R512-R515` (`0.47R` damping), and `R511` (`15R` -> `6V_JFET`).
  - Place `U501-U504` feedback resistors (`R501-R508`) and `NR/SS` caps (`C505/C509/C513/C517`) tight to pins 2 & 6. Stitch thermal vias on `PAD_9` to L2 `GND`.
- **Zone E — MCU & Relay Drivers (Far Corner Away from Zone A/B)**:
  - Group `U601` (`STM32G071`), `U505` (`HR73L33V`), `U602-U604` (`116B`), `J601` (`SWD`), `SW601`, `D601`.
  - Route each relay coil pair (`K1_COIL_P/N`, `K2_COIL_P/N`, `K3_COIL_P/N`) as a **tightly coupled parallel pair on B.Cu**, hugging board perimeter, NEVER crossing under Zone A high-Z nodes, Zone B (`FE_CH1/2`), or `U404`.

## 3. Gated Execution Workflow
Execute strictly one stage at a time and wait for user sign-off before proceeding:
- **Stage 1 (Floorplan & Rules)**: Output board dimensions, 5-zone bounding boxes `(x1,y1,x2,y2)`, SMA edge coordinates, and `.kicad_dru` custom rules.
- **Stage 2 (Scripted Placement)**: Write a Python script to place all footprints deterministically (including `FE_CH1` -> `FE_CH2` clone). Export F.Fab/F.SilkS SVG for visual inspection.
- **Stage 3 (Zones & Keepouts)**: Script L2/L3 plane cutouts (`VO_M/VO_P`, `U404` pin 2/3/6, `VIN_INT` guard), power pours, and shielding-can footprint/via fences.
- **Stage 4 (Routing Plan & Hybrid Routing)**: Output a net-by-net routing specification (layer, width, max length, pairing). Leave Tier-1 critical analog/RF nets for human interactive routing in KiCad; optionally script/assist only short local fanouts and Tier-3 slow digital nets.
- **Stage 5 (Automated Physics Audit)**: Write a Python audit script on the routed `.kicad_pcb` to measure: (a) trace lengths on `VIN_INT`, `VO_M/VO_P`, `U404` pin 2; (b) confirm zero B.Cu/In2.Cu crossings of `K*_COIL_*` under Zone B; (c) confirm bypass cap distance to `U404`/`U201`/`U301`; (d) run `kicad-cli pcb drc`.
