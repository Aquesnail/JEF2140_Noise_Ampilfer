"""Live modular PCB placement & grouping for Power (5xx, 67 parts) and MCU/Digital (6xx, 16 parts).

Groups created:
  - PWR_IN_3V3  (9 parts)  : J501, SW501, U505, C501-C504, R509-R510
  - MCU_CTRL    (16 parts) : U601, U602, U603, J601, SW601, D601, R601-R603, C601-C607
  - PWR_FE_6V   (32 parts) : +6V_FE (13), 6V_JFET RC (6), -6V_FE (13)
  - PWR_POST_5V (26 parts) : +5V_POST (13), -5V_POST (13)

Uses kipy IPC API inside undoable commits. Does NOT move board outline, connectors, or FE_CH1/FE_CH2.
"""
from __future__ import annotations

from kipy import KiCad
from kipy.geometry import Angle, Vector2
from kipy.util import from_mm, to_mm
import kipy.board_types as bt


def ldo_row(
    u: str,
    c_nr: str,
    c_in: str,
    c_out: str,
    r_top: str,
    r_bot: str,
    c_ff: str,
    fb: str,
    bk: list[str],
    ox: float,
    oy: float,
    neg: bool = False,
) -> list[tuple[str, float, float, float]]:
    """Compact 13-part LDO + damped ferrite bead + 5-cap bank, power flows left -> right.

    Fits inside ~36 x 12 mm with >=0.4mm courtyard gap everywhere.
    All filter caps stand vertically so active rail pads sit on a single top bus (y = oy-0.5)
    and GND pads sit on a single bottom bus (y = oy+2.5).
    """
    # Positive rail: pad 1 active -> ang=270 puts pad 1 on TOP, pad 2 (GND) on BOTTOM.
    # Negative rail: pad 2 active -> ang=90  puts pad 2 on TOP, pad 1 (+ = GND) on BOTTOM.
    cap_ang = 90.0 if neg else 270.0
    # C_ff, R_top, R_bot sit right above/below U50x OUT/FB pins (right side of U50x at ang=180)
    return [
        # Input decoupling + NR/SS (left of U50x)
        (c_in,  ox + 0.0,  oy + 0.0, cap_ang),   # 10uF 3216 (2.15 x 4.71)
        (c_nr,  ox + 2.8,  oy + 1.2, 270.0),     # 10nF 0402 (0.97 x 1.87) near pin 6 NR/SS
        # LDO (HVSSOP-8, 6.31 x 3.65, ang=180 -> IN/EN/NR left, OUT/FB right)
        (u,     ox + 7.2,  oy + 0.0, 180.0),
        # Feedback network right beside U50x OUT/FB
        (r_top, ox + 12.6, oy - 2.2, 0.0),       # 0603 (3.01 x 1.51)
        (c_ff,  ox + 12.6, oy - 0.3, 0.0),       # 0402 (1.87 x 0.97)
        (r_bot, ox + 12.6, oy + 1.6, 0.0),       # 0603 (3.01 x 1.51)
        # Pre-bead output cap (10uF 3216 vertical) + Ferrite bead (0603)
        (c_out, ox + 16.0, oy + 0.0, cap_ang),   # 10uF 3216 (2.15 x 4.71)
        (fb,    ox + 19.3, oy - 1.5, 0.0),       # BLM18AG601 0603 (3.01 x 1.51)
        # Post-bead 5-cap damped bank (3x 10uF tant + 100nF 1206 + 10nF 0402)
        (bk[0], ox + 22.8, oy + 0.0, cap_ang),   # 10uF 3216 (2.15 x 4.71)
        (bk[1], ox + 25.6, oy + 0.0, cap_ang),   # 10uF 3216 (2.15 x 4.71)
        (bk[2], ox + 28.4, oy + 0.0, cap_ang),   # 10uF 3216 (2.15 x 4.71)
        (bk[3], ox + 31.3, oy + 0.0, 270.0),     # 100nF 1206 (2.35 x 4.65)
        (bk[4], ox + 33.7, oy + 0.0, 270.0),     # 10nF 0402 (0.97 x 1.87)
    ]


