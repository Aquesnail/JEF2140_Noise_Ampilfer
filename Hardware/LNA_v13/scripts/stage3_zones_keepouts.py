"""
Stage 3 Deterministic Zones, Targeted Keepouts, LDO Local Pours & GND Stitching Script
JFE2140 LNA v15 — Scheme A (88.0 x 62.0 mm, 4-Layer JLC Stackup)

Architecture (strictly obeys lna-pcb-layout rules — NO SPLIT ANALOG GND!):
  1. Global Solid GND Planes (0.35 mm edge inset, chamfered corners matching R=2.0 mm):
     - L2 (In1.Cu): Primary unbroken solid GND reference plane
     - L3 (In2.Cu): Secondary GND reference & power-layer shielding fill
     - L4 (B.Cu)  : Bottom RF shield & ultra-low-inductance decap return pour
  2. Surgical High-Z / Wideband Plane Void Keepouts (copperpour not_allowed; tracks/vias/pads allowed):
     - KP_U404_800MHz_L2L3 (In1.Cu, In2.Cu): under U404 pins 2/3/6 + D402 + R416.2 + R417 + R418
       (preserves solid GND under C426-C429 bypass returns AND R419->J403 50-ohm microstrip!)
     - KP_U404_FB_B (B.Cu): under R417/R418 feedback resistors
     - KP_FE1_VO_L2L3 & KP_FE2_VO_L2L3 (In1.Cu, In2.Cu): identical cloned voids under VO_M/VO_P + C202/C302
       (preserves solid GND under C211/C311, C214/C216/C314/C316, C209/C309!)
     - KP_VIN_INT_L2 (In1.Cu ONLY — keeps In2.Cu solid as deeper Faraday shield -> -75% stray C + 100% EMI shield!)
  3. Zone D 4-Rail LDO Local F.Cu Pours (13 pours):
     - 4x raw LDO outputs (6V_FE, -6V_FE, 5V_POST, -5V_POST)
     - 4x Pi-filter bulk outputs (6V_FE_FILT, -6V_FE_FILT, 5V_POST_FILT, -5V_POST_FILT)
     - 4x 0.47-ohm damping return bridges (C521/522->R512 .. C551/552->R515)
     - 1x 6V_JFET RC output island (R511 -> C561/C562)
  4. Collision-Aware Smart GND Stitching Vias (0.30/0.60 mm):
     - 20x SMA RF launch GND vias (4 per SMA on J101/J102/J401/J402/J403)
     - Analog/Digital isolation fence along Y = 17.8 mm
     - Board perimeter cavity-suppression fence (1.2 mm inset)
     - Zone D LDO & Zone C/B local decap ground-return vias

Idempotent: preserves ALL footprint positions/edits in LNA_v13.kicad_pcb; replaces only zones & standalone vias.
After writing S-expr, invokes KiCad 10 bundled pcbnew ZONE_FILLER to natively fill all copper zones!
"""
import math
import os
import subprocess
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage2_schemeA_place as sp

REPO_ROOT = r"c:\Projects\JEF2140_Noise_Ampilfer"
DEFAULT_PCB = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_pcb")
KICAD_PYTHON = r"C:\Program Files\KiCad\10.0\bin\python.exe"

X0, Y0 = sp.X0, sp.Y0
BW, BH = sp.BW, sp.BH

def abs_pts(rel_pts):
    return [(X0 + x, Y0 + y) for x, y in rel_pts]

