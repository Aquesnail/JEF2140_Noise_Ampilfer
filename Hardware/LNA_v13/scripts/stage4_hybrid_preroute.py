"""
Stage 4 Handcrafted Deterministic Pre-Router — Tier-2 Power Trunks & Tier-3 Slow Digital/Control Nets
JFE2140 LNA v15 — Scheme A (88.0 x 62.0 mm, 4-Layer JLC04161H-7628)

STRICTLY OBEYS lna-pcb-layout RULES:
  * ZERO AUTOROUTER — 100% explicit handcrafted geometric coordinates!
  * LEAVES ALL TIER-1 CRITICAL ANALOG/RF NETS COMPLETELY UNROUTED for human interactive routing in KiCad!
  * ZERO non-GND tracks on L2 (In1.Cu) — primary GND plane stays 100% unbroken!
  * ZERO digital / relay-coil tracks inside ZONE_B_FE_SENSITIVE (SH1) or ZONE_C_U404_RF!
  * ZERO inner-layer tracks on K1/K2_COIL_P/N (tightly coupled pairs on F.Cu / B.Cu only)!
  * ZERO power tracks inside U404_L2L3_VOID or FE1/FE2 VO_M/VO_P keepouts!
  * All track widths & clearances strictly satisfy LNA_v13.kicad_dru.
"""
import math
import os
import subprocess
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage2_schemeA_place as sp
import stage3_zones_keepouts as s3

REPO_ROOT    = r"c:\Projects\JEF2140_Noise_Ampilfer"
DEFAULT_PCB  = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_pcb")
KICAD_PYTHON = r"C:\Program Files\KiCad\10.0\bin\python.exe"
X0, Y0 = sp.X0, sp.Y0


def seg(x1, y1, x2, y2, width, layer, net):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return None
    return [
        sp.Atom("segment"),
        [sp.Atom("start"), sp.Atom(sp.fmt_num(X0 + x1)), sp.Atom(sp.fmt_num(Y0 + y1))],
        [sp.Atom("end"),   sp.Atom(sp.fmt_num(X0 + x2)), sp.Atom(sp.fmt_num(Y0 + y2))],
        [sp.Atom("width"), sp.Atom(sp.fmt_num(width))],
        [sp.Atom("layer"), sp.QStr(layer)],
        [sp.Atom("net"),   sp.QStr(net)],
        [sp.Atom("uuid"),  sp.QStr(str(uuid.uuid4()))],
    ]


def poly_track(pts, width, layer, net):
    out = []
    for i in range(len(pts) - 1):
        s = seg(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], width, layer, net)
        if s is not None:
            out.append(s)
    return out


def via(x, y, net, size=0.50, drill=0.25):
    return [
        sp.Atom("via"),
        [sp.Atom("at"),    sp.Atom(sp.fmt_num(X0 + x)), sp.Atom(sp.fmt_num(Y0 + y))],
        [sp.Atom("size"),  sp.Atom(sp.fmt_num(size))],
        [sp.Atom("drill"), sp.Atom(sp.fmt_num(drill))],
        [sp.Atom("layers"), sp.QStr("F.Cu"), sp.QStr("B.Cu")],
        [sp.Atom("net"),   sp.QStr(net)],
        [sp.Atom("uuid"),  sp.QStr(str(uuid.uuid4()))],
    ]


def load_pad_map(root):
    pm = {}
    for fp in sp.get_children(root, "footprint"):
        ref = sp.get_fp_ref(fp)
        at = sp.get_child(fp, "at")
        fx, fy = float(at[1]), float(at[2])
        fang = float(at[3]) if len(at) >= 4 else 0.0
        lay = str(sp.get_child(fp, "layer")[1])
        rad = math.radians(fang)
        ca, sa = math.cos(rad), math.sin(rad)
        for p in sp.get_children(fp, "pad"):
            pnum = str(p[1])
            pat = sp.get_child(p, "at")
            lx, ly = float(pat[1]), float(pat[2])
            ax = fx + lx * ca + ly * sa - X0
            ay = fy - lx * sa + ly * ca - Y0
            nn = sp.get_child(p, "net")
            net = str(nn[-1]) if nn else ""
            pm[(ref, pnum)] = (round(ax, 3), round(ay, 3), lay, net)
    return pm


def add_top_strip_gnd_fanouts(root, obs, fps, all_no_via_polys, ldo_specs):
    """Add short direct F.Cu stub + 0.50/0.25mm GND via for Zone D/E & power-decap F.Cu SMD GND pads."""
    # Gather all existing segments & vias
    segs_list = []
    for s in sp.get_children(root, "segment"):
        p1, p2 = sp.get_child(s, "start"), sp.get_child(s, "end")
        w = float(sp.get_child(s, "width")[1])
        lay = str(sp.get_child(s, "layer")[1])
        nn = sp.get_child(s, "net")
        segs_list.append((float(p1[1])-X0, float(p1[2])-Y0, float(p2[1])-X0, float(p2[2])-Y0, w, lay, str(nn[-1]) if nn else ""))
    vias_list = []
    for v in sp.get_children(root, "via"):
        at = sp.get_child(v, "at")
        sz = float(sp.get_child(v, "size")[1])
        nn = sp.get_child(v, "net")
        vias_list.append((float(at[1])-X0, float(at[2])-Y0, 0.5*sz, str(nn[-1]) if nn else ""))

    def clear_for_gnd_via(vx, vy, stub_x, stub_y):
        vr = 0.25
        if vx < 0.90 or vx > sp.BW - 0.90 or vy < 0.90 or vy > sp.BH - 0.90:
            return False
        for poly in all_no_via_polys:
            if s3.point_in_poly(vx, vy, poly):
                return False
        for uref, _, _, _, _ in ldo_specs:
            ax, ay = fps[uref]["x"], fps[uref]["y"]
            # Avoid non-GND L1 LDO pours
            if (ax + 3.2 <= vx <= ax + 9.4) and (ay - 3.5 <= vy <= ay + 1.8):
                return False
        if 60.0 <= vx <= 63.8 and 2.0 <= vy <= 9.0:
            return False
        for ex, ey, er, enet in vias_list:
            req = 0.65 if enet == "GND" else (er + vr + 0.32)
            if math.hypot(vx - ex, vy - ey) < req:
                return False
        for x1, y1, x2, y2, w, lay, snet in segs_list:
            if snet == "GND":
                continue
            clr = 0.45 if "COIL" in snet else 0.30
            if s3._pt_seg_dist(vx, vy, x1, y1, x2, y2) < vr + 0.5*w + clr:
                return False
            if lay == "F.Cu":
                # Also check stub midpoint & quarter points against F.Cu non-GND segments
                for t in (0.25, 0.50, 0.75):
                    mx = stub_x + t * (vx - stub_x)
                    my = stub_y + t * (vy - stub_y)
                    if s3._pt_seg_dist(mx, my, x1, y1, x2, y2) < 0.14 + 0.5*w + 0.24:
                        return False
        for px, py, pr, net, is_pth, ref in obs:
            d = math.hypot(vx - px, vy - py)
            if is_pth:
                if d < pr + vr + 0.38:
                    return False
            elif net == "GND":
                if abs(px - stub_x) < 0.05 and abs(py - stub_y) < 0.05:
                    if d < 0.45:  # stay outside pad center to avoid solder wicking
                        return False
                elif d < pr + vr + 0.10:
                    return False
            else:
                if d < pr + vr + 0.34:
                    return False
                # Check stub clearance to non-GND F.Cu pads
                for t in (0.35, 0.65):
                    mx = stub_x + t * (vx - stub_x)
                    my = stub_y + t * (vy - stub_y)
                    if math.hypot(mx - px, my - py) < pr + 0.14 + 0.24:
                        return False
        return True

    # Target ALL F.Cu SMD GND pads in Zone D/E (Y < 18) + K103.2 + K401.2/3 (C217-C318 handled after Tier-1!)
    extra_refs = {"K103", "K401"}
    added = 0
    for fp in sp.get_children(root, "footprint"):
        ref = sp.get_fp_ref(fp)
        if str(sp.get_child(fp, "layer")[1]) != "F.Cu":
            continue
        at = sp.get_child(fp, "at")
        fx, fy = float(at[1]), float(at[2])
        fang = float(at[3]) if len(at) >= 4 else 0.0
        rad = math.radians(fang)
        ca, sa = math.cos(rad), math.sin(rad)
        for p in sp.get_children(fp, "pad"):
            if str(p[2]) != "smd":
                continue
            nn = sp.get_child(p, "net")
            if not (nn and str(nn[-1]) == "GND"):
                continue
            pnum = str(p[1])
            # Skip U501..U504 thermal pad 9 (already has 4 built-in PTH thermal vias!)
            if ref in ("U501", "U502", "U503", "U504") and pnum == "9":
                continue
            pat = sp.get_child(p, "at")
            lx, ly = float(pat[1]), float(pat[2])
            ax = round(fx + lx * ca + ly * sa - X0, 3)
            ay = round(fy - lx * sa + ly * ca - Y0, 3)
            if ay >= 18.0 and ref not in extra_refs:
                continue
            # Check if pad already has a close GND via we can just tie to, else place a tight new GND via!
            placed = False
            for r_off in (0.75, 0.90, 1.05, 1.25, 1.45):
                for dx, dy in [(0, -r_off), (0, r_off), (-r_off, 0), (r_off, 0),
                               (0.71*r_off, -0.71*r_off), (-0.71*r_off, -0.71*r_off),
                               (0.71*r_off, 0.71*r_off), (-0.71*r_off, 0.71*r_off)]:
                    vx, vy = round(ax + dx, 3), round(ay + dy, 3)
                    if clear_for_gnd_via(vx, vy, ax, ay):
                        s = seg(ax, ay, vx, vy, 0.25, "F.Cu", "GND")
                        if s is not None:
                            root.append(s)
                            segs_list.append((ax, ay, vx, vy, 0.25, "F.Cu", "GND"))
                        root.append(via(vx, vy, "GND", size=0.50, drill=0.25))
                        vias_list.append((vx, vy, 0.25, "GND"))
                        added += 1
                        placed = True
                        break
                if placed:
                    break
    print(f"Added {added} direct Zone D/E & power-decap F.Cu GND fanout vias.")
    return added