def build_groups() -> dict[str, list[tuple[str, float, float, float]]]:
    # Group 1: PWR_IN_3V3 (9 parts) at x ~ 202..230, y ~ 62..80
    # J501 (10.95x6.80, origin at pin 1) & SW501 (9.55x5.26, origin at pin 1)
    gx1, gy1 = 203.0, 66.0
    pwr_in_3v3 = [
        ("J501",  gx1 + 0.0,  gy1 + 0.0,  0.0),    # BAT_2S+2S
        ("SW501", gx1 + 13.0, gy1 + 0.0,  0.0),    # PWR_DPDT
        ("C501",  gx1 + 2.0,  gy1 + 10.5, 270.0),  # 10uF +2S_SW IN
        ("U505",  gx1 + 7.2,  gy1 + 10.5, 0.0),    # HR73L33V SOT-89
        ("C502",  gx1 + 12.2, gy1 + 10.5, 270.0),  # 10uF +3V3 OUT
        ("C503",  gx1 + 15.2, gy1 + 10.5, 270.0),  # 100nF +3V3 OUT
        # BAT_ADC divider right below SW501
        ("R509",  gx1 + 20.5, gy1 + 8.5,  0.0),    # 1M
        ("R510",  gx1 + 20.5, gy1 + 10.8, 0.0),    # 470K
        ("C504",  gx1 + 20.5, gy1 + 13.4, 0.0),    # 100nF 1206
    ]

    # Group 2: MCU_CTRL (16 parts) at x ~ 202..235, y ~ 88..118
    # U601 (8.00x8.45, centered): pins 35/36 SWDIO/SWCLK TOP, 1..12 BOTTOM, 13..15 RIGHT
    mx, my = 212.0, 99.0
    mcu_ctrl = [
        ("U601",  mx,        my,        0.0),     # STM32G071C8Ux UFQFPN-48
        # SWD header above SWDIO/SWCLK (pins 35/36 at top-left)
        ("J601",  mx - 4.5,  my - 7.5,  270.0),   # 1x04 horizontal (wait: check span!)
        # Mode button right of U601 / upper-right
        ("SW601", mx + 7.5,  my - 11.5, 0.0),     # MODE_BTN 9.55x7.55 (origin pin 1)
        ("R602",  mx + 10.5, my - 3.5,  0.0),     # 100K pull-up
        # Bottom row under U601 (LED_STAT left, +3V3 decoupling center, NRST right)
        ("R603",  mx - 5.5,  my + 6.5,  0.0),     # 1K LED
        ("D601",  mx - 5.5,  my + 8.8,  0.0),     # GREEN LED
        ("C602",  mx - 1.0,  my + 6.2,  0.0),     # 10nF +3V3 near pins 4..7
        ("C601",  mx - 1.0,  my + 8.6,  0.0),     # 100nF 1206 +3V3
        ("R601",  mx + 3.8,  my + 6.5,  0.0),     # 10K NRST
        ("C603",  mx + 4.3,  my + 8.9,  0.0),     # 100nF 1206 NRST
        # 2x 116B H-bridge relay drivers on right of U601 (ang=180: inputs left, coil out right)
        ("U602",  mx + 10.0, my + 1.5,  180.0),   # 116B for K101
        ("C606",  mx + 15.0, my + 0.5,  0.0),     # 100nF 1206 +3V3
        ("C604",  mx + 15.0, my + 3.4,  0.0),     # 10uF 3216 +3V3
        ("U603",  mx + 10.0, my + 7.5,  180.0),   # 116B for K102
        ("C607",  mx + 15.0, my + 6.8,  0.0),     # 100nF 1206 +3V3
        ("C605",  mx + 15.0, my + 9.7,  0.0),     # 10uF 3216 +3V3
    ]

    # Group 3: PWR_FE_6V (32 parts) at x ~ 160..197, y ~ 120..150
    # Row 1: +6V_FE -> +6V_FE_FILT
    # Row 2: 6V_JFET RC decoupling (aligned right beneath +6V_FE_FILT output!)
    # Row 3: -6V_FE -> -6V_FE_FILT
    px3, py3 = 162.0, 123.0
    pwr_fe_6v = (
        ldo_row("U501", "C505", "C506", "C507", "R501", "R502", "C508", "FB501",
                ["C521", "C522", "C523", "C524", "C525"], px3, py3, neg=False)
        + [
            # 6V_JFET RC filter (6 parts) tucked cleanly under FB501..C525
            ("R511", px3 + 19.3, py3 + 6.6, 0.0),     # 15R 0603
            ("C561", px3 + 22.8, py3 + 6.6, 270.0),   # 10uF 3216
            ("C562", px3 + 25.6, py3 + 6.6, 270.0),   # 10uF 3216
            ("C563", px3 + 28.4, py3 + 6.6, 270.0),   # 10uF 3216
            ("C564", px3 + 31.3, py3 + 6.6, 270.0),   # 100nF 1206
            ("C565", px3 + 33.7, py3 + 6.6, 270.0),   # 10nF 0402
        ]
        + ldo_row("U502", "C509", "C510", "C511", "R503", "R504", "C512", "FB502",
                  ["C531", "C532", "C533", "C534", "C535"], px3, py3 + 13.8, neg=True)
    )

    # Group 4: PWR_POST_5V (26 parts) at x ~ 160..197, y ~ 152..172
    px4, py4 = 162.0, 152.0
    pwr_post_5v = (
        ldo_row("U503", "C513", "C514", "C515", "R505", "R506", "C516", "FB503",
                ["C541", "C542", "C543", "C544", "C545"], px4, py4, neg=False)
        + ldo_row("U504", "C517", "C518", "C519", "R507", "R508", "C520", "FB504",
                  ["C551", "C552", "C553", "C554", "C555"], px4, py4 + 7.2, neg=True)
    )

    return {
        "PWR_IN_3V3": pwr_in_3v3,
        "MCU_CTRL": mcu_ctrl,
        "PWR_FE_6V": pwr_fe_6v,
        "PWR_POST_5V": pwr_post_5v,
    }