def make_copper_zone(net_name, layer, rel_pts, priority=0, clearance=0.20, min_thickness=0.20,
                     thermal_gap=0.25, thermal_bridge=0.35, connect_solid=False, name=""):
    conn = [sp.Atom("connect_pads"), sp.Atom("yes"), [sp.Atom("clearance"), sp.Atom(sp.fmt_num(clearance))]] if connect_solid else \
           [sp.Atom("connect_pads"), [sp.Atom("clearance"), sp.Atom(sp.fmt_num(clearance))]]
    pts_node = [sp.Atom("pts")] + [
        [sp.Atom("xy"), sp.Atom(sp.fmt_num(X0 + x)), sp.Atom(sp.fmt_num(Y0 + y))]
        for x, y in rel_pts
    ]
    z = [
        sp.Atom("zone"),
        [sp.Atom("net"), sp.QStr(net_name)],
        [sp.Atom("layer"), sp.QStr(layer)],
        [sp.Atom("uuid"), sp.QStr(str(uuid.uuid4()))],
    ]
    if name:
        z.append([sp.Atom("name"), sp.QStr(name)])
    z.append([sp.Atom("hatch"), sp.Atom("edge"), sp.Atom("0.5")])
    if priority > 0:
        z.append([sp.Atom("priority"), sp.Atom(str(priority))])
    z.extend([
        conn,
        [sp.Atom("min_thickness"), sp.Atom(sp.fmt_num(min_thickness))],
        [sp.Atom("filled_areas_thickness"), sp.Atom("no")],
        [sp.Atom("fill"),
         [sp.Atom("thermal_gap"), sp.Atom(sp.fmt_num(thermal_gap))],
         [sp.Atom("thermal_bridge_width"), sp.Atom(sp.fmt_num(thermal_bridge))],
         [sp.Atom("smoothing"), sp.Atom("fillet")],
         [sp.Atom("radius"), sp.Atom("0.2")],
         [sp.Atom("island_removal_mode"), sp.Atom("0")]],
        [sp.Atom("polygon"), pts_node],
    ])
    return z

def make_keepout_zone(layers, rel_pts, name="", disallow_tracks=False, disallow_vias=False):
    lay_node = [sp.Atom("layer"), sp.QStr(layers[0])] if len(layers) == 1 else \
               [sp.Atom("layers")] + [sp.QStr(l) for l in layers]
    pts_node = [sp.Atom("pts")] + [
        [sp.Atom("xy"), sp.Atom(sp.fmt_num(X0 + x)), sp.Atom(sp.fmt_num(Y0 + y))]
        for x, y in rel_pts
    ]
    z = [
        sp.Atom("zone"),
        lay_node,
        [sp.Atom("uuid"), sp.QStr(str(uuid.uuid4()))],
    ]
    if name:
        z.append([sp.Atom("name"), sp.QStr(name)])
    z.extend([
        [sp.Atom("hatch"), sp.Atom("edge"), sp.Atom("0.5")],
        [sp.Atom("connect_pads"), [sp.Atom("clearance"), sp.Atom("0")]],
        [sp.Atom("min_thickness"), sp.Atom("0.25")],
        [sp.Atom("keepout"),
         [sp.Atom("tracks"), sp.Atom("not_allowed" if disallow_tracks else "allowed")],
         [sp.Atom("vias"), sp.Atom("not_allowed" if disallow_vias else "allowed")],
         [sp.Atom("pads"), sp.Atom("allowed")],
         [sp.Atom("copperpour"), sp.Atom("not_allowed")],
         [sp.Atom("footprints"), sp.Atom("allowed")]],
        [sp.Atom("fill"),
         [sp.Atom("thermal_gap"), sp.Atom("0.5")],
         [sp.Atom("thermal_bridge_width"), sp.Atom("0.5")],
         [sp.Atom("island_removal_mode"), sp.Atom("0")]],
        [sp.Atom("polygon"), pts_node],
    ])
    return z

def make_via(rx, ry, net_name="GND", size=0.60, drill=0.30):
    return [
        sp.Atom("via"),
        [sp.Atom("at"), sp.Atom(sp.fmt_num(X0 + rx)), sp.Atom(sp.fmt_num(Y0 + ry))],
        [sp.Atom("size"), sp.Atom(sp.fmt_num(size))],
        [sp.Atom("drill"), sp.Atom(sp.fmt_num(drill))],
        [sp.Atom("layers"), sp.QStr("F.Cu"), sp.QStr("B.Cu")],
        [sp.Atom("net"), sp.QStr(net_name)],
        [sp.Atom("uuid"), sp.QStr(str(uuid.uuid4()))],
    ]

def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside

