"""Phase 1 live placement for FE_CH1 (2xx) and FE_CH2 (3xx) in KiCad 10 PCB Editor.

Uses kipy IPC API inside undoable commits. Does NOT move board outline or connectors.
Checks pairwise courtyard bounding-box gaps and prints critical net pad distances.
"""
from __future__ import annotations

from kipy import KiCad
from kipy.geometry import Angle, Vector2
from kipy.util import from_mm, to_mm
import kipy.board_types as bt

# Relative layout (dx_mm, dy_mm, angle_deg) keyed by suffix (01..12, etc.)
# Applied symmetrically to FE_CH1 (prefix 2xx) and FE_CH2 (prefix 3xx).
REL_LAYOUT: list[tuple[str, float, float, float]] = [
    # Core signal backbone (left -> right)
    ("Q{c}01",  0.0,  0.0,   0.0),   # JFE2140D
    ("R{c}01", -7.0,  2.0,   0.0),   # 10R MELF gate resistor -> Qx01.4 G1
    ("Q{c}02",  6.2, -2.0,  90.0),   # MMBFJ309 cascode 1 (S left, D=VO_M right, G=VG bottom)
    ("Q{c}03",  6.2,  2.0,  90.0),   # MMBFJ309 cascode 2 (S left, D=VO_P right, G=VG bottom)
    ("U{c}01", 14.5,  0.0,   0.0),   # OPA1612AxD (A=comp amp left, B=tail op-amp right)
    ("C{c}02",  9.5, -1.3,  90.0),   # 3.9pF Miller cap (VO_M -> OUT_CH)

    # Feedback & drain loads (top / bottom of core)
    ("R{c}02", -2.5, -5.5, 180.0),   # 10R MELF (G2 right -> GND left)
    ("R{c}03",  3.5, -5.5,   0.0),   # 390R MELF (G2 left -> OUT_CH right)
    ("C{c}01",  3.5, -7.6,   0.0),   # 10pF C0G || R_fb
    ("R{c}04", 10.0, -5.5, 180.0),   # 1.3K MELF (VO_M left -> 6V_JFET right)
    ("R{c}05",  7.5,  5.5, 180.0),   # 1.3K MELF (VO_P left -> 6V_JFET right)

    # OPA1612 local rail decoupling
    ("C{c}10", 15.5, -4.2,   0.0),   # 10nF +6V_FE_FILT near pin 8
    ("C{c}09", 15.5, -6.4,   0.0),   # 100nF +6V_FE_FILT
    ("C{c}12", 12.5,  4.2,   0.0),   # 10nF -6V_FE_FILT near pin 4
    ("C{c}11", 13.0,  6.4,   0.0),   # 100nF -6V_FE_FILT

    # Tail current source (right of U_x01B)
    ("Q{c}04", 20.5,  0.0,   0.0),   # BCM847BS
    ("R{c}09", 20.5, -2.8,   0.0),   # 10R base stopper
    ("R{c}10", 20.5,  2.8,   0.0),   # 1.15K emitter resistor
    ("R{c}08", 18.0,  5.2,   0.0),   # 1K reference filter
    ("C{c}06", 21.2,  5.2,   0.0),   # 10nF reference bypass
    ("R{c}06", 18.0,  7.2,   0.0),   # 7.5K divider
    ("R{c}07", 21.5,  7.2,   0.0),   # 4.53K divider
    ("C{c}03", 11.5,  9.5,   0.0),   # 10uF tantalum N_TB
    ("C{c}04", 16.8,  9.5,   0.0),   # 10uF tantalum N_TB
    ("C{c}05", 22.1,  9.5,   0.0),   # 10uF tantalum N_TB

    # Cascode VG bias (bottom-left below Qx01/Rx01)
    ("JP{c}01", -7.0,  5.2,   0.0),  # VG_SEL jumper
    ("R{c}11",  -2.5,  5.2,   0.0),  # 10K VG divider
    ("R{c}12",   1.2,  5.2,   0.0),  # 1K VG divider
    ("C{c}07",  -2.0,  8.2,   0.0),  # 10uF tantalum VG
    ("C{c}08",   3.3,  8.2,   0.0),  # 10uF tantalum VG
]

CHANNELS = [
    ("FE_CH1", 2, 168.0, 70.0),
    ("FE_CH2", 3, 168.0, 96.0),
]


def rect_gap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    dx = max(bx1 - ax2, ax1 - bx2, 0.0)
    dy = max(by1 - ay2, ay1 - by2, 0.0)
    if dx > 0.0 or dy > 0.0:
        return (dx * dx + dy * dy) ** 0.5
    # Overlapping: return negative minimum penetration
    ox = min(ax2, bx2) - max(ax1, bx1)
    oy = min(ay2, by2) - max(ay1, by1)
    return -min(ox, oy)