def run_stage4(pcb_path=DEFAULT_PCB):
    # 1. Regenerate clean Stage 3 zones & rule areas WITHOUT stitching vias yet
    obs, fps, all_no_via_polys, ldo_specs = s3.run_stage3(pcb_path, fill_zones=False, place_vias=False)

    root = sp.parse_sexp(open(pcb_path, "r", encoding="utf-8").read())
    root[:] = [root[0]] + [c for c in root[1:] if not (isinstance(c, list) and c and str(c[0]) == "segment")]

    # Sync pad nets from fresh schematic netlist if any schematic pin changed (e.g., user SW1 throw flip!)
    nl_xml = r"C:\Users\GoodUser\.gemini\antigravity\brain\682e2a51-14ef-4131-930c-5076bf3ddb87\scratch\netlist.xml"
    if os.path.exists(nl_xml):
        import xml.etree.ElementTree as ET
        tree = ET.parse(nl_xml)
        pin_net = {}
        for net_el in tree.getroot().findall("./nets/net"):
            nname = sp.escape_kicad_net_name(net_el.attrib["name"])
            for node in net_el.findall("node"):
                pin_net[(node.attrib["ref"], node.attrib["pin"])] = nname
        synced = 0
        for fp in sp.get_children(root, "footprint"):
            ref = sp.get_fp_ref(fp)
            for p in sp.get_children(fp, "pad"):
                pnum = str(p[1])
                if (ref, pnum) in pin_net:
                    want = pin_net[(ref, pnum)]
                    nn = sp.get_child(p, "net")
                    cur = str(nn[-1]) if nn else ""
                    if cur != want:
                        if nn is not None:
                            nn[-1] = sp.QStr(want)
                        else:
                            p.append([sp.Atom("net"), sp.QStr(want)])
                        synced += 1
        if synced:
            print(f"Synced {synced} pad net updates from latest schematic netlist.xml.")

    P = load_pad_map(root)
    def pt(ref, pin):
        x, y, _, _ = P[(ref, str(pin))]
        return (x, y)

    items = []
    def add_track(pts, w, lay, net):
        items.extend(poly_track(pts, w, lay, net))
    def add_via(x, y, net, sz=0.50, dr=0.25):
        items.append(via(x, y, net, size=sz, drill=dr))

    # ==========================================================================
    # PART 1: TIER-2 BATTERY & LDO POWER TRUNKS
    # ==========================================================================

    # 1A. Battery Entry: +2S_BAT, -2S_BAT, F501/F502 -> SW1 (adapts automatically to SW1 throw pins P4/P3 vs P6/P1!)
    add_track([pt("J501", 1), (40.95, 11.20), (41.74, 10.41), pt("F501", 1)], 0.60, "F.Cu", "+2S_BAT")
    add_track([pt("J501", 3), (35.95, 11.20), (36.54, 10.61), pt("F502", 1)], 0.60, "F.Cu", "-2S_BAT")
    if P[("SW1", "4")][3] == "Net-(F501-Pad2)":
        add_track([pt("F501", 2), (40.80, 6.76), pt("SW1", 4)], 0.60, "F.Cu", "Net-(F501-Pad2)")
    else:
        f501_2 = pt("F501", 2)
        add_track([f501_2, (f501_2[0], 6.53), (36.40, 6.53), pt("SW1", 6)], 0.50, "F.Cu", "Net-(F501-Pad2)")
    if P[("SW1", "3")][3] == "Net-(F502-Pad2)":
        add_track([pt("F502", 2), (34.10, 7.14), (34.10, 6.20)], 0.60, "F.Cu", "Net-(F502-Pad2)")
        add_via(34.10, 6.20, "Net-(F502-Pad2)", sz=0.60, dr=0.30)
        add_track([(34.10, 6.20), (34.10, 4.10), (34.55, 3.65), (42.30, 3.65), (42.30, 2.40), (41.90, 2.00), pt("SW1", 3)], 0.60, "B.Cu", "Net-(F502-Pad2)")
    else:
        add_track([pt("F502", 2), (34.10, 7.14), (34.10, 2.70), (34.80, 2.00), pt("SW1", 1)], 0.60, "F.Cu", "Net-(F502-Pad2)")

    # 1B. +2S_SW (0.60 mm on In2.Cu exiting SW1.5 straight SOUTH to Y=7.20 -> zero SW1 collisions!)
    add_track([pt("SW1", 5), (38.30, 7.20)], 0.60, "In2.Cu", "+2S_SW")
    # Left branch -> U505.2, C501.1, R509.1
    add_track([(38.30, 7.20), (33.50, 7.20), (32.75, 7.95), (32.75, 15.25)], 0.60, "In2.Cu", "+2S_SW")
    add_via(32.75, 8.80, "+2S_SW", sz=0.60, dr=0.30)
    add_track([(32.75, 8.80), pt("U505", 2)], 0.55, "F.Cu", "+2S_SW")
    add_via(32.75, 15.25, "+2S_SW", sz=0.60, dr=0.30)
    add_track([(32.75, 15.25), pt("C501", 1), (30.50, 15.25), pt("R509", 1)], 0.50, "F.Cu", "+2S_SW")
    # Right branch -> straight along Y=7.20 on In2.Cu to U501/C506 & U503/C514!
    add_track([(38.30, 7.20), (68.45, 7.20)], 0.60, "In2.Cu", "+2S_SW")
    for uref, cref, ux, cx in [("U501", "C506", 48.75, 45.45), ("U503", "C514", 68.45, 65.15)]:
        # Via directly below U50x.8 entering from bottom (Y=5.20 -> >=0.28mm clear of U50x.7!)
        add_track([(ux, 7.20), (ux, 6.45)], 0.55, "In2.Cu", "+2S_SW")
        add_via(ux, 6.45, "+2S_SW", sz=0.55, dr=0.30)
        add_track([(ux, 6.45), (ux, 5.20)], 0.50, "F.Cu", "+2S_SW")
        # Separate via strictly left of C506.1 / C514.1 (zero proximity to C506.2/C514.2 GND!)
        add_track([(cx, 7.20), (cx, 4.34)], 0.55, "In2.Cu", "+2S_SW")
        add_via(cx, 4.34, "+2S_SW", sz=0.55, dr=0.30)
        add_track([(cx, 4.34), pt(cref, 1)], 0.50, "F.Cu", "+2S_SW")

    # 1C. -2S_SW (0.60 mm exiting SW1.2 straight SOUTH to Y=3.65 corridor between SW1 rows!)
    # Left branch on In2.Cu -> R517.2 via at (30.25, 13.00) (stays at X=31.40 cleanly clear of LED_ERR via @ 32.50, 5.51 & +3V3 via @ 30.45, 11.90!)
    add_track([pt("SW1", 2), (38.30, 3.65), (33.50, 3.65), (31.40, 5.75), (31.40, 12.80), (31.20, 13.00), (30.25, 13.00)], 0.55, "In2.Cu", "-2S_SW")
    add_via(30.25, 13.00, "-2S_SW", sz=0.50, dr=0.25)
    add_track([(30.25, 13.00), pt("R517", 2)], 0.50, "F.Cu", "-2S_SW")
    # Right branch: F.Cu around SW1 & down X=43.80 past Y=9.92 (ANALOG_EN on B.Cu!) -> via @(43.80, 11.20) -> B.Cu along Y=14.85!
    add_track([pt("SW1", 2), (38.30, 3.65), (43.80, 3.65), (43.80, 11.20)], 0.60, "F.Cu", "-2S_SW")
    add_via(43.80, 11.20, "-2S_SW", sz=0.60, dr=0.30)
    add_track([(43.80, 11.20), (43.80, 14.35), (44.30, 14.85), (68.45, 14.85)], 0.60, "B.Cu", "-2S_SW")
    for uref, cref, ux, cx in [("U502", "C510", 48.75, 46.96), ("U504", "C518", 68.45, 66.66)]:
        add_via(cx, 14.85, "-2S_SW", sz=0.55, dr=0.30)
        add_track([(cx, 14.85), pt(cref, 1)], 0.50, "F.Cu", "-2S_SW")
        add_via(ux, 14.85, "-2S_SW", sz=0.55, dr=0.30)
        add_track([(ux, 14.85), (ux, 12.80)], 0.50, "F.Cu", "-2S_SW")  # >=0.28mm clear of U50x.7!

    # 1D. Zone D LDO Local Feedback (U501_FB..U504_FB), NR/SS, & Raw Output B.Cu Bridges
    ldo_local = [
        ("U501", "/04_Power_4Rail/6V_FE",    "/04_Power_4Rail/U501_FB", "Net-(U501-NR{slash}SS)", "C505", "R501", "R502", "C508", "FB501", False),
        ("U502", "/04_Power_4Rail/-6V_FE",   "/04_Power_4Rail/U502_FB", "Net-(U502-NR{slash}SS)", "C509", "R503", "R504", "C512", "FB502", True),
        ("U503", "/04_Power_4Rail/5V_POST",  "/04_Power_4Rail/U503_FB", "Net-(U503-NR{slash}SS)", "C513", "R505", "R506", "C516", "FB503", False),
        ("U504", "/04_Power_4Rail/-5V_POST", "/04_Power_4Rail/U504_FB", "Net-(U504-NR{slash}SS)", "C517", "R507", "R508", "C520", "FB504", True),
    ]
    for uref, raw_net, fb_net, nr_net, c_nr, r_top, r_bot, c_ff, fb_bead, is_neg in ldo_local:
        ax, ay = fps[uref]["x"], fps[uref]["y"]
        # FB network: 0.16 mm clean vertical drop at X = ax + 3.15 (0.195mm clear of U50x.1, 0.215mm clear of C_out.1!)
        u2 = pt(uref, 2)
        rb1, cf2, rt2 = pt(r_bot, 1), pt(c_ff, 2), pt(r_top, 2)
        x_fb = round(ax + 3.15, 3)
        add_track([u2, (x_fb, u2[1]), (x_fb, rb1[1] - 0.13), rb1], 0.16, "F.Cu", fb_net)
        add_track([rb1, (cf2[0] - 0.45, rb1[1]), cf2, rt2], 0.18, "F.Cu", fb_net)

        # Raw LDO output bridge: U50x.1 -> short B.Cu bridge -> L1_U50x_RAW pour + C_ff.1 + R_top.1 (0.32mm >= 0.30mm!)
        u1 = pt(uref, 1)
        v1x, v1y = round(ax + 1.25, 3), round(ay + 1.75, 3)
        v2x, v2y = round(ax + 5.95, 3), round(ay + 1.75, 3)
        add_track([(u1[0], u1[1] + 0.10), (u1[0] - 0.55, u1[1] + 0.10), (v1x, v1y - 0.32), (v1x, v1y)], 0.32, "F.Cu", raw_net)
        add_via(v1x, v1y, raw_net, sz=0.50, dr=0.25)
        add_track([(v1x, v1y), (v2x, v2y)], 0.35, "B.Cu", raw_net)
        add_via(v2x, v2y, raw_net, sz=0.50, dr=0.25)
        cf1, rt1, fb1 = pt(c_ff, 1), pt(r_top, 1), pt(fb_bead, 1)
        add_track([(v2x, v2y), (v2x, fb1[1]), fb1], 0.32, "F.Cu", raw_net)
        add_track([(v2x, v2y), (cf1[0], v2y), cf1, rt1], 0.32, "F.Cu", raw_net)

        # NR/SS cap tight to Pin 6 (adapts cleanly to user-moved C509/C517 directly left of U502/U504!)
        u6 = pt(uref, 6)
        cn1 = pt(c_nr, 1)
        if not is_neg:
            add_track([u6, (cn1[0] + 0.69, u6[1]), cn1], 0.20, "F.Cu", nr_net)
        elif cn1[0] < u6[0] - 0.5:
            # User-optimized C509/C517 directly west of U502.6/U504.6 -> ultra-short direct link!
            add_track([u6, (cn1[0] + 0.39, u6[1]), (cn1[0], cn1[1] + 0.30), cn1], 0.18, "F.Cu", nr_net)
        else:
            x_wrap = round(ax - 3.30, 3)
            y_top  = round(ay - 2.80, 3)
            add_track([u6, (x_wrap, u6[1]), (x_wrap, y_top), (cn1[0], y_top), cn1], 0.20, "F.Cu", nr_net)

    # Redundant F.Cu copper bridge inside L1_6V_JFET_OUT so R511.2 -> C561.1 -> C562.1 can never split!
    add_track([pt("R511", 2), (62.83, 3.45), (61.05, 4.48), pt("C561", 1), pt("C562", 1)], 0.40, "F.Cu", "6V_JFET")

    # 1E. 6V_FE_FILT Trunk: hops under +2S_SW (In2.Cu @ Y=7.20) on B.Cu to via @(58.18, 8.10) (strictly clear of C531/C532!),
    #     then In2.Cu east to X=59.35 (clear of -6V_FE_FILT via @ 57.80, 11.40) -> Y=16.55 -> X=48.85!
    add_via(59.21, 4.40, "6V_FE_FILT", sz=0.60, dr=0.30)
    add_track([(59.21, 4.40), (59.21, 7.07), (58.18, 8.10)], 0.45, "B.Cu", "6V_FE_FILT")
    add_via(58.18, 8.10, "6V_FE_FILT", sz=0.50, dr=0.25)
    add_track([(58.18, 8.10), (59.35, 9.27), (59.35, 16.20), (59.00, 16.55), (49.20, 16.55), (48.85, 16.90), (48.85, 54.86)], 0.45, "In2.Cu", "6V_FE_FILT")
    for ch_idx, (ch_u, ch_c, ch_r) in enumerate([("U201", "C209", "R206"), ("U301", "C309", "R306")]):
        u8, c1, r1 = pt(ch_u, 8), pt(ch_c, 1), pt(ch_r, 1)
        vx, vy = 46.20, round(u8[1] + 0.45, 3)
        if ch_idx == 0:
            # CH1 hops cleanly UNDER 6V_JFET (In2.Cu @ X=47.75) on B.Cu -> ZERO In2.Cu crossing!
            add_via(48.85, vy, "6V_FE_FILT", sz=0.55, dr=0.30)
            add_track([(48.85, vy), (vx, vy)], 0.40, "B.Cu", "6V_FE_FILT")
            add_via(vx, vy, "6V_FE_FILT", sz=0.55, dr=0.30)
        else:
            # CH2 is below 6V_JFET end (45.55), so direct In2.Cu stub!
            add_track([(48.85, vy), (vx, vy)], 0.40, "In2.Cu", "6V_FE_FILT")
            add_via(vx, vy, "6V_FE_FILT", sz=0.55, dr=0.30)
        add_track([(vx, vy), (u8[0] + 0.45, u8[1]), u8], 0.35, "F.Cu", "6V_FE_FILT")
        add_track([(vx, vy), (c1[0], vy), c1, (r1[0] + 0.25, c1[1] + 0.30), (r1[0], c1[1] + 0.30), r1], 0.30, "B.Cu", "6V_FE_FILT")

    # 1F. 6V_JFET Trunk: runs south on In2.Cu along Y=17.35, hops OVER 6V_FE_FILT (X=48.85) on F.Cu (49.75 -> 46.10),
    #     then In2.Cu down X=46.10 -> 47.75 (ZERO crossings with 6V_FE_FILT or SH1 PTH!)
    add_via(61.05, 8.20, "6V_JFET", sz=0.60, dr=0.30)
    add_track([(61.05, 8.20), (61.05, 17.00), (60.70, 17.35), (49.75, 17.35)], 0.45, "In2.Cu", "6V_JFET")
    add_via(49.75, 17.35, "6V_JFET", sz=0.55, dr=0.30)
    add_track([(49.75, 17.35), (46.10, 17.35)], 0.45, "F.Cu", "6V_JFET")
    add_via(46.10, 17.35, "6V_JFET", sz=0.55, dr=0.30)
    add_track([(46.10, 17.35), (46.10, 26.90), (47.75, 28.55), (47.75, 45.55)], 0.45, "In2.Cu", "6V_JFET")
    for ch_r211, ch_r4, ch_r5, ch_c14, ch_c16, spine_x in [
        ("R211", "R204", "R205", "C214", "C216", 46.10),
        ("R311", "R304", "R305", "C314", "C316", 47.75),
    ]:
        r211, r4, r5 = pt(ch_r211, 1), pt(ch_r4, 1), pt(ch_r5, 1)
        c14, c16 = pt(ch_c14, 1), pt(ch_c16, 1)
        add_track([(spine_x, r211[1]), (r211[0] + 0.70, r211[1])], 0.35, "In2.Cu", "6V_JFET")
        add_via(r211[0] + 0.70, r211[1], "6V_JFET", sz=0.50, dr=0.25)
        add_track([(r211[0] + 0.70, r211[1]), r211], 0.35, "F.Cu", "6V_JFET")
        vx, vy = 44.51, round((r4[1] + r5[1]) * 0.5, 3)
        add_track([(spine_x, vy), (vx, vy)], 0.40, "In2.Cu", "6V_JFET")
        add_via(vx, vy, "6V_JFET", sz=0.50, dr=0.25)
        add_track([(vx, vy), r4], 0.35, "F.Cu", "6V_JFET")
        add_track([(vx, vy), r5], 0.35, "F.Cu", "6V_JFET")
        add_track([(vx, vy), c14], 0.35, "B.Cu", "6V_JFET")
        add_track([(vx, vy), c16], 0.35, "B.Cu", "6V_JFET")

    # 1G. -6V_FE_FILT Trunk (0.45 mm on In2.Cu along Y=15.80 -> 0.45mm clear of -2S_SW vias @ Y=14.85!)
    add_via(57.80, 11.40, "-6V_FE_FILT", sz=0.60, dr=0.30)
    add_track([(57.80, 11.40), (57.80, 15.40), (57.40, 15.80), (34.70, 15.80), (34.30, 16.20), (34.30, 57.05)], 0.45, "In2.Cu", "-6V_FE_FILT")
    for ch_u, ch_c11, ch_c06, ch_c08, ch_r07, ch_r10, ch_c17, ch_c18 in [
        ("U201", "C211", "C206", "C208", "R207", "R210", "C217", "C218"),
        ("U301", "C311", "C306", "C219", "R307", "R310", "C317", "C318"),
    ]:
        u4, c11, c06, c08 = pt(ch_u, 4), pt(ch_c11, 1), pt(ch_c06, 2), pt(ch_c08, 2)
        r07, r10, c17, c18 = pt(ch_r07, 2), pt(ch_r10, 2), pt(ch_c17, 1), pt(ch_c18, 1)
        # East tap to U201.4 / C211.1 / C206.2 / C208.2 / R207.2
        vx, vy = 41.35, round(u4[1] + 1.05, 3)
        add_track([(34.30, vy), (vx, vy)], 0.40, "In2.Cu", "-6V_FE_FILT")
        add_via(vx, vy, "-6V_FE_FILT", sz=0.55, dr=0.30)
        add_track([(vx, vy), u4], 0.35, "F.Cu", "-6V_FE_FILT")
        add_track([(vx, vy), c06], 0.35, "B.Cu", "-6V_FE_FILT")
        add_track([(vx, vy), (c11[0] + 0.15, c11[1] + 0.60), c11], 0.35, "B.Cu", "-6V_FE_FILT")
        add_track([c11, (c08[0], c11[1]), c08, (r07[0], c08[1]), r07], 0.30, "B.Cu", "-6V_FE_FILT")
        # West tap to R210.2 / C217.1 / C218.1: via at X=33.30 (LEFT of C217.1/C218.1 @ 34.28 -> ZERO touching P2 GND @ 35.24!)
        vx2, vy2 = 33.30, round(c17[1] + 0.49, 3)
        add_track([(34.30, vy2), (vx2, vy2)], 0.35, "In2.Cu", "-6V_FE_FILT")
        add_via(vx2, vy2, "-6V_FE_FILT", sz=0.50, dr=0.25)
        add_track([(vx2, vy2), (vx2, c17[1]), c17], 0.35, "F.Cu", "-6V_FE_FILT")
        add_track([(vx2, vy2), (vx2, c18[1]), c18], 0.35, "F.Cu", "-6V_FE_FILT")
        add_track([(vx2, c17[1]), r10], 0.35, "F.Cu", "-6V_FE_FILT")

    # 1H. 5V_POST_FILT Trunk (0.45 mm on In2.Cu down X=81.55 -> strictly OUTSIDE U404 keepout AND U404.8!)
    add_via(78.91, 4.40, "5V_POST_FILT", sz=0.60, dr=0.30)
    add_track([(78.91, 4.40), (81.55, 7.04), (81.55, 50.67)], 0.45, "In2.Cu", "5V_POST_FILT")
    # U401.8 & C432.1
    u401_8, c432_1 = pt("U401", 8), pt("C432", 1)
    add_track([(81.55, u401_8[1]), (71.50, u401_8[1])], 0.40, "In2.Cu", "5V_POST_FILT")
    add_via(71.50, u401_8[1], "5V_POST_FILT", sz=0.55, dr=0.30)
    add_track([(71.50, u401_8[1]), u401_8], 0.35, "F.Cu", "5V_POST_FILT")
    add_track([(71.50, u401_8[1]), c432_1], 0.35, "B.Cu", "5V_POST_FILT")
    # U402.8 & C436.1
    u402_8, c436_1 = pt("U402", 8), pt("C436", 1)
    add_track([(81.55, u402_8[1] - 0.50), (79.50, u402_8[1] - 0.50), (79.00, u402_8[1]), (71.50, u402_8[1])], 0.40, "In2.Cu", "5V_POST_FILT")
    add_via(71.50, u402_8[1], "5V_POST_FILT", sz=0.55, dr=0.30)
    add_track([(71.50, u402_8[1]), u402_8], 0.35, "F.Cu", "5V_POST_FILT")
    add_track([(71.50, u402_8[1]), c436_1], 0.35, "B.Cu", "5V_POST_FILT")
    # U403.8 & C440.1 (runs along Y=48.65 ABOVE U404_L2L3_VOID Y_min=49.40!)
    u403_8, c440_1 = pt("U403", 8), pt("C440", 1)
    add_track([(81.55, 48.65), (72.10, 48.65), (71.75, 49.00)], 0.40, "In2.Cu", "5V_POST_FILT")
    add_via(71.75, 49.00, "5V_POST_FILT", sz=0.55, dr=0.30)
    add_track([(71.75, 49.00), (71.36, u403_8[1]), u403_8], 0.35, "F.Cu", "5V_POST_FILT")
    add_track([(71.75, 49.00), c440_1], 0.35, "B.Cu", "5V_POST_FILT")
    # U404.7 & C426.1 & C427.1 (via at 81.45, 50.52 — >=0.35mm clear of R419.1 @ 82.10, 51.42 AND U404.8!)
    u404_7, c427_1, c426_1 = pt("U404", 7), pt("C427", 1), pt("C426", 1)
    add_track([(81.55, 50.67), (81.45, 50.52)], 0.45, "In2.Cu", "5V_POST_FILT")
    add_via(81.45, 50.52, "5V_POST_FILT", sz=0.50, dr=0.25)
    add_track([(81.45, 50.52), (81.30, 50.67), u404_7], 0.35, "F.Cu", "5V_POST_FILT")
    add_track([(81.45, 50.52), (80.89, 51.08), c426_1, c427_1], 0.35, "B.Cu", "5V_POST_FILT")

    # 1I. -5V_POST_FILT Trunk (0.45 mm on In2.Cu along Y=15.90 -> X=63.60 -> Y=54.00 -> U404.4!)
    add_via(77.50, 11.40, "-5V_POST_FILT", sz=0.60, dr=0.30)
    add_track([(77.50, 11.40), (77.50, 15.50), (77.10, 15.90), (64.00, 15.90), (63.60, 16.30),
               (63.60, 53.60), (64.00, 54.00), (73.10, 54.00)], 0.45, "In2.Cu", "-5V_POST_FILT")
    for uref, cref, vx in [("U401", "C434", 64.20), ("U402", "C438", 64.45), ("U403", "C442", 64.45)]:
        u4, c1 = pt(uref, 4), pt(cref, 1)
        add_track([(63.60, u4[1]), (vx, u4[1])], 0.40, "In2.Cu", "-5V_POST_FILT")
        add_via(vx, u4[1], "-5V_POST_FILT", sz=0.55, dr=0.30)
        add_track([(vx, u4[1]), u4], 0.35, "F.Cu", "-5V_POST_FILT")
        add_track([(vx, u4[1]), c1], 0.35, "B.Cu", "-5V_POST_FILT")
    # U404.4 & C429.1 & C428.1
    u404_4, c429_1, c428_1 = pt("U404", 4), pt("C429", 1), pt("C428", 1)
    add_via(73.10, 53.35, "-5V_POST_FILT", sz=0.55, dr=0.30)
    add_track([(73.10, 54.00), (73.10, 53.35)], 0.45, "In2.Cu", "-5V_POST_FILT")
    add_track([(73.10, 53.35), (73.25, u404_4[1]), u404_4], 0.35, "F.Cu", "-5V_POST_FILT")
    add_track([(73.10, 53.35), c429_1, c428_1], 0.35, "B.Cu", "-5V_POST_FILT")

    # 1J. +3V3 Digital Power Tree (0.35 mm on In2.Cu, strictly confined inside Zone E!)
    u505_3, c502_1 = pt("U505", 3), pt("C502", 1)
    # Exit U505.3 cleanly SOUTH to via @(28.89, 11.00); feed C502.1 via dedicated via @(27.25, 8.15) (zero proximity to U505.2 tab!)
    add_track([u505_3, (28.89, 11.00)], 0.35, "F.Cu", "+3V3")
    add_via(28.89, 11.00, "+3V3", sz=0.55, dr=0.30)
    add_via(27.25, 8.15, "+3V3", sz=0.45, dr=0.25)
    add_track([(27.25, 8.15), c502_1], 0.30, "F.Cu", "+3V3")
    add_track([(28.10, 8.15), (27.25, 8.15)], 0.35, "In2.Cu", "+3V3")
    # Upper In2.Cu spine along Y=5.65/6.45 (clear of J601.2 via @ Y=6.65 & BTN_MODE!)
    add_track([(28.89, 11.00), (28.10, 10.21), (28.10, 6.45), (25.60, 6.45), (24.80, 5.65), (19.90, 5.65)], 0.35, "In2.Cu", "+3V3")
    # R602.1 (+3V3) — via at (25.60, 6.45) strictly right of BTN_MODE!
    add_via(25.60, 6.45, "+3V3", sz=0.50, dr=0.25)
    add_track([(25.60, 6.45), (25.21, 6.06), pt("R602", 1)], 0.30, "F.Cu", "+3V3")
    # J601.1 (+3V3) — via at (19.90, 5.65) strictly right of J601.1 & far from R612.1!
    add_via(19.90, 5.65, "+3V3", sz=0.50, dr=0.25)
    add_track([(19.90, 5.65), pt("J601", 1)], 0.30, "F.Cu", "+3V3")
    # South In2.Cu spine down X=28.89 -> Y=17.55 west to U601.3, then Y=16.85 (0.55mm clear of K2_COIL_N via!)
    add_track([(28.89, 11.00), (28.89, 17.55), (22.15, 17.55), (22.15, 15.10)], 0.35, "In2.Cu", "+3V3")
    # R516.1 (+3V3)
    add_track([(28.89, 11.90), (30.45, 11.90)], 0.35, "In2.Cu", "+3V3")
    add_via(30.45, 11.90, "+3V3", sz=0.50, dr=0.25)
    add_track([(30.45, 11.90), pt("R516", 1)], 0.30, "F.Cu", "+3V3")
    # R604.1 (+3V3) — via at (28.89, 16.80), strictly NORTH of K401_DRV on B.Cu @ Y=17.55!
    add_via(28.89, 16.80, "+3V3", sz=0.50, dr=0.25)
    add_track([(28.89, 16.80), pt("R604", 1)], 0.30, "F.Cu", "+3V3")
    # U601.3 & R601.1 & C609.2 (+3V3)
    add_via(22.15, 15.10, "+3V3", sz=0.50, dr=0.25)
    add_track([pt("U601", 3), (22.90, 14.51), pt("R601", 1), (22.55, 14.70), (22.15, 15.10)], 0.30, "F.Cu", "+3V3")
    add_track([(22.15, 15.10), (22.15, 13.62), pt("C609", 2)], 0.30, "B.Cu", "+3V3")
    # West branch on In2.Cu along Y=16.85 (0.55mm clear of K2_COIL_N via @ 18.95, 17.85!)
    add_track([(22.15, 17.55), (21.45, 16.85), (15.65, 16.85), (15.65, 16.00)], 0.35, "In2.Cu", "+3V3")
    add_via(15.65, 16.00, "+3V3", sz=0.50, dr=0.25)
    add_track([(15.65, 16.00), pt("U602", 5)], 0.30, "F.Cu", "+3V3")
    add_track([(15.65, 16.00), pt("C604", 1)], 0.30, "B.Cu", "+3V3")
    add_track([(15.65, 16.85), (11.35, 16.85), (11.35, 12.42), (12.25, 12.42)], 0.35, "In2.Cu", "+3V3")
    add_via(11.35, 16.00, "+3V3", sz=0.50, dr=0.25)
    add_track([(11.35, 16.00), pt("U603", 5)], 0.30, "F.Cu", "+3V3")
    add_track([(11.35, 16.00), pt("C605", 1)], 0.30, "B.Cu", "+3V3")
    add_via(12.25, 12.42, "+3V3", sz=0.50, dr=0.25)
    add_track([(12.25, 12.42), pt("J602", 1)], 0.30, "F.Cu", "+3V3")

    # ==========================================================================
    # PART 2: TIER-3 SLOW DIGITAL, RELAY COIL PAIRS & CONTROL NETS
    # ==========================================================================

    # 2A. K1_COIL_P / K1_COIL_N (0.30 mm F.Cu direct short drop, >=0.40mm clearance!)
    add_track([pt("U603", 6), (12.35, 18.10), (10.05, 20.40)], 0.30, "F.Cu", "K1_COIL_P")
    add_track([pt("U603", 1), (14.65, 18.10), (16.95, 20.40), pt("K101", 8)], 0.30, "F.Cu", "K1_COIL_N")

    # 2B. K2_COIL_P / K2_COIL_N (0.30 mm tightly coupled parallel pair on B.Cu! ZERO crossings, ZERO inner layers!)
    # K2_COIL_N takes left B.Cu lane X=18.95 -> K102.8 (14.00, 46.10)
    add_track([pt("U602", 1), (18.95, 17.85)], 0.30, "F.Cu", "K2_COIL_N")
    add_via(18.95, 17.85, "K2_COIL_N", sz=0.55, dr=0.30)
    add_track([(18.95, 17.85), (18.95, 48.00), (18.45, 48.50), (14.00, 48.50), (14.00, 48.00)], 0.30, "B.Cu", "K2_COIL_N")
    add_via(14.00, 48.00, "K2_COIL_N", sz=0.55, dr=0.30)
    add_track([(14.00, 48.00), pt("K102", 8)], 0.30, "F.Cu", "K2_COIL_N")
    # K2_COIL_P passes cleanly below K2_COIL_N via on F.Cu -> right B.Cu lane X=19.65 -> K102.1 (21.00, 46.10)
    add_track([pt("U602", 6), (16.65, 18.00), (17.65, 19.00), (19.65, 19.00)], 0.30, "F.Cu", "K2_COIL_P")
    add_via(19.65, 19.00, "K2_COIL_P", sz=0.55, dr=0.30)
    add_track([(19.65, 19.00), (19.65, 47.70), (20.15, 48.20), (21.00, 48.20)], 0.30, "B.Cu", "K2_COIL_P")
    add_via(21.00, 48.20, "K2_COIL_P", sz=0.55, dr=0.30)
    add_track([(21.00, 48.20), pt("K102", 1)], 0.30, "F.Cu", "K2_COIL_P")

    # 2C. ANALOG_EN (0.22 mm along Y=9.92 on B.Cu — extends to 69.25 for U503 jog!)
    add_track([pt("U601", 12), (25.95, 10.70), (26.25, 10.40), pt("R518", 1)], 0.15, "F.Cu", "ANALOG_EN")
    add_via(26.59, 9.92, "ANALOG_EN", sz=0.45, dr=0.25)
    add_track([pt("R518", 1), (26.59, 9.92)], 0.20, "F.Cu", "ANALOG_EN")
    add_track([(26.59, 9.92), (69.25, 9.92)], 0.22, "B.Cu", "ANALOG_EN")
    # U502 & U504 drop straight down on F.Cu from vias @(48.75, 9.85) & @(68.45, 9.85)
    for uref, vx in [("U502", 48.75), ("U504", 68.45)]:
        add_track([(vx, 9.92), (vx, 9.85)], 0.22, "B.Cu", "ANALOG_EN")
        add_via(vx, 9.85, "ANALOG_EN", sz=0.45, dr=0.25)
        add_track([(vx, 9.85), pt(uref, 5)], 0.20, "F.Cu", "ANALOG_EN")
    # U501 & U503 jog east to X=49.55 / 69.25 on B.Cu (dodging +2S_SW vias @ 48.75/68.45, 6.45!)
    for uref, vx, jog_x in [("U501", 48.75, 49.55), ("U503", 68.45, 69.25)]:
        add_track([(jog_x, 9.92), (jog_x, 2.95), (vx, 2.15)], 0.22, "B.Cu", "ANALOG_EN")
        add_via(vx, 2.15, "ANALOG_EN", sz=0.45, dr=0.25)
        add_track([(vx, 2.15), pt(uref, 5)], 0.20, "F.Cu", "ANALOG_EN")

    # 2D. K401_DRV (0.22 mm on B.Cu: passes north of CMP_IN via @ 29.80,15.95, then runs along Y=15.95 strictly clear of +2S_SW via @ 32.75,15.25 & CMP_IN @ Y=16.65!)
    add_track([pt("U601", 9), (25.80, 12.20), (26.08, 12.48), (26.08, 13.58), (26.70, 14.20)], 0.15, "F.Cu", "/05_MCU_Control/K401_DRV")
    add_via(26.70, 14.20, "/05_MCU_Control/K401_DRV", sz=0.45, dr=0.25)
    add_track([(26.70, 14.20), (26.70, 15.15), (30.50, 15.15), (31.30, 15.95), (54.19, 15.95), (54.19, 18.15)], 0.22, "B.Cu", "/05_MCU_Control/K401_DRV")
    add_via(54.19, 18.15, "/05_MCU_Control/K401_DRV", sz=0.45, dr=0.25)
    add_track([(54.19, 18.15), pt("R607", 1)], 0.22, "F.Cu", "/05_MCU_Control/K401_DRV")
    add_track([pt("R607", 2), (55.97, 19.36), pt("K401", 1)], 0.22, "F.Cu", "K401_LED")

    # 2E. CMP_IN (0.22 mm on B.Cu along Y=16.65 strictly BELOW K401_DRV @ Y=15.75 & ABOVE SH1! Behind 330K R421!)
    add_track([pt("U601", 7), (25.00, 13.30), (25.00, 14.80), (26.12, 14.80), pt("R605", 1)], 0.18, "F.Cu", "CMP_IN")
    add_track([pt("R605", 1), (26.12, 16.76), pt("C608", 1), pt("R604", 2)], 0.18, "F.Cu", "CMP_IN")
    add_track([pt("R605", 1), (26.28, 15.95), (29.80, 15.95)], 0.18, "F.Cu", "CMP_IN")
    add_via(29.80, 15.95, "CMP_IN", sz=0.45, dr=0.25)
    r421_2 = pt("R421", 2)
    cmp_v_y = round(r421_2[1] - 1.05, 3)
    add_track([(29.80, 15.95), (30.50, 16.65), (51.25, 16.65), (51.85, 17.25), (51.85, cmp_v_y)], 0.22, "B.Cu", "CMP_IN")
    add_via(51.85, cmp_v_y, "CMP_IN", sz=0.45, dr=0.25)
    add_track([(51.85, cmp_v_y), r421_2], 0.22, "F.Cu", "CMP_IN")

    # 2F. K103_DRV (0.22 mm on B.Cu along Y=17.40 -> R606.1) + K103_LED
    add_track([pt("U601", 8), (25.60, 12.90), (25.60, 14.20)], 0.18, "F.Cu", "/05_MCU_Control/K103_DRV")
    add_via(25.60, 14.20, "/05_MCU_Control/K103_DRV", sz=0.45, dr=0.25)
    add_track([(25.60, 14.20), (25.60, 17.40), (21.69, 17.40), (21.69, 18.10)], 0.22, "B.Cu", "/05_MCU_Control/K103_DRV")
    add_via(21.69, 18.10, "/05_MCU_Control/K103_DRV", sz=0.45, dr=0.25)
    add_track([(21.69, 18.10), pt("R606", 1)], 0.22, "F.Cu", "/05_MCU_Control/K103_DRV")
    add_track([pt("R606", 2), (23.47, 19.66), pt("K103", 1)], 0.22, "F.Cu", "K103_LED")

    # 2G. Zone E Local Digital Fanouts (ZERO crossings!)
    # K1_SET, K1_RST, K2_SET on F.Cu; K2_RST hops cleanly via B.Cu along Y=16.05!
    add_track([pt("U601", 28), (20.70, 13.40), (14.00, 13.40), (12.35, 15.05)], 0.18, "F.Cu", "K1_SET")
    add_track([pt("U601", 1),  (21.90, 13.65), (21.60, 13.95), (15.75, 13.95), (14.65, 15.05)], 0.18, "F.Cu", "K1_RST")
    add_track([pt("U601", 2),  (22.40, 13.95), (22.05, 14.30), (17.40, 14.30), (16.65, 15.05)], 0.18, "F.Cu", "K2_SET")
    add_track([pt("U601", 6),  (24.40, 13.95)], 0.18, "F.Cu", "K2_RST")
    add_via(24.40, 13.95, "K2_RST", sz=0.45, dr=0.25)
    add_track([(24.40, 13.95), (24.40, 15.50), (23.85, 16.05), (20.10, 16.05), (19.70, 15.65), (19.70, 15.05)], 0.18, "B.Cu", "K2_RST")
    add_via(19.70, 15.05, "K2_RST", sz=0.45, dr=0.25)
    add_track([(19.70, 15.05), pt("U602", 3)], 0.18, "F.Cu", "K2_RST")

    # UART_DE, UART_TX, UART_RX -> J602 (stepping UP at X=18.60 cleanly clear of J602.6 NC @ 16.84, 9.88!)
    add_track([pt("U601", 23), (20.90, 10.20), (20.60, 9.90), pt("R611", 1)], 0.18, "F.Cu", "/05_MCU_Control/UART_DE")
    add_track([pt("R611", 2), (18.60, 9.90), (18.60, 9.00), (13.24, 9.00), pt("J602", 5)], 0.18, "F.Cu", "Net-(J602-Pin_5)")
    add_track([pt("U601", 26), (20.90, 11.70), (20.40, 11.20), pt("R609", 1)], 0.18, "F.Cu", "/05_MCU_Control/UART_TX")
    add_track([pt("R609", 2), pt("J602", 4)], 0.18, "F.Cu", "Net-(J602-Pin_4)")
    add_track([pt("U601", 27), (20.90, 12.20), (20.60, 12.50), pt("R610", 2)], 0.18, "F.Cu", "/05_MCU_Control/UART_RX")
    add_track([pt("R610", 1), (18.55, 12.50)], 0.18, "F.Cu", "Net-(J602-Pin_3)")
    add_via(18.55, 12.50, "Net-(J602-Pin_3)", sz=0.45, dr=0.25)
    add_track([(18.55, 12.50), (15.50, 12.50), (14.85, 11.85), (14.85, 11.15)], 0.18, "B.Cu", "Net-(J602-Pin_3)")
    add_via(14.85, 11.15, "Net-(J602-Pin_3)", sz=0.45, dr=0.25)
    add_track([(14.85, 11.15), pt("J602", 3)], 0.18, "F.Cu", "Net-(J602-Pin_3)")

    # SWCLK, SWDIO, NRST -> J601 (zero crossings! NRST uses empty In2.Cu corridor inside Zone E!)
    add_track([pt("U601", 21), (21.90, 8.20), (22.11, 7.99), pt("R613", 2)], 0.18, "F.Cu", "/05_MCU_Control/SWCLK")
    add_track([pt("R613", 1), (21.09, 6.65)], 0.18, "F.Cu", "Net-(J601-Pin_2)")
    add_via(21.09, 6.65, "Net-(J601-Pin_2)", sz=0.45, dr=0.25)
    add_track([(21.09, 6.65), (17.75, 6.65)], 0.18, "B.Cu", "Net-(J601-Pin_2)")
    add_via(17.75, 6.65, "Net-(J601-Pin_2)", sz=0.45, dr=0.25)
    add_track([(17.75, 6.65), pt("J601", 2)], 0.18, "F.Cu", "Net-(J601-Pin_2)")

    add_track([pt("U601", 20), (22.40, 8.55), (22.75, 8.20), (22.90, 8.20)], 0.18, "F.Cu", "/05_MCU_Control/SWDIO")
    add_via(22.90, 8.20, "/05_MCU_Control/SWDIO", sz=0.45, dr=0.25)
    add_track([(22.90, 8.20), (22.65, 8.45), (20.01, 8.45)], 0.18, "B.Cu", "/05_MCU_Control/SWDIO")
    add_via(20.01, 8.45, "/05_MCU_Control/SWDIO", sz=0.45, dr=0.25)
    add_track([(20.01, 8.45), pt("R612", 2)], 0.18, "F.Cu", "/05_MCU_Control/SWDIO")
    add_track([pt("R612", 1), (16.50, 7.60), pt("J601", 3)], 0.18, "F.Cu", "Net-(J601-Pin_3)")

    add_track([pt("U601", 5), (23.90, 14.49), pt("R601", 2), pt("C603", 1), (24.08, 16.75)], 0.18, "F.Cu", "/05_MCU_Control/NRST")
    add_via(24.08, 16.75, "/05_MCU_Control/NRST", sz=0.45, dr=0.25)
    add_track([(24.08, 16.75), (23.60, 16.27), (23.60, 7.60), (14.00, 7.60), (14.00, 6.95)], 0.18, "In2.Cu", "/05_MCU_Control/NRST")
    add_via(14.00, 6.95, "/05_MCU_Control/NRST", sz=0.45, dr=0.25)
    add_track([(14.00, 6.95), pt("J601", 5)], 0.18, "F.Cu", "/05_MCU_Control/NRST")

    # BTN_MODE, LED_STAT, LED_ERR, NBAT_ADC, BAT_ADC (zero crossings, clean pad clearances!)
    add_track([pt("U601", 15), (24.90, 7.20), (24.19, 6.49), pt("R602", 2), (24.19, 4.94), (23.33, 4.08)], 0.18, "F.Cu", "/05_MCU_Control/BTN_MODE")
    add_track([pt("R602", 2), (24.90, 4.89), (25.61, 4.89), pt("C610", 2), (27.48, 4.44), (27.48, 4.08)], 0.18, "F.Cu", "/05_MCU_Control/BTN_MODE")

    # LED_STAT drops cleanly to B.Cu at (25.40, 7.40) -> Y=6.80 -> via (29.40, 5.51) -> R603.1!
    add_track([pt("U601", 14), (25.40, 7.40)], 0.16, "F.Cu", "/05_MCU_Control/LED_STAT")
    add_via(25.40, 7.40, "/05_MCU_Control/LED_STAT", sz=0.45, dr=0.25)
    add_track([(25.40, 7.40), (26.00, 6.80), (28.80, 6.80), (29.40, 6.20), (29.40, 5.51)], 0.18, "B.Cu", "/05_MCU_Control/LED_STAT")
    add_via(29.40, 5.51, "/05_MCU_Control/LED_STAT", sz=0.45, dr=0.25)
    add_track([(29.40, 5.51), pt("R603", 1)], 0.18, "F.Cu", "/05_MCU_Control/LED_STAT")
    add_track([pt("R603", 2), pt("D601", 2)], 0.22, "F.Cu", "Net-(D601-A)")

    # LED_ERR angles up early at (25.82, 10.20)->(26.05, 9.97), jogs south at Y=9.10 under +3V3 via @(27.25, 8.15), via @(32.75, 5.70)!
    add_track([pt("U601", 13), (25.82, 10.20), (26.05, 9.97), (26.05, 7.90)], 0.15, "F.Cu", "/05_MCU_Control/LED_ERR")
    add_via(26.05, 7.90, "/05_MCU_Control/LED_ERR", sz=0.45, dr=0.25)
    add_track([(26.05, 7.90), (26.05, 8.85), (26.30, 9.10), (28.90, 9.10), (32.30, 5.70), (32.75, 5.70)], 0.18, "B.Cu", "/05_MCU_Control/LED_ERR")
    add_via(32.75, 5.70, "/05_MCU_Control/LED_ERR", sz=0.45, dr=0.25)
    add_track([(32.75, 5.70), (32.56, 5.51), pt("R608", 1)], 0.18, "F.Cu", "/05_MCU_Control/LED_ERR")
    add_track([pt("R608", 2), pt("D602", 2)], 0.22, "F.Cu", "Net-(D602-A)")

    # NBAT_ADC turns at X=26.02 -> >=0.35mm clear of ANALOG_EN & >=0.160mm clear of R518/C566.2!
    add_track([pt("U601", 11), (26.02, 11.20), (26.265, 10.955), (27.25, 10.955), (27.58, 11.285),
               pt("C566", 1), (28.29, 11.50), pt("R516", 2), pt("R517", 1)], 0.15, "F.Cu", "NBAT_ADC")
    # BAT_ADC turns at X=25.95 -> >=0.310mm clear of K401_DRV & >=0.165mm clear of C566.2/C504.2!
    add_track([pt("U601", 10), (25.95, 11.70), (26.30, 12.05), (27.25, 12.05), (27.58, 12.38),
               pt("C504", 1), (27.58, 13.55), (28.13, 14.10), pt("R510", 1), pt("R509", 2)], 0.15, "F.Cu", "BAT_ADC")

    # Append all Stage 4 segments & vias
    root.extend(items)
    seg_cnt = sum(1 for x in items if str(x[0]) == "segment")
    via_cnt = sum(1 for x in items if str(x[0]) == "via")
    print(f"Added Stage 4 handcrafted Tier-2/3 routes: {seg_cnt} segments, {via_cnt} vias.")

    # 2. Add direct F.Cu GND fanout vias for Zone D/E & power-decap SMD GND pads
    add_top_strip_gnd_fanouts(root, obs, fps, all_no_via_polys, ldo_specs)

    # 3. Add Stage 3 collision-aware GND stitching vias (dodging ALL Stage 4 tracks & vias!)
    s3.add_stitching_vias(root, obs, fps, all_no_via_polys, ldo_specs)

    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write(sp.dump_sexp(root) + "\n")

    # 4. Refill all copper zones natively with KiCad 10 ZONE_FILLER!
    fill_code = (
        "import pcbnew, sys; "
        "b = pcbnew.LoadBoard(sys.argv[1]); "
        "f = pcbnew.ZONE_FILLER(b); "
        "ok = f.Fill(b.Zones()); "
        "b.Save(sys.argv[1]); "
        "print('pcbnew ZONE_FILLER ok:', ok)"
    )
    res = subprocess.run([KICAD_PYTHON, "-c", fill_code, pcb_path], capture_output=True, text=True)
    print(res.stdout.strip())
    if res.returncode != 0:
        print("ZONE_FILLER stderr:", res.stderr)
        raise RuntimeError("Zone filler failed!")


if __name__ == "__main__":
    run_stage4(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PCB)