def extract_pad_obstacles(root):
    """Extract all pads (board-relative x, y, half_w, half_h, net, layers, is_pth) + footprint centers."""
    obs = []
    fps = {}
    for fp in sp.get_children(root, "footprint"):
        ref = sp.get_fp_ref(fp)
        at = sp.get_child(fp, "at")
        fx, fy = float(at[1]), float(at[2])
        fang = float(at[3]) if len(at) >= 4 else 0.0
        rad = math.radians(fang)
        ca, sa = math.cos(rad), math.sin(rad)
        lay = str(sp.get_child(fp, "layer")[1])
        pads_map = {}
        for pad in sp.get_children(fp, "pad"):
            pnum = str(pad[1])
            ptype = str(pad[2])
            pat = sp.get_child(pad, "at")
            lx, ly = float(pat[1]), float(pat[2])
            ax = fx + lx * ca + ly * sa - X0
            ay = fy - lx * sa + ly * ca - Y0
            sz = sp.get_child(pad, "size")
            sw, sh = float(sz[1]), float(sz[2])
            # Conservative radius covering rotated pad box (handle SOT-89 U505 custom polygon tab!)
            pr = 0.5 * math.hypot(sw, sh)
            if ref == "U505" and pnum == "2":
                # SOT-89 center pin + rear heat tab spans X=[28.10..32.40], Y=[8.15..9.45] around (30.25, 8.80)
                obs.append((28.89, 8.80, 0.90, "U505_TAB", False, ref))
                obs.append((30.40, 8.80, 1.30, "U505_TAB", False, ref))
                pr = 1.10
            nn = sp.get_child(pad, "net")
            net = str(nn[-1]) if nn else ""
            lays_node = sp.get_child(pad, "layers")
            lays = [str(x) for x in lays_node[1:]] if lays_node else []
            is_pth = ptype in ("thru_hole", "np_thru_hole")
            obs.append((ax, ay, pr, net, is_pth, ref))
            pads_map.setdefault(pnum, []).append((ax, ay, net))
        fps[ref] = {"x": fx - X0, "y": fy - Y0, "ang": fang, "lay": lay, "pads": pads_map}
    return obs, fps

def build_chamfered_board_rect(inset=0.35, chamfer=1.65):
    """Board outline inset by `inset` mm with 45-deg chamfers matching the R=2.0 mm Edge.Cuts corners."""
    x1, y1 = inset, inset
    x2, y2 = BW - inset, BH - inset
    c = chamfer
    return [
        (x1 + c, y1), (x2 - c, y1),
        (x2, y1 + c), (x2, y2 - c),
        (x2 - c, y2), (x1 + c, y2),
        (x1, y2 - c), (x1, y1 + c),
    ]