def main() -> None:
    kc = KiCad(timeout_ms=8000)
    board = kc.get_board()
    fps = {fp.reference_field.text.value: fp for fp in board.get_footprints()}

    # 1. Move all 60 footprints in ONE undoable commit
    to_update = []
    ch_fps: dict[str, list] = {}
    for gname, ch, ox, oy in CHANNELS:
        ch_fps[gname] = []
        for pat, dx, dy, ang in REL_LAYOUT:
            ref = pat.format(c=ch)
            fp = fps[ref]
            fp.position = Vector2.from_xy(from_mm(ox + dx), from_mm(oy + dy))
            fp.orientation = Angle.from_degrees(ang)
            to_update.append(fp)
            ch_fps[gname].append(fp)

    commit = board.begin_commit()
    board.update_items(to_update)
    board.push_commit(commit, "Place FE_CH1 & FE_CH2 local modules (staging area)")
    print(f"Moved {len(to_update)} footprints in undoable commit.")

    # 2. Pack into KiCad Groups (remove existing groups with same name first)
    group_status = []
    try:
        existing_groups = list(board.get_groups())
        target_names = {g for g, _, _, _ in CHANNELS}
        to_remove = [g for g in existing_groups if g.name in target_names]
        if to_remove:
            cg = board.begin_commit()
            board.remove_items(to_remove)
            board.push_commit(cg, "Replace FE_CH1/FE_CH2 groups")

        # Re-fetch fresh footprint objects for group IDs
        fps_fresh = {fp.reference_field.text.value: fp for fp in board.get_footprints()}
        new_groups = []
        for gname, ch, _, _ in CHANNELS:
            grp = bt.Group()
            grp._proto.name = gname
            members = [fps_fresh[pat.format(c=ch)] for pat, _, _, _ in REL_LAYOUT]
            grp.items = members
            new_groups.append(grp)
        cg = board.begin_commit()
        created = board.create_items(new_groups)
        board.push_commit(cg, "Group FE_CH1 & FE_CH2 modules")
        group_status = [f"{g.name}({len(g.items)})" if hasattr(g, 'name') else str(type(g).__name__) for g in created]
        print("Created groups:", group_status)
    except Exception as exc:
        print(f"WARNING: Group creation failed: {type(exc).__name__}: {exc}")

    # 3. Verify bounding boxes & pairwise clearance from live board
    fps_check = {fp.reference_field.text.value: fp for fp in board.get_footprints()}
    for gname, ch, _, _ in CHANNELS:
        boxes: dict[str, tuple[float, float, float, float]] = {}
        for pat, _, _, _ in REL_LAYOUT:
            ref = pat.format(c=ch)
            bb = board.get_item_bounding_box(fps_check[ref], include_text=False)
            x1 = to_mm(bb.pos.x)
            y1 = to_mm(bb.pos.y)
            x2 = x1 + to_mm(bb.size.x)
            y2 = y1 + to_mm(bb.size.y)
            boxes[ref] = (x1, y1, x2, y2)

        min_x = min(b[0] for b in boxes.values())
        min_y = min(b[1] for b in boxes.values())
        max_x = max(b[2] for b in boxes.values())
        max_y = max(b[3] for b in boxes.values())
        print(f"\n=== {gname}: bbox [{min_x:.2f}, {min_y:.2f}] -> [{max_x:.2f}, {max_y:.2f}] ({max_x-min_x:.2f} x {max_y-min_y:.2f} mm) ===")

        refs = list(boxes.keys())
        overlaps = []
        tight = []
        for i in range(len(refs)):
            for j in range(i + 1, len(refs)):
                r1, r2 = refs[i], refs[j]
                gap = rect_gap(boxes[r1], boxes[r2])
                if gap < 0.0:
                    overlaps.append((r1, r2, gap))
                elif gap < 0.25:
                    tight.append((r1, r2, gap))
        print(f"  Overlaps: {len(overlaps)}")
        for r1, r2, g in sorted(overlaps, key=lambda t: t[2]):
            print(f"    OVERLAP {r1} <-> {r2}: {g:.3f} mm")
        print(f"  Tight gaps (<0.25mm): {len(tight)}")
        for r1, r2, g in sorted(tight, key=lambda t: t[2]):
            print(f"    TIGHT   {r1} <-> {r2}: {g:.3f} mm")

        # Check critical net pad-to-pad spans
        crit = {}
        for ref in refs:
            fp = fps_check[ref]
            for p in fp.definition.pads:
                n = p.net.name if p.net else ""
                if n and any(k in n for k in ["VO_M", "VO_P", "OUT_CH", f"Q{ch}02-S", f"Q{ch}03-S", f"Q{ch}01-Pad4", f"C{ch}01-Pad1"]):
                    crit.setdefault(n, []).append((ref, p.number, to_mm(p.position.x), to_mm(p.position.y)))
        print("  Critical net pad-to-pad spans:")
        for n in sorted(crit):
            pts = crit[n]
            if len(pts) >= 2:
                xs = [p[2] for p in pts]
                ys = [p[3] for p in pts]
                lbls = [f"{p[0]}.{p[1]}" for p in pts]
                print(f"    {n:26s}: {max(xs)-min(xs):5.2f} x {max(ys)-min(ys):5.2f} mm  ({', '.join(lbls)})")


if __name__ == "__main__":
    main()
