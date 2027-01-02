"""
Stage 4B Handcrafted Deterministic Tier-1 Analog & RF Full-Board Router
JFE2140 LNA v15 — Scheme A (88.0 x 62.0 mm, 4-Layer JLC04161H-7628)

STRICTLY OBEYS lna-pcb-layout HARD RULES:
  * ZERO AUTOROUTER — 100% explicit handcrafted analog/RF coordinates!
  * ZERO non-GND tracks on L2 (In1.Cu) — solid unbroken analog GND plane!
  * EXACT TRANSLATIONAL CLONE (dY = +19.20 mm) of FE_CH1 -> FE_CH2 (0.000 mm mismatch)!
  * 800 MHz U404 (OPA843): 0.34 mm 50-ohm F.Cu microstrip to J403, minimal-parasitic feedback
    strictly over U404_L2L3_VOID, single direct vertical via to D402.
  * Preserves ALL user manual placements (C412/C416/C419/R413/C509/C517, Zone A, C422/C423),
    applying only 3 micro-rotations on non-polarized 0402 passives (R418 180->0, C202/C302 -90->+90
    at +1.68mm Y) so VO_M/OUT_CH >= 0.60mm anti-positive-feedback clearance & U404 feedback have ZERO crossings!
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage2_schemeA_place as sp
import stage3_zones_keepouts as s3
import stage4_hybrid_preroute as s4

REPO_ROOT    = r"c:\Projects\JEF2140_Noise_Ampilfer"
DEFAULT_PCB  = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_pcb")
KICAD_PYTHON = r"C:\Program Files\KiCad\10.0\bin\python.exe"
X0, Y0 = sp.X0, sp.Y0


def apply_micro_rotations(pcb_path):
    """Apply 3 non-polarized 0402 micro-adjustments for zero-crossing RF feedback & >=0.60mm VO_M/OUT clearance."""
    root = sp.parse_sexp(open(pcb_path, "r", encoding="utf-8").read())
    updates = {
        # R418 (100R 0402): rot 180->0 puts Pin1(D402-A) directly below R417.1 -> 1.20mm straight vertical drop, 0 crossings!
        "R418": (77.75, 56.00, 0.0),
        # C202 & C302 (3.9pF 0402, exact +19.20mm clone): rot -90->+90 at Y=31.30/50.50 puts OUT_CH on top & VO_M on bottom
        # so VO_M bridges cleanly under U201/U301 with >=0.85mm clearance to U201.1/U301.1 & C202.2/C302.2!
        "C202": (46.72, 31.30, 90.0),
        "C302": (46.72, 50.50, 90.0),
    }
    for fp in sp.get_children(root, "footprint"):
        ref = sp.get_fp_ref(fp)
        if ref in updates:
            nx, ny, nang = updates[ref]
            at = sp.get_child(fp, "at")
            at[1] = sp.Atom(sp.fmt_num(X0 + nx))
            at[2] = sp.Atom(sp.fmt_num(Y0 + ny))
            if len(at) >= 4:
                at[3] = sp.Atom(sp.fmt_num(nang))
            else:
                at.append(sp.Atom(sp.fmt_num(nang)))
    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write(sp.dump_sexp(root) + "\n")


def add_all_analog_gnd_fanouts(root, obs, fps, all_no_via_polys, ldo_specs):
    """Connect ALL remaining F.Cu SMD GND pads across Zone A/B/C (plus U603.2) cleanly into L2 In1.Cu GND!"""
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

    # Explicit clean GND vias for U603.2, C566.2, K103.3, R105.2, R107.2, R212.2, C207.2, R302.2, C217/218/317/318, U403.3, C431.2!
    def push_gnd(ax, ay, vx, vy, w=0.22, sz=0.45, dr=0.25):
        sg = s4.seg(ax, ay, vx, vy, w, "F.Cu", "GND")
        if sg is not None:
            root.append(sg)
            segs_list.append((ax, ay, vx, vy, w, "F.Cu", "GND"))
        root.append(s4.via(vx, vy, "GND", size=sz, drill=dr))
        vias_list.append((vx, vy, 0.5*sz, "GND"))

    push_gnd(14.65, 16.00, 13.85, 16.00, w=0.22, sz=0.45, dr=0.25)  # U603.2 -> under U603 body
    push_gnd(26.62, 11.50, 26.48, 11.50, w=0.16, sz=0.45, dr=0.25)  # C566.2 -> >=0.24mm clear of NBAT_ADC & BAT_ADC
    push_gnd(26.62, 12.60, 26.85, 13.30, w=0.18, sz=0.45, dr=0.25)  # C504.2 -> grounds C504.2 island directly into L2 GND!
    push_gnd(25.10, 15.79, 25.00, 16.30, w=0.20, sz=0.45, dr=0.25)  # R605.2/C608.2 -> grounds poly 3 (>=0.26mm clear of K103_DRV!)
    # U601.4 -> straight north into U601 body (zero grazing U601.3!) then left to via @(22.75, 11.20) grounding poly 5!
    root.append(s4.seg(23.40, 13.14, 23.40, 12.10, 0.20, "F.Cu", "GND"))
    push_gnd(23.40, 12.10, 22.75, 11.20, w=0.20, sz=0.45, dr=0.25)
    # K103.3 -> straight F.Cu bar up to K103.2 (already grounded!)
    sg_k103 = s4.seg(20.93, 26.70, 20.93, 20.70, 0.25, "F.Cu", "GND")
    root.append(sg_k103); segs_list.append((20.93, 26.70, 20.93, 20.70, 0.25, "F.Cu", "GND"))
    push_gnd(21.60, 32.10, 23.15, 32.10, w=0.25, sz=0.45, dr=0.25)  # R105.2
    push_gnd(23.95, 43.62, 23.95, 44.75, w=0.25, sz=0.45, dr=0.25)  # R107.2
    push_gnd(37.79, 20.80, 36.75, 20.80, w=0.22, sz=0.45, dr=0.25)  # R212.2
    push_gnd(41.50, 22.38, 42.55, 22.38, w=0.22, sz=0.45, dr=0.25)  # C207.2 (1.22mm north of KP_FE1_VO!)
    push_gnd(37.79, 40.00, 36.75, 40.00, w=0.22, sz=0.45, dr=0.25)  # R312.2 (cloned!)
    push_gnd(41.50, 41.58, 42.55, 41.58, w=0.22, sz=0.45, dr=0.25)  # C307.2 (cloned!)
    push_gnd(38.92, 31.35, 38.92, 30.25, w=0.22, sz=0.45, dr=0.25)  # R202.2 (cloned! 0.63mm north of -6V_FE_FILT!)
    push_gnd(38.92, 50.55, 38.92, 49.45, w=0.22, sz=0.45, dr=0.25)  # R302.2 (cloned! 0.63mm north of -6V_FE_FILT!)
    for y_c17, y_c18 in [(37.36, 38.33), (56.56, 57.53)]:
        sg_c = s4.seg(35.24, y_c17, 35.24, y_c18, 0.25, "F.Cu", "GND")
        root.append(sg_c); segs_list.append((35.24, y_c17, 35.24, y_c18, 0.25, "F.Cu", "GND"))
        push_gnd(35.24, round(0.5*(y_c17+y_c18), 3), 36.35, round(0.5*(y_c17+y_c18), 3), w=0.25, sz=0.45, dr=0.25)
    push_gnd(65.72, 51.94, 64.55, 51.94, w=0.22, sz=0.45, dr=0.25)  # U403.3
    push_gnd(73.28, 31.81, 74.05, 31.81, w=0.22, sz=0.45, dr=0.25)  # C431.2 (cleanly west of Net-(C430-Pad1) @ X=74.85!)

    def net_clr(net):
        if net in ("VIN_INT", "/01_Input_Protect/VIN_AC", "/01_Input_Protect/VIN_AC_ISO",
                   "/01_Input_Protect/VIN_DIRECT", "Net-(Q201-Pad4)", "Net-(Q301-Pad4)"):
            return 0.52
        if "COIL" in net:
            return 0.46
        if any(k in net for k in ("VO_M", "VO_P", "B3_INP", "D402-A", "U403A--")):
            return 0.36
        if "2S_" in net or "F50" in net:
            return 0.30
        if any(k in net for k in ("6V_", "5V_", "+3V3", "J403")):
            return 0.28
        return 0.22

    def clear_for_via(vx, vy, stub_x, stub_y, vr=0.225):
        if vx < 0.90 or vx > sp.BW - 0.90 or vy < 0.90 or vy > sp.BH - 0.90:
            return False
        for poly in all_no_via_polys:
            if s3.point_in_poly(vx, vy, poly):
                return False
        for ex, ey, er, enet in vias_list:
            req = 0.60 if enet == "GND" else (er + vr + net_clr(enet))
            if math.hypot(vx - ex, vy - ey) < req:
                return False
        for x1, y1, x2, y2, w, lay, snet in segs_list:
            if snet == "GND":
                continue
            clr = net_clr(snet)
            if s3._pt_seg_dist(vx, vy, x1, y1, x2, y2) < vr + 0.5*w + clr:
                return False
            if lay == "F.Cu":
                for t in (0.20, 0.40, 0.60, 0.80):
                    mx = stub_x + t * (vx - stub_x)
                    my = stub_y + t * (vy - stub_y)
                    if s3._pt_seg_dist(mx, my, x1, y1, x2, y2) < 0.11 + 0.5*w + clr:
                        return False
        for px, py, pr, net, is_pth, ref in obs:
            d = math.hypot(vx - px, vy - py)
            if is_pth:
                if d < pr + vr + 0.36:
                    return False
            elif net == "GND":
                if abs(px - stub_x) < 0.05 and abs(py - stub_y) < 0.05:
                    if d < 0.42:
                        return False
                elif d < pr + vr + 0.08:
                    return False
            else:
                req = pr + vr + max(0.28, net_clr(net) - 0.04)
                if d < req:
                    return False
                for t in (0.30, 0.55, 0.80):
                    mx = stub_x + t * (vx - stub_x)
                    my = stub_y + t * (vy - stub_y)
                    if math.hypot(mx - px, my - py) < pr + 0.11 + max(0.24, net_clr(net) - 0.06):
                        return False
        return True

    # Already-connected GND pads (via existing F.Cu GND tracks or top-strip pour)
    already_gnd_pts = [(x1, y1) for x1, y1, x2, y2, w, l, n in segs_list if n == "GND" and l == "F.Cu"]
    already_gnd_pts += [(x2, y2) for x1, y1, x2, y2, w, l, n in segs_list if n == "GND" and l == "F.Cu"]

    added = 0
    for fp in sp.get_children(root, "footprint"):
        ref = sp.get_fp_ref(fp)
        if str(sp.get_child(fp, "layer")[1]) != "F.Cu":
            continue
        # Skip SMAs (already have 4 launch vias in GND tabs) and SH1 (PTH)
        if ref in ("J101", "J102", "J401", "J402", "J403", "SH1", "U501", "U502", "U503", "U504"):
            continue
        at = sp.get_child(fp, "at")
        fx, fy = float(at[1]), float(at[2])
        fang = float(at[3]) if len(at) >= 4 else 0.0
        rad = math.radians(fang); ca, sa = math.cos(rad), math.sin(rad)
        for p in sp.get_children(fp, "pad"):
            if str(p[2]) != "smd":
                continue
            nn = sp.get_child(p, "net")
            if not (nn and str(nn[-1]) == "GND"):
                continue
            pat = sp.get_child(p, "at")
            lx, ly = float(pat[1]), float(pat[2])
            ax = round(fx + lx*ca + ly*sa - X0, 3)
            ay = round(fy - lx*sa + ly*ca - Y0, 3)
            # Only handle Zone A/B/C (Y >= 18) here since Top Strip is handled by L1_TOP_STRIP_GND
            if ay < 18.0:
                continue
            if any(math.hypot(ax - gx, ay - gy) < 0.20 for gx, gy in already_gnd_pts):
                continue
            placed = False
            for r_off in (0.80, 0.95, 1.15, 1.35, 1.60, 1.90):
                for ang_deg in (0, 90, 180, 270, 45, 135, 225, 315, 30, 60, 120, 150, 210, 240, 300, 330):
                    a = math.radians(ang_deg)
                    vx, vy = round(ax + r_off * math.cos(a), 3), round(ay + r_off * math.sin(a), 3)
                    if clear_for_via(vx, vy, ax, ay, vr=0.225):
                        push_gnd(ax, ay, vx, vy, w=0.22, sz=0.45, dr=0.25)
                        already_gnd_pts.append((ax, ay))
                        added += 1
                        placed = True
                        break
                if placed:
                    break
            if not placed:
                print(f"  WARNING: could not auto-place GND fanout via for {ref}.{p[1]} @({ax:.2f},{ay:.2f})")
    print(f"Added {added} direct analog-domain F.Cu GND fanout vias (+ U603.2).")
    return added


def run_full_board_route(pcb_path=DEFAULT_PCB):
    # 0. Apply 3 non-polarized 0402 micro-rotations (preserving ALL user edits on C412/C416/C419/R413/C509/C517!)
    apply_micro_rotations(pcb_path)

    # 1. Run Stage 3 zones + Stage 4 Tier-2/3 handcrafted routes WITHOUT stitching vias / zone fill yet!
    obs, fps, all_no_via_polys, ldo_specs = s3.run_stage3(pcb_path, fill_zones=False, place_vias=False)
    # Run Stage 4 Tier-2/3 router (we reuse s4.run_stage4 up to before stitching/fill by calling a clean inner helper,
    # OR simply call s4.run_stage4 then append Tier-1 tracks & re-add stitching vias cleanly!)
    s4.run_stage4(pcb_path)

    # Reload PCB, strip Stage 3 stitching vias temporarily so they re-dodge BOTH Tier-2/3 AND Tier-1 tracks!
    root = sp.parse_sexp(open(pcb_path, "r", encoding="utf-8").read())
    # Keep ALL Stage 4 non-GND tracks/vias + Stage 4 Top-Strip F.Cu GND fanouts; remove standalone 0.60mm stitching vias
    new_root = [root[0]]
    for c in root[1:]:
        if isinstance(c, list) and c and str(c[0]) == "via":
            nn = sp.get_child(c, "net")
            sz = float(sp.get_child(c, "size")[1])
            if nn and str(nn[-1]) == "GND" and abs(sz - 0.60) < 0.01:
                continue  # will regenerate collision-aware stitching vias after Tier-1!
        new_root.append(c)
    root[:] = new_root

    P = s4.load_pad_map(root)
    def pt(ref, pin):
        x, y, _, _ = P[(ref, str(pin))]
        return (x, y)

    items = []
    def add_track(pts, w, lay, net):
        items.extend(s4.poly_track(pts, w, lay, net))
    def add_via(x, y, net, sz=0.45, dr=0.25):
        items.append(s4.via(x, y, net, size=sz, drill=dr))

    # ==========================================================================
    # PRIORITY 1: ZONE C — 800 MHz DANGER ZONE (U404 OPA843 + J403 + U403)
    # ==========================================================================
    # 1.1 OUT_10M 50-ohm F.Cu microstrip (0.34 mm, ZERO vias, solid L2 GND!)
    add_track([pt("R419", 2), (82.33, 50.00), pt("J403", 1)], 0.34, "F.Cu", "Net-(J403-In)")

    # 1.2 U404.6 (OUT) -> R419.1 & R417.2 (0.20 mm F.Cu over U404_L2L3_VOID!)
    add_track([pt("U404", 6), (81.58, 51.94), pt("R419", 1)], 0.20, "F.Cu", "Net-(R417-Pad2)")
    add_track([pt("U404", 6), (78.26, 51.94), pt("R417", 2)], 0.20, "F.Cu", "Net-(R417-Pad2)")

    # 1.3 U404.2 (IN-) -> D402.1/2 (1 direct short via to B.Cu!) + R417.1 + R418.1 (straight 1.20 mm vertical drop!)
    add_track([pt("U404", 2), (77.24, 50.66), pt("R417", 1), pt("R418", 1)], 0.20, "F.Cu", "Net-(D402-A)")
    add_via(76.45, 50.66, "Net-(D402-A)", sz=0.45, dr=0.25)
    add_track([(76.45, 50.66), (76.01, 50.22), pt("D402", 2), pt("D402", 1)], 0.20, "B.Cu", "Net-(D402-A)")

    # 1.4 B3_INP: R416.2 -> bend at 73.25 (>=0.35mm clear of R416.1 AND >=0.40mm clear of U404.2!) -> U404.3 -> 1 short via to D402.3
    add_track([pt("R416", 2), (73.25, 50.99), (74.19, 51.93), pt("U404", 3), (76.25, 51.93)], 0.20, "F.Cu", "/03_Post_3Branch/B3_INP")
    add_via(76.25, 51.93, "/03_Post_3Branch/B3_INP", sz=0.45, dr=0.25)
    add_track([(76.25, 51.93), (76.12, 51.80), pt("D402", 3)], 0.20, "B.Cu", "/03_Post_3Branch/B3_INP")

    # 1.5 R418.2 (100R) -> C422/C423 (2x470nF C0G, 0.25 mm F.Cu cleanly south of R418.1!)
    add_track([pt("R418", 2), (78.26, 57.05), (75.26, 57.05), pt("C422", 1), pt("C423", 1)], 0.25, "F.Cu", "Net-(C422-Pad1)")

    # 1.6 U403 Buffer
    add_track([pt("U403", 1), pt("U403", 2)], 0.20, "F.Cu", "Net-(U403A--)")
    add_track([pt("R415", 2), (70.67, 53.95), pt("U403", 5)], 0.22, "F.Cu", "Net-(U403B-+)")
    add_track([pt("U403", 7), pt("U403", 6), (72.68, 51.94), pt("R416", 1)], 0.22, "F.Cu", "Net-(U403B--)")

    # ==========================================================================
    # PRIORITY 2: ZONE B — FE_CH1 + EXACT TRANSLATIONAL CLONE (dY=+19.20mm) -> FE_CH2!
    # ==========================================================================
    def route_fe_channel(ch):
        dy = 0.0 if ch == 1 else 19.20
        pfx = f"/FE_CH{ch}/"
        q1, q2, q3, q4 = (f"Q{ch+1}01", f"Q{ch+1}02", f"Q{ch+1}03", f"Q{ch+1}04")
        u1 = f"U{ch+1}01"
        c_prefix = f"{ch+1}"
        c208 = "C208" if ch == 1 else "C219"
        n_q1p4 = f"Net-({q1}-Pad4)"
        n_q2s  = f"Net-({q2}-S)"
        n_q3s  = f"Net-({q3}-S)"
        n_q4b  = f"Net-({q4}-B)"
        n_q4c  = f"Net-({q4}-C)"
        n_q4e  = f"Net-({q4}-E)"
        n_c201 = f"Net-(C{c_prefix}01-Pad1)"
        n_c213 = f"Net-(C{c_prefix}13-Pad1)"
        n_ubp  = f"Net-({u1}B-+)"
        n_ubm  = f"Net-({u1}B--)"
        n_out  = f"OUT_CH{ch}"

        def S(x, y):
            return (round(x, 3), round(y + dy, 3))

        # 2.1 High-Z JFET Gate (0.20 mm F.Cu, >=0.45mm clearance!)
        add_track([pt(f"R{c_prefix}01", 2), pt(q1, 4)], 0.20, "F.Cu", n_q1p4)

        # 2.2 Zero-Parasitic Matched Cascode Nodes: VO_M & VO_P (0.18 mm F.Cu over KP_FE_VO_L2L3!)
        #     VO_M drops down X=43.62 (>=0.50mm clear of U201.3 VO_P, >=0.35mm clear of R205.1!)
        #     and approaches C202.1/C302.1 from straight below (>=0.64mm clear of C202.2/U201.1 OUT_CH!)
        add_track([pt(q2, 1), S(40.80, 24.17), pt(f"R{c_prefix}04", 2), S(42.30, 25.17), S(43.62, 26.49), S(43.62, 29.88), pt(u1, 2)], 0.18, "F.Cu", pfx + "VO_M")
        add_track([pt(u1, 2), S(44.00, 32.35), S(46.72, 32.35), S(46.72, 31.86)], 0.18, "F.Cu", pfx + "VO_M")
        add_track([pt(q3, 1), S(40.95, 26.67), pt(f"R{c_prefix}05", 2), S(42.73, 28.45), pt(u1, 3)], 0.18, "F.Cu", pfx + "VO_P")

        # 2.3 Cascode Gate Bias VG (0.20 mm F.Cu straight between Q202.1 & Q202.2!)
        add_track([pt(f"R{c_prefix}11", 2), pt(f"R{c_prefix}12", 1), pt(f"C{c_prefix}07", 1), S(39.09, 22.67), pt(q2, 3), pt(q3, 3)], 0.20, "F.Cu", pfx + "VG")

        # 2.4 JFET Drains -> Cascode Sources (0.25 mm F.Cu cleanly inside Q201/Q301 body tunnel!)
        add_track([pt(q1, 2), S(35.14, 25.25), S(37.06, 25.25), pt(q2, 2)], 0.25, "F.Cu", n_q2s)
        add_track([pt(q1, 6), S(33.86, 26.67), pt(q3, 2)], 0.25, "F.Cu", n_q3s)

        # 2.5 Tail Collector Q204-C -> Q201.5 & Q201.1 (B.Cu diagonal under Q201, zero crossings!)
        add_track([pt(q4, 3), S(31.60, 29.66), pt(q1, 5), S(32.59, 29.95)], 0.25, "F.Cu", n_q4c)
        add_via(*S(32.59, 29.95), n_q4c, sz=0.45, dr=0.25)
        add_track([S(32.59, 29.95), S(36.41, 26.13), S(36.41, 22.38)], 0.25, "B.Cu", n_q4c)
        add_via(*S(36.41, 22.38), n_q4c, sz=0.45, dr=0.25)
        add_track([S(36.41, 22.38), pt(q1, 1)], 0.25, "F.Cu", n_q4c)

        # 2.6 Feedback Node C201-Pad1 (0.22 mm F.Cu straight vertical spine!)
        add_track([pt(q1, 8), S(36.41, 30.86), pt(f"R{c_prefix}02", 1), pt(f"R{c_prefix}03", 1), S(35.91, 34.42), pt(f"C{c_prefix}01", 1)], 0.22, "F.Cu", n_c201)

        # 2.7 Tail Bias Filter N_TB (100% B.Cu, zero vias!)
        add_track([pt(c208, 1), pt(f"R{c_prefix}08", 1)], 0.20, "B.Cu", pfx + "N_TB")
        add_track([pt(c208, 1), S(43.21, 32.75), pt(f"R{c_prefix}06", 2), pt(f"R{c_prefix}07", 1)], 0.20, "B.Cu", pfx + "N_TB")

        # 2.8 Tail Servo U201B+ (tight C206 local return + 1 short via left of U201.5!)
        add_track([pt(f"C{c_prefix}06", 1), S(40.98, 34.80), S(41.84, 35.66), pt(f"R{c_prefix}08", 2)], 0.20, "B.Cu", n_ubp)
        add_track([S(40.98, 34.80), S(40.55, 35.21)], 0.20, "B.Cu", n_ubp)
        add_via(*S(40.55, 35.21), n_ubp, sz=0.45, dr=0.25)
        add_track([S(40.55, 35.21), pt(u1, 5)], 0.20, "F.Cu", n_ubp)

        # 2.9 Tail Servo HF Loop U201B- (0.15 mm threading dead center X=42.185 between R213.1 & C213.1 -> 0 vias!)
        add_track([pt(u1, 6), S(42.73, 36.15), S(42.185, 36.695), S(42.185, 37.98), pt(f"R{c_prefix}13", 2)], 0.15, "F.Cu", n_ubm)
        add_track([S(42.185, 37.98), pt(f"C{c_prefix}13", 2)], 0.15, "F.Cu", n_ubm)

        # 2.10 Tail Servo Output C213-Pad1 (turns left early at Y=35.90 -> >=0.28mm clear of R209.2!)
        add_track([pt(u1, 7), S(44.00, 35.90), S(43.33, 36.57), S(43.33, 37.99), pt(f"R{c_prefix}09", 1)], 0.15, "F.Cu", n_c213)
        add_track([S(43.33, 37.00), pt(f"C{c_prefix}13", 1)], 0.15, "F.Cu", n_c213)

        # 2.11 Tail Emitter Q204-E (0.22 mm F.Cu passing cleanly south of C201 & north of C217 -> 0 vias!)
        add_track([pt(q4, 2), S(32.55, 35.17), pt(f"R{c_prefix}10", 1), S(33.98, 36.60), S(41.26, 36.60), pt(f"R{c_prefix}13", 1)], 0.22, "F.Cu", n_q4e)

        # 2.12 Tail Base Q204-B (clean direct B.Cu jumper along Y=39.00 -> 45-deg straight into R209.2 via!)
        add_track([pt(q4, 1), S(30.65, 34.80)], 0.20, "F.Cu", n_q4b)
        add_via(*S(30.65, 34.80), n_q4b, sz=0.45, dr=0.25)
        add_track([S(30.65, 34.80), S(30.65, 37.80), S(31.85, 39.00), S(43.07, 39.00), S(45.10, 36.97)], 0.20, "B.Cu", n_q4b)
        add_via(*S(45.10, 36.97), n_q4b, sz=0.45, dr=0.25)
        add_track([S(45.10, 36.97), pt(f"R{c_prefix}09", 2)], 0.20, "F.Cu", n_q4b)

        # 2.13 OUT_CH1/CH2 Local Feedback Return: 100% F.Cu ZERO-VIA straight under U201/U301 belly at Y=33.55!
        #      (0.93mm south of KP_FE_VO_L2L3 -> 100% over solid L2 GND; 0.99mm clear of VO_M; 2.19mm clear of VO_P; 0.56mm clear of U201.5..8!)
        add_track([pt(u1, 1), S(46.16, 30.26), pt(f"C{c_prefix}02", 2), S(48.00, 30.82)], 0.25, "F.Cu", n_out)
        add_track([S(48.00, 30.82), S(48.00, 33.20), S(47.65, 33.55), S(39.12, 33.55), pt(f"R{c_prefix}03", 2), S(38.91, 34.46), pt(f"C{c_prefix}01", 2)], 0.25, "F.Cu", n_out)

    route_fe_channel(1)
    route_fe_channel(2)

    # OUT_CH1 & OUT_CH2 Exit Highways straight through SH1 Right Gates -> Zone C!
    add_track([(48.00, 30.82), (48.99, 29.83), pt("R421", 1), (52.90, 30.88), pt("C401", 1), (52.90, 36.68), pt("C402", 1)], 0.28, "F.Cu", "OUT_CH1")
    add_track([(48.00, 50.02), (49.50, 48.52), (51.18, 48.52), pt("C403", 1), (52.90, 43.12), pt("C404", 1)], 0.28, "F.Cu", "OUT_CH2")

    # ==========================================================================
    # PRIORITY 3: ZONE A — HIGH-Z INPUT PROTECTION (Zero-Stub D103/D104, >=0.45mm!)
    # ==========================================================================
    add_track([pt("J101", 1), (5.40, 29.00), pt("R101", 1)], 0.32, "F.Cu", "/01_Input_Protect/VIN_RAW")
    add_track([pt("J102", 1), pt("R108", 1)], 0.32, "F.Cu", "/01_Input_Protect/VIN_DIR_RAW")
    add_track([pt("R102", 2), (7.95, 25.98), (7.95, 27.87), pt("C101", 1)], 0.22, "F.Cu", "Net-(C101-Pad1)")
    add_track([pt("R101", 2), (5.60, 26.20), (5.60, 23.58), pt("R102", 1), (8.65, 23.58),
               (8.65, 25.80), pt("K101", 3), pt("K101", 6), (18.92, 25.80), pt("R103", 1)], 0.25, "F.Cu", "/01_Input_Protect/VIN_LIM")
    add_track([pt("K101", 4), pt("K101", 5), (18.38, 28.00), pt("R103", 2)], 0.25, "F.Cu", "/01_Input_Protect/VIN_PRE")
    add_track([pt("K101", 4), (10.05, 31.87), pt("C105", 1)], 0.25, "F.Cu", "/01_Input_Protect/VIN_PRE")
    add_track([pt("C106", 1), pt("C105", 1), pt("C104", 1), pt("C103", 1), pt("C102", 1)], 0.25, "F.Cu", "/01_Input_Protect/VIN_PRE")

    # VIN_AC: straight horizontal cap bus + R106.1 + R110.2 + direct B.Cu vias to D101.2 & D102.1
    add_track([pt("C106", 2), pt("C105", 2), pt("C104", 2), pt("C103", 2), pt("C102", 2), (21.57, 35.07), pt("R105", 1)], 0.25, "F.Cu", "/01_Input_Protect/VIN_AC")
    add_track([pt("R106", 1), (8.75, 36.02), pt("C106", 2)], 0.25, "F.Cu", "/01_Input_Protect/VIN_AC")
    add_track([pt("R110", 2), (19.60, 30.14), (19.60, 35.07)], 0.25, "F.Cu", "/01_Input_Protect/VIN_AC")
    for vx, dref, dpin in [(11.75, "D101", 2), (15.50, "D102", 1)]:
        add_track([(vx, 35.07), (vx, 36.05)], 0.25, "F.Cu", "/01_Input_Protect/VIN_AC")
        add_via(vx, 36.05, "/01_Input_Protect/VIN_AC", sz=0.50, dr=0.25)
        add_track([(vx, 36.05), pt(dref, dpin)], 0.25, "B.Cu", "/01_Input_Protect/VIN_AC")

    add_track([pt("K103", 4), (23.66, 26.89), pt("R110", 1)], 0.22, "F.Cu", "Net-(K103-Pad4)")
    add_track([pt("R106", 2), (12.00, 38.50), pt("K102", 5), pt("K102", 4)], 0.22, "F.Cu", "/01_Input_Protect/VIN_AC_ISO")
    # VIN_DIRECT: zero-stub in-line pass through D104.3, going east along Y=44.20 (>1.3mm clear of D104.1 GND!)
    add_track([pt("R108", 2), pt("R109", 1), (10.30, 45.17), pt("D104", 3), (12.70, 44.20), pt("K102", 7), pt("K102", 2)], 0.22, "F.Cu", "/01_Input_Protect/VIN_DIRECT")
    # VIN_INT: zero-stub in-line through D103.3 -> straight through SH1 Left Gate (Y=39.20) -> symmetric Y-split!
    add_track([pt("K102", 6), pt("K102", 3), (21.45, 40.70), pt("D103", 3), (28.35, 39.20), (28.35, 22.52), pt("R201", 1)], 0.20, "F.Cu", "VIN_INT")
    add_track([(28.35, 39.20), (29.60, 40.45), pt("R301", 1)], 0.20, "F.Cu", "VIN_INT")
    add_track([pt("R107", 1), (22.95, 40.97), pt("D103", 3)], 0.20, "F.Cu", "VIN_INT")

    # ==========================================================================
    # PRIORITY 4: ZONE C — SUMMING STAR (VSUM) + U401 (100kHz BW3) + U402 (1MHz)
    # ==========================================================================
    add_track([pt("C402", 2), (55.02, 34.40), pt("C401", 2), (57.35, 33.40), pt("R401", 1)], 0.28, "F.Cu", "/03_Post_3Branch/OUT1_AC")
    add_track([pt("C404", 2), (55.02, 45.80), pt("C403", 2), (57.35, 46.80), pt("R402", 1)], 0.28, "F.Cu", "/03_Post_3Branch/OUT2_AC")
    add_track([pt("K401", 4), (55.97, 27.00), pt("R420", 1)], 0.22, "F.Cu", "Net-(K401-Pad4)")

    # VSUM vertical zero-obstacle spine along X=59.80 (ZERO running under any electrolytic!)
    add_track([pt("R420", 2), (58.33, 31.00), (59.80, 31.00), (59.80, 52.80), (62.00, 55.00), pt("R415", 1)], 0.22, "F.Cu", "/03_Post_3Branch/VSUM")
    add_track([(59.80, 31.00), pt("R404", 1)], 0.22, "F.Cu", "/03_Post_3Branch/VSUM")
    add_track([(59.80, 35.90), pt("R401", 2)], 0.22, "F.Cu", "/03_Post_3Branch/VSUM")
    add_track([pt("R403", 1), (59.80, 39.00), pt("R408", 1)], 0.22, "F.Cu", "/03_Post_3Branch/VSUM")
    add_track([(59.80, 42.10), pt("R402", 2)], 0.22, "F.Cu", "/03_Post_3Branch/VSUM")

    # Branch 1: U401A/B (100kHz 3rd-Order Butterworth -> J401)
    add_track([pt("R404", 2), (64.10, 30.23), pt("U401", 3)], 0.22, "F.Cu", "Net-(U401A-+)")
    add_track([pt("R406", 1), (61.25, 28.05), (61.25, 29.71), pt("C405", 1), (62.95, 29.71), pt("R405", 1), (63.82, 28.96), pt("U401", 2)], 0.22, "F.Cu", "Net-(U401A--)")
    add_track([pt("C405", 2), (62.92, 27.84), pt("R405", 2), (63.44, 27.69), pt("U401", 1),
               (67.80, 27.69), (67.80, 32.25), (69.80, 32.25), (70.71, 33.16), pt("R422", 1)], 0.22, "F.Cu", "Net-(C405-Pad2)")
    add_track([pt("R406", 2), (60.50, 24.67), pt("C409", 1), pt("C406", 1), pt("C407", 1)], 0.35, "F.Cu", "Net-(C406-Pad1)")
    add_track([pt("R422", 2), (74.85, 33.16), (74.85, 30.50), pt("R423", 1), (74.22, 29.50), (73.93, 29.21), pt("C430", 1)], 0.22, "F.Cu", "Net-(C430-Pad1)")
    add_track([pt("U401", 5), (72.01, 31.50), pt("C431", 1), (72.32, 30.76), pt("R423", 2)], 0.22, "F.Cu", "Net-(U401B-+)")
    add_track([pt("U401", 6), pt("U401", 7), (72.10, 28.96), pt("C430", 2), (72.35, 27.90),
               (75.60, 27.90), (79.33, 24.17), pt("R407", 1)], 0.22, "F.Cu", "Net-(U401B--)")
    add_track([pt("C410", 1), (82.10, 27.12), pt("R407", 2), (82.93, 25.00), pt("J401", 1)], 0.32, "F.Cu", "Net-(J401-In)")

    # Branch 2: U402A/B (1MHz -> J402)
    add_track([pt("R408", 2), (63.75, 38.17), (63.75, 37.34), pt("U402", 3)], 0.18, "F.Cu", "Net-(U402A-+)")
    add_track([pt("C411", 1), (61.27, 34.80), pt("R409", 1), (61.95, 36.48), (62.87, 37.40),
               pt("R410", 1), (63.65, 36.67), (64.26, 36.06), pt("U402", 2)], 0.18, "F.Cu", "Net-(U402A--)")
    add_track([pt("C411", 2), (62.92, 34.79), pt("R409", 2)], 0.22, "F.Cu", "Net-(C411-Pad2)")
    add_track([pt("C411", 2), (63.40, 34.45), (63.75, 34.80), pt("U402", 1), (65.33, 33.90), (66.08, 33.15), pt("R411", 1)], 0.22, "F.Cu", "Net-(C411-Pad2)")
    # R410.2 -> ultra-short via -> C415.1 (100nF C0G HF loop!) -> C412.1 (220uF bulk)
    add_track([pt("R410", 2), (60.55, 37.40)], 0.30, "F.Cu", "Net-(C412-Pad1)")
    add_via(60.55, 37.40, "Net-(C412-Pad1)", sz=0.50, dr=0.25)
    add_track([(60.55, 37.40), pt("C415", 1)], 0.35, "B.Cu", "Net-(C412-Pad1)")
    add_track([(60.55, 37.40), (60.55, 39.80), (63.12, 42.37), pt("C412", 1)], 0.35, "B.Cu", "Net-(C412-Pad1)")

    add_track([pt("R411", 2), (67.80, 33.97), (67.80, 38.61), pt("U402", 5)], 0.22, "F.Cu", "Net-(U402B-+)")
    add_track([pt("U402", 6), (71.60, 37.34), (72.22, 37.96), pt("R413", 1)], 0.22, "F.Cu", "Net-(U402B--)")
    add_track([(71.60, 37.34), (71.84, 37.58), pt("R412", 1), (73.24, 37.58), pt("C420", 1)], 0.22, "F.Cu", "Net-(U402B--)")
    # R413.2 -> ultra-short via -> C419.1 (user-moved 100nF C0G HF loop!) -> C416.1 (220uF bulk)
    r413_2 = pt("R413", 2)
    add_track([r413_2, (r413_2[0], 40.30)], 0.30, "F.Cu", "Net-(C416-Pad1)")
    add_via(r413_2[0], 40.30, "Net-(C416-Pad1)", sz=0.50, dr=0.25)
    add_track([(r413_2[0], 40.30), (r413_2[0] - 0.47, 40.77), pt("C419", 1)], 0.35, "B.Cu", "Net-(C416-Pad1)")
    add_track([(r413_2[0], 40.30), (r413_2[0], 41.44), pt("C416", 1)], 0.35, "B.Cu", "Net-(C416-Pad1)")

    add_track([pt("U402", 7), (72.16, 36.06), pt("R412", 2), (73.19, 35.93), pt("C420", 2),
               (74.60, 36.30), (76.63, 38.33), pt("R414", 1)], 0.22, "F.Cu", "Net-(C420-Pad2)")
    add_track([pt("C421", 1), (82.10, 35.38), pt("R414", 2), (82.93, 37.50), pt("J402", 1)], 0.32, "F.Cu", "Net-(J402-In)")

    # Append all Tier-1 segments & vias
    root.extend(items)
    t1_segs = sum(1 for x in items if str(x[0]) == "segment")
    t1_vias = sum(1 for x in items if str(x[0]) == "via")
    print(f"Added Stage 4B handcrafted Tier-1 Analog/RF routes: {t1_segs} segments, {t1_vias} vias.")

    # 2. Refresh obstacle list after micro-rotations & add direct F.Cu GND fanouts for ALL analog SMD GND pads!
    obs2, fps2 = s3.extract_pad_obstacles(root)
    add_all_analog_gnd_fanouts(root, obs2, fps2, all_no_via_polys, ldo_specs)

    # 3. Re-add Stage 3 collision-aware GND stitching vias dodging ALL Tier-1 + Tier-2/3 tracks & vias!
    s3.add_stitching_vias(root, obs2, fps2, all_no_via_polys, ldo_specs)

    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write(sp.dump_sexp(root) + "\n")

    # 4. Natively refill all copper zones with KiCad 10 ZONE_FILLER!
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
    run_full_board_route(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PCB)