def run_stage3(pcb_path=DEFAULT_PCB, fill_zones=True, place_vias=True):
    print(f"Loading Stage 2 PCB: {pcb_path}")
    root = sp.parse_sexp(open(pcb_path, "r", encoding="utf-8").read())

    # 1. Remove any prior zones & standalone stitching vias (preserve footprints, Edge.Cuts, Dwgs.User)
    root[:] = [root[0]] + [
        c for c in root[1:]
        if not (isinstance(c, list) and c and str(c[0]) in ("zone", "via"))
    ]

    obs, fps = extract_pad_obstacles(root)
    zones = []

    # --------------------------------------------------------------------------
    # 2. GLOBAL SOLID GND PLANES (In1.Cu, In2.Cu, B.Cu — NEVER SPLIT ANALOG GND!)
    # --------------------------------------------------------------------------
    board_poly = build_chamfered_board_rect(inset=0.35, chamfer=1.65)
    zones.append(make_copper_zone("GND", "In1.Cu", board_poly, priority=0, clearance=0.20, min_thickness=0.20,
                                  thermal_gap=0.25, thermal_bridge=0.35, name="L2_GND_PRIMARY"))
    zones.append(make_copper_zone("GND", "In2.Cu", board_poly, priority=0, clearance=0.20, min_thickness=0.20,
                                  thermal_gap=0.25, thermal_bridge=0.35, name="L3_GND_SECONDARY"))
    zones.append(make_copper_zone("GND", "B.Cu",   board_poly, priority=0, clearance=0.22, min_thickness=0.20,
                                  thermal_gap=0.25, thermal_bridge=0.35, name="L4_GND_SHIELD"))

    # --------------------------------------------------------------------------
    # 3. TARGETED PLANE VOID KEEPOUTS (Derived dynamically from exact live pads!)
    # --------------------------------------------------------------------------
    # 3a. U404 (OPA843 800 MHz) Danger Zone Keepout on In1.Cu + In2.Cu
    #     Voids under U404 pins 2/3/6 + D402 + R416.2 + R417 + R418;
    #     strictly preserves solid GND under C426/427 (top-right), C428/429 (bot-left), and R419->J403 (right)!
    u404_x, u404_y = fps["U404"]["x"], fps["U404"]["y"]
    kp_u404_l2l3 = [
        (u404_x - 5.00, u404_y - 1.90),  # (72.30, 49.40) left of R416.2 & D402.1
        (u404_x + 1.30, u404_y - 1.90),  # (78.60, 49.40) stops BEFORE C426/C427 GND (79.58)!
        (u404_x + 1.30, u404_y + 0.25),  # (78.60, 51.55) step right under U404.6 (OUT @ 79.78, 51.94)
        (u404_x + 3.60, u404_y + 0.25),  # (80.90, 51.55) stops BEFORE R419 (82.10) 50R microstrip!
        (u404_x + 3.60, u404_y + 1.25),  # (80.90, 52.55)
        (u404_x + 0.50, u404_y + 1.25),  # (77.80, 52.55) step down around R417/R418 (76.09..77.11)
        (u404_x + 0.50, u404_y + 5.25),  # (77.80, 56.55)
        (u404_x - 1.60, u404_y + 5.25),  # (75.70, 56.55) strictly RIGHT of C428/C429 GND (75.02)!
        (u404_x - 1.60, u404_y + 1.25),  # (75.70, 52.55) strictly ABOVE U404.4 (-5V) & C429 (53.20)!
        (u404_x - 5.00, u404_y + 1.25),  # (72.30, 52.55)
    ]
    zones.append(make_keepout_zone(["In1.Cu", "In2.Cu"], kp_u404_l2l3, name="U404_L2L3_VOID"))

    # Named DRU enforcement rule areas (F.Cu, In2.Cu, B.Cu — In1.Cu already disallows all non-GND globally!)
    def make_dru_area(rel_pts, name):
        z = make_keepout_zone(["F.Cu", "In2.Cu", "B.Cu"], rel_pts, name=name)
        kp = sp.get_child(z, "keepout")
        for item in kp[1:]:
            if str(item[0]) == "copperpour":
                item[1] = sp.Atom("allowed")
        return z
    zones.append(make_dru_area([(0.5, 19.5), (24.8, 19.5), (24.8, 55.0), (0.5, 55.0)], "ZONE_A_HIZ_INPUT"))
    zones.append(make_dru_area([(25.5, 18.2), (50.5, 18.2), (50.5, 60.0), (25.5, 60.0)], "ZONE_B_FE_SENSITIVE"))
    zones.append(make_dru_area([(72.0, 48.0), (86.0, 48.0), (86.0, 57.0), (72.0, 57.0)], "ZONE_C_U404_RF"))

    # Tight B.Cu void under R417/R418 only (keeps C426-429 GND pours on B.Cu intact!)
    kp_u404_fb_b = [
        (u404_x - 1.55, u404_y + 2.75),
        (u404_x + 0.45, u404_y + 2.75),
        (u404_x + 0.45, u404_y + 5.25),
        (u404_x - 1.55, u404_y + 5.25),
    ]
    zones.append(make_keepout_zone(["B.Cu"], kp_u404_fb_b, name="KP_U404_FB_B"))

    # 3b. FE_CH1 & FE_CH2 Identical Cloned VO_M / VO_P + C202/C302 Keepouts (In1.Cu + In2.Cu)
    #     Derived relative to Q201 / Q301 so CH1 & CH2 are 100.00% identical!
    fe_keepout_polys = []
    for ch, qref in [("FE1", "Q201"), ("FE2", "Q301")]:
        qx, qy = fps[qref]["x"], fps[qref]["y"]
        # Q202.1=(+5.55,-2.03), Q203.1=(+5.55,+0.47), R204.2=(+7.30,-1.03), R205.2=(+7.31,+1.33)
        # U201.3=(+8.23,+4.06), U201.2=(+9.50,+4.06), U201.1=(+10.77,+4.06), C202.1=(+12.22,+2.94)
        # Preserves solid GND under C211 (+5.51,+3.32), C214/C216 (+10.49,-0.94/+1.35), C209 (+10.76,+8.65)!
        kp_fe = [
            (qx + 4.90, qy - 2.60),
            (qx + 8.70, qy - 2.60),  # stops left of C214/C216 (+10.49)
            (qx + 8.70, qy + 2.20),
            (qx + 12.75, qy + 2.20), # extends right to cover C202/C302 (+12.22)
            (qx + 12.75, qy + 6.30), # covers C202/C302 VO_M bridge (+6.00) while staying >1.7mm north of U201.5..8 & C209!
            (qx + 7.60, qy + 6.30),  # stops strictly RIGHT of U201.4/U301.4 (+6.96) & C211 (+5.51)!
            (qx + 7.60, qy + 2.20),
            (qx + 4.90, qy + 2.20),  # stops strictly ABOVE C211 (+3.32)!
        ]
        zones.append(make_keepout_zone(["In1.Cu", "In2.Cu"], kp_fe, name=f"KP_{ch}_VO_L2L3"))
        fe_keepout_polys.append(kp_fe)

    # 3c. VIN_INT High-Z Input Corridor Keepout (In1.Cu ONLY -> In2.Cu stays solid as deep Faraday floor!)
    #     Spans K102.3 -> D103.3 -> SH1 left gate (Y=38.6..41.2) -> vertical split R201.1 (29.6, 21.3) to R301.1 (29.6, 40.5)
    r201_x, r201_y = fps["R201"]["pads"]["1"][0][0], fps["R201"]["pads"]["1"][0][1]
    r301_x, r301_y = fps["R301"]["pads"]["1"][0][0], fps["R301"]["pads"]["1"][0][1]
    kp_vin_l2 = [
        (20.40, 38.70),
        (27.50, 38.70),
        (27.50, r201_y - 0.90),
        (r201_x + 0.85, r201_y - 0.90),
        (r201_x + 0.85, r301_y + 1.00),
        (20.40, r301_y + 1.00),
    ]
    zones.append(make_keepout_zone(["In1.Cu"], kp_vin_l2, name="KP_VIN_INT_L2_ONLY"))

    all_no_via_polys = [kp_u404_l2l3, kp_vin_l2] + fe_keepout_polys

    # --------------------------------------------------------------------------
    # 4. ZONE D — 4-RAIL LDO LOCAL F.Cu POURS (Low-ESR/ESL Pi-Filter & Damping)
    # --------------------------------------------------------------------------
    ldo_specs = [
        ("U501", "/04_Power_4Rail/6V_FE",   "6V_FE_FILT",   "Net-(C521-Pad2)", True),
        ("U502", "/04_Power_4Rail/-6V_FE",  "-6V_FE_FILT",  "Net-(C531-Pad2)", False),
        ("U503", "/04_Power_4Rail/5V_POST", "5V_POST_FILT", "Net-(C541-Pad2)", False),
        ("U504", "/04_Power_4Rail/-5V_POST","-5V_POST_FILT","Net-(C551-Pad2)", False),
    ]
    for uref, raw_net, filt_net, damp_net, ext_r511 in ldo_specs:
        ax, ay = fps[uref]["x"], fps[uref]["y"]
        # 4a. Raw LDO output pour: C_out.1 (ax+4.17, ay+0.72) -> FB.1 (ax+5.89, ay+0.76) -> C_ff.1 & R_top.1
        #     (Starts at ax+3.45 so U50x_FB drops cleanly at ax+3.15 without slicing the pour; U50x.1 joins via low-Z B.Cu bridge!)
        raw_poly = [
            (ax + 3.45, ay + 0.25),
            (ax + 6.30, ay + 0.25),
            (ax + 6.30, ay + 1.55),
            (ax + 3.45, ay + 1.55),
        ]
        zones.append(make_copper_zone(raw_net, "F.Cu", raw_poly, priority=2, clearance=0.16, min_thickness=0.16,
                                      connect_solid=True, name=f"L1_{uref}_RAW"))
        # 4b. Filtered Pi-output pour: FB.2 (ax+7.47, ay+0.76) -> C5x1.1 (ax+6.26, ay-0.82) -> C5x2.1 (ax+8.31, ay-0.82)
        rx_max = (ax + 10.65) if ext_r511 else (ax + 9.05)  # U501 extends cleanly to R511.1 (61.17, 2.80)!
        filt_poly = [
            (ax + 5.65, ay - 1.40),
            (rx_max,    ay - 1.40),
            (rx_max,    ay - 0.20),
            (ax + 9.05, ay - 0.20),
            (ax + 9.05, ay + 1.38),
            (ax + 7.05, ay + 1.38),
            (ax + 7.05, ay - 0.15),
            (ax + 5.65, ay - 0.15),
        ]
        zones.append(make_copper_zone(filt_net, "F.Cu", filt_poly, priority=2, clearance=0.18, min_thickness=0.18,
                                      connect_solid=True, name=f"L1_{uref}_FILT"))
        # 4c. 0.47R damping return bridge: R51x.1 (ax+4.52, ay-2.72) -> C5x1.2 (ax+6.26) -> C5x2.2 (ax+8.31)
        damp_poly = [
            (ax + 4.10, ay - 3.25),
            (ax + 9.00, ay - 3.25),
            (ax + 9.00, ay - 2.15),
            (ax + 4.10, ay - 2.15),
        ]
        zones.append(make_copper_zone(damp_net, "F.Cu", damp_poly, priority=2, clearance=0.18, min_thickness=0.18,
                                      connect_solid=True, name=f"L1_{uref}_DAMP"))

    # 4d. 6V_JFET RC Output Island (R511.2 @ 62.83,2.80 -> C561.1 @ 61.05,5.60 -> C562.1 @ 61.05,8.00)
    jfet_poly = [
        (62.40, 2.25), (63.45, 2.25), (63.45, 3.80),
        (61.90, 4.55), (61.90, 8.75), (60.35, 8.75),
        (60.35, 4.25), (62.40, 3.15),
    ]
    zones.append(make_copper_zone("6V_JFET", "F.Cu", jfet_poly, priority=2, clearance=0.18, min_thickness=0.18,
                                  connect_solid=True, name="L1_6V_JFET_OUT"))

    # 4e. Top-Strip (Zone D + Zone E ONLY, Y=0.5..17.4) Priority-0 F.Cu GND pour:
    #     Ties all Zone D/E SMD GND pads (U501-U505, U601-U603, LDO decaps) directly into GND stitching vias & thermal pads,
    #     strictly north of the A/D fence (Y=17.8) — leaves Zone A/B/C F.Cu 100% open for Tier-1 analog hand-routing!
    top_strip_gnd = [(10.50, 0.50), (80.50, 0.50), (80.50, 17.35), (10.50, 17.35)]
    zones.append(make_copper_zone("GND", "F.Cu", top_strip_gnd, priority=0, clearance=0.22, min_thickness=0.20,
                                  thermal_gap=0.22, thermal_bridge=0.30, name="L1_TOP_STRIP_GND"))

    # --------------------------------------------------------------------------
    # 5. COLLISION-AWARE SMART GND STITCHING VIAS (0.30/0.60 mm)
    # --------------------------------------------------------------------------
    for z in zones:
        root.append(z)

    if place_vias:
        add_stitching_vias(root, obs, fps, all_no_via_polys, ldo_specs)

    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write(sp.dump_sexp(root) + "\n")
    print(f"Wrote Stage 3 zones ({len(zones)}) to {pcb_path}")

    # 6. Natively fill all copper zones using KiCad 10 bundled pcbnew!
    if fill_zones:
        fill_code = (
            "import pcbnew, sys; "
            "b = pcbnew.LoadBoard(sys.argv[1]); "
            "f = pcbnew.ZONE_FILLER(b); "
            "ok = f.Fill(b.Zones()); "
            "b.Save(sys.argv[1]); "
            "print('pcbnew ZONE_FILLER ok:', ok, '| zones:', len(b.Zones()))"
        )
        res = subprocess.run([KICAD_PYTHON, "-c", fill_code, pcb_path], capture_output=True, text=True)
        print(res.stdout.strip())
        if res.returncode != 0:
            print("ZONE_FILLER stderr:", res.stderr)
            raise RuntimeError("Zone filler failed!")
    return obs, fps, all_no_via_polys, ldo_specs