def rect_gap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    dx = max(bx1 - ax2, ax1 - bx2, 0.0)
    dy = max(by1 - ay2, ay1 - by2, 0.0)
    if dx > 0.0 or dy > 0.0:
        return (dx * dx + dy * dy) ** 0.5
    return -min(min(ax2, bx2) - max(ax1, bx1), min(ay2, by2) - max(ay1, by1))


def main() -> None:
    groups = build_groups()
    total_parts = sum(len(v) for v in groups.values())
    assert total_parts == 83, f"Expected 83 parts (67 pwr + 16 mcu), got {total_parts}"

    kc = KiCad(timeout_ms=8000)
    board = kc.get_board()
    fps = {fp.reference_field.text.value: fp for fp in board.get_footprints()}

    # 1. Move all 83 footprints in ONE undoable commit
    to_update = []
    for gname, items in groups.items():
        for ref, x, y, ang in items:
            fp = fps[ref]
            fp.position = Vector2.from_xy(from_mm(x), from_mm(y))
            fp.orientation = Angle.from_degrees(ang)
            to_update.append(fp)

    commit = board.begin_commit()
    board.update_items(to_update)
    board.push_commit(commit, "Place Power (5xx) & MCU (6xx) local modules")
    print(f"Moved {len(to_update)} footprints in undoable commit.")

    # 2. Create/replace the 4 KiCad PCB Groups (leave FE_CH1 & FE_CH2 untouched!)
    existing = list(board.get_groups())
    to_rm = [g for g in existing if g.name in groups]
    if to_rm:
        cg = board.begin_commit()
        board.remove_items(to_rm)
        board.push_commit(cg, "Replace Power & MCU groups")

    fps_fresh = {fp.reference_field.text.value: fp for fp in board.get_footprints()}
    new_grps = []
    for gname, items in groups.items():
        grp = bt.Group()
        grp._proto.name = gname
        grp.items = [fps_fresh[ref] for ref, _, _, _ in items]
        new_grps.append(grp)
    cg = board.begin_commit()
    board.create_items(new_grps)
    board.push_commit(cg, "Group Power & MCU modules")

    # 3. Verify all groups, bounding boxes, and pairwise clearances
    fps_check = {fp.reference_field.text.value: fp for fp in board.get_footprints()}
    group_boxes: dict[str, tuple[float, float, float, float]] = {}

    for gname, items in groups.items():
        boxes: dict[str, tuple[float, float, float, float]] = {}
        for ref, _, _, _ in items:
            bb = board.get_item_bounding_box(fps_check[ref], include_text=False)
            x1, y1 = to_mm(bb.pos.x), to_mm(bb.pos.y)
            boxes[ref] = (x1, y1, x1 + to_mm(bb.size.x), y1 + to_mm(bb.size.y))
        gbb = (
            min(b[0] for b in boxes.values()),
            min(b[1] for b in boxes.values()),
            max(b[2] for b in boxes.values()),
            max(b[3] for b in boxes.values()),
        )
        group_boxes[gname] = gbb
        print(f"\n=== {gname} ({len(items)} parts): [{gbb[0]:.2f}, {gbb[1]:.2f}] -> [{gbb[2]:.2f}, {gbb[3]:.2f}] ({gbb[2]-gbb[0]:.2f} x {gbb[3]-gbb[1]:.2f} mm) ===")
        refs = list(boxes.keys())
        overlaps, tight = [], []
        for i in range(len(refs)):
            for j in range(i + 1, len(refs)):
                r1, r2 = refs[i], refs[j]
                gap = rect_gap(boxes[r1], boxes[r2])
                if gap < 0.0:
                    overlaps.append((r1, r2, gap))
                elif gap < 0.25:
                    tight.append((r1, r2, gap))
        print(f"  Overlaps: {len(overlaps)}, Tight (<0.25mm): {len(tight)}")
        for r1, r2, g in sorted(overlaps, key=lambda t: t[2]):
            print(f"    OVERLAP {r1} <-> {r2}: {g:.3f} mm")
        for r1, r2, g in sorted(tight, key=lambda t: t[2]):
            print(f"    TIGHT   {r1} <-> {r2}: {g:.3f} mm")

    # Inter-group check including FE_CH1 & FE_CH2 & board outline
    print("\n=== Inter-group & board clearance ===")
    all_grps = board.get_groups()
    for g in sorted(all_grps, key=lambda x: x.name):
        print(f"  Group '{g.name}': {len(g.items)} items")
        if g.name not in group_boxes:
            bxs = []
            for it in g.items:
                bb = board.get_item_bounding_box(it, include_text=False)
                x1, y1 = to_mm(bb.pos.x), to_mm(bb.pos.y)
                bxs.append((x1, y1, x1 + to_mm(bb.size.x), y1 + to_mm(bb.size.y)))
            if bxs:
                group_boxes[g.name] = (min(b[0] for b in bxs), min(b[1] for b in bxs), max(b[2] for b in bxs), max(b[3] for b in bxs))

    group_boxes["BOARD_OUTLINE"] = (61.50, 57.75, 141.50, 117.75)
    gnames = list(group_boxes.keys())
    for i in range(len(gnames)):
        for j in range(i + 1, len(gnames)):
            a, b = gnames[i], gnames[j]
            gap = rect_gap(group_boxes[a], group_boxes[b])
            if gap < 2.0:
                print(f"  CLOSE/OVERLAP GROUP {a} <-> {b}: {gap:.2f} mm")


if __name__ == "__main__":
    main()