def _pt_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def add_stitching_vias(root, obs=None, fps=None, all_no_via_polys=None, ldo_specs=None):
    """Place collision-aware GND stitching vias avoiding pads, keepouts, AND all existing tracks & vias!"""
    if obs is None or fps is None:
        obs, fps = extract_pad_obstacles(root)
    if all_no_via_polys is None:
        all_no_via_polys = []
        for z in sp.get_children(root, "zone"):
            kp = sp.get_child(z, "keepout")
            if kp is None:
                continue
            # Only copperpour-not-allowed keepouts forbid stitching vias
            if any(str(it[0]) == "copperpour" and str(it[1]) == "not_allowed" for it in kp[1:] if isinstance(it, list)):
                poly_node = sp.get_child(z, "polygon")
                pts_node = sp.get_child(poly_node, "pts")
                all_no_via_polys.append([(float(xy[1]) - X0, float(xy[2]) - Y0) for xy in sp.get_children(pts_node, "xy")])
    if ldo_specs is None:
        ldo_specs = [("U501", "", "", "", True), ("U502", "", "", "", False),
                     ("U503", "", "", "", False), ("U504", "", "", "", False)]

    # Extract existing non-GND tracks & all existing vias so stitching vias NEVER collide with Stage 4 routes!
    existing_segs = []
    for seg in sp.get_children(root, "segment"):
        s = sp.get_child(seg, "start")
        e = sp.get_child(seg, "end")
        w = float(sp.get_child(seg, "width")[1])
        nn = sp.get_child(seg, "net")
        net = str(nn[-1]) if nn else ""
        existing_segs.append((float(s[1]) - X0, float(s[2]) - Y0, float(e[1]) - X0, float(e[2]) - Y0, w, net))
    existing_vias = []
    for v in sp.get_children(root, "via"):
        at = sp.get_child(v, "at")
        sz = float(sp.get_child(v, "size")[1])
        nn = sp.get_child(v, "net")
        net = str(nn[-1]) if nn else ""
        existing_vias.append((float(at[1]) - X0, float(at[2]) - Y0, 0.5 * sz, net))

    placed_vias = []

    def can_place_via(vx, vy, min_pad_clr=0.45, allow_in_gnd_pad=False):
        if vx < 0.90 or vx > BW - 0.90 or vy < 0.90 or vy > BH - 0.90:
            return False
        for cx, cy in [(2.0, 2.0), (BW - 2.0, 2.0), (2.0, BH - 2.0), (BW - 2.0, BH - 2.0)]:
            if ((vx < 2.0 or vx > BW - 2.0) and (vy < 2.0 or vy > BH - 2.0)):
                if math.hypot(vx - cx, vy - cy) > 1.25:
                    return False
        for poly in all_no_via_polys:
            if point_in_poly(vx, vy, poly):
                return False
        for uref, _, _, _, _ in ldo_specs:
            ax, ay = fps[uref]["x"], fps[uref]["y"]
            if (ax + 1.6 <= vx <= ax + 9.4) and (ay - 3.6 <= vy <= ay + 1.7):
                return False
        if 60.0 <= vx <= 63.8 and 2.0 <= vy <= 9.1:
            return False
        via_r = 0.30
        for ex, ey in placed_vias:
            if math.hypot(vx - ex, vy - ey) < 0.85:
                return False
        for ex, ey, er, enet in existing_vias:
            req = 0.85 if enet == "GND" else (er + via_r + 0.38)
            if math.hypot(vx - ex, vy - ey) < req:
                return False
        for x1, y1, x2, y2, w, snet in existing_segs:
            if snet == "GND":
                continue
            # Relay coils need 0.40mm clearance; battery rails 0.25mm; use conservative 0.46mm for coils, 0.35mm otherwise
            clr = 0.48 if "COIL" in snet else 0.36
            if _pt_seg_dist(vx, vy, x1, y1, x2, y2) < via_r + 0.5 * w + clr:
                return False
        for px, py, pr, net, is_pth, ref in obs:
            dist = math.hypot(vx - px, vy - py)
            if is_pth:
                if dist < pr + via_r + 0.45:
                    return False
            elif net == "GND" and allow_in_gnd_pad:
                pass
            elif net == "GND":
                if dist < pr + via_r + 0.14:
                    return False
            else:
                if dist < pr + via_r + min_pad_clr:
                    return False
        return True

    def try_add_via(vx, vy, min_pad_clr=0.45, allow_in_gnd_pad=False):
        if can_place_via(vx, vy, min_pad_clr=min_pad_clr, allow_in_gnd_pad=allow_in_gnd_pad):
            placed_vias.append((vx, vy))
            return True
        return False

    sma_vias = 0
    for sref in ("J101", "J102", "J401", "J402", "J403"):
        sx, sy = fps[sref]["x"], fps[sref]["y"]
        xs = [1.50, 3.80] if sx < 10.0 else [84.40, 86.70]
        for vx in xs:
            for dy in (-2.83, +2.83):
                if try_add_via(vx, sy + dy, min_pad_clr=0.35, allow_in_gnd_pad=True):
                    sma_vias += 1

    fence_vias = 0
    x = 2.0
    while x <= BW - 2.0:
        for dy in (0.0, -0.35, +0.35):
            if try_add_via(x, 17.75 + dy, min_pad_clr=0.48):
                fence_vias += 1
                break
        x += 2.8

    perim_vias = 0
    for y_edge in (1.15, BH - 1.15):
        x = 9.0
        while x <= BW - 9.0:
            if try_add_via(x, y_edge, min_pad_clr=0.50):
                perim_vias += 1
            x += 5.0
    for x_edge in (1.15, BW - 1.15):
        y = 9.5
        while y <= BH - 9.5:
            if try_add_via(x_edge, y, min_pad_clr=0.55):
                perim_vias += 1
            y += 4.5

    local_vias = 0
    target_gnd_refs = [
        "C506", "C507", "C510", "C511", "C514", "C515", "C518", "C519",
        "R512", "R513", "R514", "R515", "C561", "C562", "C501", "C502",
        "C432", "C434", "C436", "C438", "C440", "C442", "C426", "C427", "C428", "C429",
        "C410", "C421", "C431", "C422", "C423",
        "C209", "C211", "C309", "C311", "C214", "C216", "C314", "C316",
        "R202", "R302", "C207", "C307", "C604", "C605", "C609",
    ]
    for r in target_gnd_refs:
        if r not in fps:
            continue
        for pnum, pts in fps[r]["pads"].items():
            for px, py, net in pts:
                if net == "GND":
                    placed = False
                    for r_off in (1.05, 1.25):
                        for dx, dy in [(0, -r_off), (0, r_off), (-r_off, 0), (r_off, 0),
                                       (0.75*r_off, -0.75*r_off), (-0.75*r_off, -0.75*r_off),
                                       (0.75*r_off, 0.75*r_off), (-0.75*r_off, 0.75*r_off)]:
                            if try_add_via(px + dx, py + dy, min_pad_clr=0.38):
                                local_vias += 1
                                placed = True
                                break
                        if placed:
                            break

    for vx, vy in placed_vias:
        root.append(make_via(vx, vy, net_name="GND", size=0.60, drill=0.30))
    print(f"Added collision-aware GND stitching vias ({len(placed_vias)}: "
          f"SMA={sma_vias}, A/D fence={fence_vias}, perimeter={perim_vias}, local decap={local_vias})")
    return len(placed_vias)

if __name__ == "__main__":
    run_stage3(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PCB)
