"""
Stage 2 Deterministic Placement Script — JFE2140 LNA v15 Scheme A (88.0 x 62.0 mm)
Architecture:
  - Unified Top Strip (Y = 0..17.5 mm): Zone E (MCU/BTB/SWD/U505/U602-603) + J501/F501-502/SW1 + Zone D (2x2 LDO Array)
  - Pure Analog Highway (Y = 18.5..60.0 mm):
      * Zone A (Input Protection, X=0..25): J101/J102 -> K101/K102 (coils UP!) -> C102-106 -> S1M cold zone -> K102 on Y=39.0
      * Zone B (Shielded Dual Mirrored FE, X=26..50, Y=18.5..59.5):
          - Real SMT-clip RF Shield Can footprint SH1 (24.0 x 41.0 mm, 11 clip pads, 30 GND vias, 3 pass-through gates)
          - FE_CH1 (Upper) & FE_CH2 (Lower) mirrored across Y_mid = 39.0 mm (R201/R301 ~2.5mm apart -> VIN_INT < 10mm!)
          - Preserves user's tuned FE micro-layout relative positions; fixes C208/R208 & C219/R308 courtyard overlaps
      * Zone C (Summing + Aligned Cap Bank + 3 Parallel Post Lanes, X=51..88):
          - Col 1: C401/C403 + R401/R402 -> VSUM star at (56.5, 39.0) + K401 at top (away from OUT_CH2!)
          - Col 2: 4x Ø8mm BP electrolytics (C406/C407/C412/C416) aligned in one razor-straight vertical column (rot=0)
          - Col 3: 3 monotonic horizontal lanes directly onto uniform-pitch SMAs (Y = 26 / 39 / 52 mm):
              * Lane 1 (Y=26): U401 BW3 -> R407/C410 < 3mm right at J401 (OUT_100K)
              * Lane 2 (Y=39): U402 (1M) -> R414/C421 < 3mm right at J402 (OUT_1M)
              * Lane 3 (Y=52): U403 -> U404 (800MHz OPA843, >35mm from LDOs!) -> R419 50R -> J403 (OUT_10M)
  - 4 Symmetric M3 holes: (4.5, 4.5), (83.5, 4.5), (4.5, 57.5), (83.5, 57.5)
  - Zero tracks/vias/zones (pure Stage 2 placement; Stage 3 adds pours/keepouts).
"""
import copy
import math
import os
import re
import sys
import uuid
import xml.etree.ElementTree as ET

REPO_ROOT = r"c:\Projects\JEF2140_Noise_Ampilfer"
DEFAULT_SRC = r"C:\Users\GoodUser\.gemini\antigravity\brain\682e2a51-14ef-4131-930c-5076bf3ddb87\scratch\LNA_v13_pre_schemeA_backup.kicad_pcb"
NETLIST_XML = r"C:\Users\GoodUser\.gemini\antigravity\brain\682e2a51-14ef-4131-930c-5076bf3ddb87\scratch\netlist.xml"
SHIELD_MOD = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\libs\project\lna_v13_footprints.pretty\ShieldCan_24x41mm_SMTClips.kicad_mod")
DEFAULT_DST = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_pcb")

# Board Origin & Scheme A Dimensions (88.0 x 62.0 mm)
X0 = 61.5000
Y0 = 57.7500
BW = 88.0000
BH = 62.0000

LAYER_SWAP = {
    "F.Cu": "B.Cu", "B.Cu": "F.Cu",
    "F.Mask": "B.Mask", "B.Mask": "F.Mask",
    "F.Paste": "B.Paste", "B.Paste": "F.Paste",
    "F.SilkS": "B.SilkS", "B.SilkS": "F.SilkS",
    "F.CrtYd": "B.CrtYd", "B.CrtYd": "F.CrtYd",
    "F.Fab": "B.Fab", "B.Fab": "F.Fab",
    "F.Adhes": "B.Adhes", "B.Adhes": "F.Adhes",
}

# ==============================================================================
# Lossless KiCad 10 S-Expression Parser & Serializer
# ==============================================================================
class Atom(str): pass
class QStr(str): pass

TOKEN_RE = re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+')

def parse_sexp(text):
    stack = [[]]
    for m in TOKEN_RE.finditer(text):
        tok = m.group(0)
        if tok == "(":
            lst = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            stack.pop()
        elif tok.startswith('"'):
            val = tok[1:-1].replace('\\"', '"').replace('\\\\', '\\')
            stack[-1].append(QStr(val))
        else:
            stack[-1].append(Atom(tok))
    return stack[0][0]

def fmt_atom(x):
    if isinstance(x, QStr):
        esc = str(x).replace("\\", "\\\\").replace('"', '\\"')
        return f'"{esc}"'
    return str(x)

def dump_sexp(node, indent=0):
    if not isinstance(node, list):
        return fmt_atom(node)
    if not node:
        return "()"
    has_sublist = any(isinstance(c, list) for c in node[1:])
    if not has_sublist:
        return "(" + " ".join(fmt_atom(c) for c in node) + ")"
    pad = "\t" * indent
    cpad = "\t" * (indent + 1)
    head = fmt_atom(node[0])
    idx = 1
    lead = []
    while idx < len(node) and not isinstance(node[idx], list):
        lead.append(fmt_atom(node[idx]))
        idx += 1
    first_line = f"({head}" + (" " + " ".join(lead) if lead else "")
    parts = [first_line]
    for c in node[idx:]:
        parts.append(cpad + dump_sexp(c, indent + 1))
    return "\n".join(parts) + f"\n{pad})"

def get_children(node, tag):
    return [c for c in node[1:] if isinstance(c, list) and len(c) > 0 and c[0] == tag]

def get_child(node, tag):
    for c in node[1:]:
        if isinstance(c, list) and len(c) > 0 and c[0] == tag:
            return c
    return None

def fmt_num(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s

def norm_deg(a):
    a = a % 360.0
    if a > 180.0:
        a -= 360.0
    if abs(a + 180.0) < 1e-6:
        a = 180.0
    return a

def get_fp_ref(fp):
    for p in get_children(fp, "property"):
        if len(p) >= 3 and str(p[1]) == "Reference":
            return str(p[2])
    return ""

# ==============================================================================
# Exact KiCad 10 Footprint Transform (Rotate + Bidirectional F.Cu <-> B.Cu Flip)
# ==============================================================================
def set_fp_pose(fp_node, abs_x, abs_y, target_ang):
    at = get_child(fp_node, "at")
    orig_ang = float(at[3]) if len(at) >= 4 else 0.0
    delta_ang = target_ang - orig_ang
    at[1] = Atom(fmt_num(abs_x))
    at[2] = Atom(fmt_num(abs_y))
    na = norm_deg(target_ang)
    if abs(na) > 1e-6:
        if len(at) >= 4: at[3] = Atom(fmt_num(na))
        else: at.append(Atom(fmt_num(na)))
    elif len(at) >= 4:
        del at[3:]
    if abs(delta_ang) > 1e-6:
        for pad in get_children(fp_node, "pad"):
            pat = get_child(pad, "at")
            if pat and len(pat) >= 3:
                po = float(pat[3]) if len(pat) >= 4 else 0.0
                pn = norm_deg(po + delta_ang)
                if abs(pn) > 1e-6:
                    if len(pat) >= 4: pat[3] = Atom(fmt_num(pn))
                    else: pat.append(Atom(fmt_num(pn)))
                elif len(pat) >= 4:
                    del pat[3:]
        # Also rotate property text angles relative to board if needed — keep silkscreen horizontal later

def flip_node_local(node, to_back, parent_tag=""):
    if not isinstance(node, list) or not node:
        return
    tag = str(node[0])
    if tag == "layer" and len(node) >= 2:
        s = str(node[1])
        if s in LAYER_SWAP:
            node[1] = QStr(LAYER_SWAP[s]) if isinstance(node[1], QStr) else Atom(LAYER_SWAP[s])
        return
    if tag == "layers":
        for i in range(1, len(node)):
            s = str(node[i])
            if s in LAYER_SWAP:
                node[i] = QStr(LAYER_SWAP[s]) if isinstance(node[i], QStr) else Atom(LAYER_SWAP[s])
        return
    if tag in ("start", "end", "mid", "center", "xy") and len(node) >= 3:
        node[2] = Atom(fmt_num(-float(node[2])))
        return
    if tag == "at" and parent_tag != "footprint" and len(node) >= 3:
        node[2] = Atom(fmt_num(-float(node[2])))
        if len(node) >= 4:
            ang = norm_deg(-float(node[3]))
            if abs(ang) > 1e-6:
                node[3] = Atom(fmt_num(ang))
            else:
                del node[3:]
        return
    if tag == "effects":
        just = get_child(node, "justify")
        if to_back:
            if just is None:
                node.append([Atom("justify"), Atom("mirror")])
            elif not any(str(x) == "mirror" for x in just[1:]):
                just.append(Atom("mirror"))
        else:
            if just is not None:
                just[:] = [just[0]] + [x for x in just[1:] if str(x) != "mirror"]
                if len(just) == 1:
                    node.remove(just)
        return
    if tag == "model":
        return
    for c in node[1:]:
        if isinstance(c, list):
            flip_node_local(c, to_back, tag)

def set_fp_layer_and_pose(fp_node, rx, ry, target_ang, target_layer):
    ln = get_child(fp_node, "layer")
    cur_layer = str(ln[1]) if ln else "F.Cu"
    at = get_child(fp_node, "at")
    cx, cy = float(at[1]), float(at[2])
    if cur_layer != target_layer:
        # Step 1: rotate to 0 deg so local X-axis flip is exact
        set_fp_pose(fp_node, cx, cy, 0.0)
        # Step 2: flip layers, local Y, pad angles, and justify mirror
        to_back = (target_layer == "B.Cu")
        for c in fp_node[1:]:
            if isinstance(c, list):
                flip_node_local(c, to_back, "footprint")
    # Step 3: move to target board-relative coords & rotate to target_ang
    set_fp_pose(fp_node, X0 + rx, Y0 + ry, target_ang)

def tidy_ref_text(fp_node, target_layer):
    """Make Reference silkscreen crisp 0.8mm/0.15mm and fix edge/pad-clipping refs."""
    ref = get_fp_ref(fp_node)
    for prop in get_children(fp_node, "property"):
        pname = str(prop[1])
        if pname == "Reference":
            eff = get_child(prop, "effects")
            if eff:
                fnt = get_child(eff, "font")
                if fnt:
                    sz = get_child(fnt, "size")
                    if sz and len(sz) >= 3:
                        sz[1] = Atom("0.8")
                        sz[2] = Atom("0.8")
                    th = get_child(fnt, "thickness")
                    if th and len(th) >= 2:
                        th[1] = Atom("0.15")
            pat = get_child(prop, "at")
            if pat and len(pat) >= 3:
                if ref in ("J1", "J3"):
                    pat[1], pat[2] = Atom("0"), Atom("3.65")
                elif ref in ("J2", "J4"):
                    pat[1], pat[2] = Atom("0"), Atom("-3.65")
                elif ref in ("R102", "D101", "D102"):
                    # Hide silk ref that would clip own/neighboring pads
                    if not get_child(prop, "hide"):
                        prop.append([Atom("hide"), Atom("yes")])

# ==============================================================================
# Build Complete Deterministic Scheme A Placement Table (239 schematic parts)
# ==============================================================================
def build_placement():
    P = {}  # ref -> (rx, ry, rot_deg, layer)

    # --------------------------------------------------------------------------
    # 0. MECHANICAL ANCHORS: 4 Symmetric M3 Holes (79.0 x 54.0 mm) & 5 SMAs
    # --------------------------------------------------------------------------
    P["J1"] = ( 4.50,  4.00,   0.0, "F.Cu")   # TL M3 (Y_max = 7.05)
    P["J3"] = (83.50,  4.00,   0.0, "F.Cu")   # TR M3 (X_min = 80.45)
    P["J4"] = ( 4.50, 58.00,   0.0, "F.Cu")   # BL M3 (Y_min = 54.95)
    P["J2"] = (83.50, 58.00,   0.0, "F.Cu")   # BR M3 (Y_min = 54.95)

    # Left Edge SMAs (centered in analog highway Y=18.5..60)
    P["J101"] = ( 2.66, 29.00, 180.0, "F.Cu") # VIN_AC_SMA
    P["J102"] = ( 2.66, 46.00, 180.0, "F.Cu") # VIN_DIR_SMA

    # Right Edge SMAs (monotonic 100K / 1M / 10M, uniform 12.50 mm pitch, clear of J2 & J3!)
    P["J401"] = (85.84, 25.00,   0.0, "F.Cu") # OUT_100K (Y=[21.0, 29.0], X_min=83.24)
    P["J402"] = (85.84, 37.50,   0.0, "F.Cu") # OUT_1M   (Y=[33.5, 41.5], X_min=83.24)
    P["J403"] = (85.84, 50.00,   0.0, "F.Cu") # OUT_10M  (Y=[46.0, 54.0], X_min=83.24, 0.95mm clear of J2!)

    # --------------------------------------------------------------------------
    # 1. TOP STRIP — ZONE E: MCU, BTB Daughterboard, SWD, UI, 3.3V, ADC, Drivers
    #    Box: X = [8.5, 32.5], Y = [0.8, 17.5]
    #    Preserves exact H601 <-> J602 BTB rigid offset (dX=+6.24, dY=-0.05)
    #    Uses zero-crossing U601 pinout (PB3=HW USART1_DE, PB6=TX, PB7=RX, PB8/PC14/PC15/PA0=K1/K2)
    # --------------------------------------------------------------------------
    P["H601"] = ( 8.80, 11.20,   0.0, "F.Cu") # M2_BTB (Y=[8.75, 13.65])
    P["J602"] = (15.04, 11.15, 180.0, "F.Cu") # BTB_UART_2x3 (X=[11.69, 18.39], Y=[8.75, 13.55])
    # 3 Parallel Horizontal UART series 100R bridges straight from U601 (PB3/PB6/PB7) -> J602!
    P["R611"] = (19.65,  9.90, 180.0, "F.Cu") # UART_DE: P1 RIGHT (U601.23), P2 LEFT (J602.5)
    P["R609"] = (19.65, 11.20, 180.0, "F.Cu") # UART_TX: P1 RIGHT (U601.26), P2 LEFT (J602.4)
    P["R610"] = (19.65, 12.50,   0.0, "F.Cu") # UART_RX: P2 RIGHT (U601.27), P1 LEFT (J602.3)

    # SWD JST-GH 5-pin facing TOP edge (X=[11.15, 21.85], Y=[0.6, 7.0])
    P["J601"] = (16.50,  3.80, 180.0, "F.Cu")
    P["R612"] = (19.50,  7.60,   0.0, "F.Cu") # SWDIO 22R (P1 LEFT -> J601.3, P2 RIGHT -> U601.20)
    P["R613"] = (21.60,  7.60,   0.0, "F.Cu") # SWCLK 22R (P1 LEFT -> J601.2, P2 RIGHT -> U601.21)

    # Mode Button + Status/Error LEDs along top edge (flipped -90° so Anodes face LEDs, inputs face U601!)
    P["SW601"] = (25.40,  3.00,   0.0, "F.Cu") # MODE_BTN (X=[22.55, 28.25], Y=[1.15, 4.85])
    P["R602"]  = (24.70,  5.60, 180.0, "F.Cu") # 100K BTN pullup (P2=BTN_MODE LEFT, P1=+3V3 RIGHT)
    P["C610"]  = (26.80,  5.60, 180.0, "F.Cu") # 100nF BTN debounce
    P["D601"]  = (30.10,  2.40, -90.0, "F.Cu") # GREEN LED (Anode DOWN facing R603, GND UP!)
    P["D602"]  = (31.80,  2.40, -90.0, "F.Cu") # RED LED   (Anode DOWN facing R608, GND UP!)
    P["R603"]  = (30.10,  5.00,  90.0, "F.Cu") # 1K LED_STAT (P1=LED_STAT DOWN, P2=Anode UP facing D601!)
    P["R608"]  = (31.80,  5.00,  90.0, "F.Cu") # 1K LED_ERR  (P1=LED_ERR DOWN, P2=Anode UP facing D602!)

    # STM32G071G8U6 (4x4mm QFN-28, X=[20.77, 26.03], Y=[8.57, 13.83])
    P["U601"] = (23.40, 11.20,  90.0, "F.Cu")
    P["C609"] = (23.15, 13.10, 180.0, "B.Cu") # 100nF VDD directly under Pin 3/4 on B.Cu (<0.5mm loop!)
    P["R601"] = (23.60, 14.70,   0.0, "F.Cu") # 10K NRST directly below U601.5 (23.9) -> ZERO NRST crossing!
    P["C603"] = (23.60, 15.80, 180.0, "F.Cu") # 100nF NRST (P1=NRST RIGHT under R601.2)
    P["C608"] = (25.60, 16.80, 180.0, "F.Cu") # 47nF CMP_IN (P1=CMP_IN RIGHT facing R604.2!)
    P["R604"] = (27.60, 16.80, 180.0, "F.Cu") # 78.7K CMP_IN (P2=CMP_IN LEFT)
    P["R605"] = (29.60, 16.80,   0.0, "F.Cu") # 33K CMP_IN (P1=CMP_IN LEFT)

    # 3.3V LDO + ANALOG_EN + Monotonic NBAT_ADC (PA5) / BAT_ADC (PA4) strictly ABOVE K401_DRV chord!
    P["U505"] = (30.25,  8.80, 180.0, "F.Cu") # HR73L33V (X=[28.25, 32.55], Y=[6.3, 11.3])
    P["C502"] = (27.10,  8.00,  90.0, "F.Cu") # 10uF +3V3 (X=[26.12, 28.08], Y=[6.3, 9.7])
    P["R518"] = (27.10, 10.40,   0.0, "F.Cu") # 100K ANALOG_EN (dead level w/ U601.12 PA6 @ Y=10.7!)
    # NBAT_ADC (U601.11 PA5 @ Y=11.2)
    P["C566"] = (27.10, 11.50, 180.0, "F.Cu") # 100nF NBAT_ADC (P1 RIGHT facing R516/R517)
    P["R516"] = (29.20, 11.90, 180.0, "F.Cu") # 47K +3V3 -> NBAT_ADC (P2 LEFT)
    P["R517"] = (29.20, 13.00,   0.0, "F.Cu") # 200K -2S_SW -> NBAT_ADC (P1 LEFT, P2 RIGHT)
    # BAT_ADC (U601.10 PA4 @ Y=11.7)
    P["C504"] = (27.10, 12.60, 180.0, "F.Cu") # 100nF BAT_ADC (raised to Y=12.6 -> ABOVE K401_DRV!)
    P["R510"] = (29.20, 14.10,   0.0, "F.Cu") # 47K GND -> BAT_ADC (P1 LEFT)
    P["R509"] = (29.20, 15.20, 180.0, "F.Cu") # 100K +2S_SW -> BAT_ADC (P2 LEFT, P1=+2S_SW RIGHT!)
    P["C501"] = (31.60, 14.30,  90.0, "F.Cu") # 10uF +2S_SW (P1=+2S_SW TOP facing U505.2!)

    # Relay H-Bridge Drivers U603 (K1) & U602 (K2) at bottom edge of Zone E, coils facing DOWN!
    P["U603"] = (13.50, 16.00,  90.0, "F.Cu") # X=[12.65, 14.35], Y=[14.55, 17.45]
    P["C605"] = (13.50, 16.00,   0.0, "B.Cu") # 10uF decap under U603 (P1=+3V3 0.38mm from U603.5!)
    P["U602"] = (17.80, 16.00,  90.0, "F.Cu") # X=[16.95, 18.65], Y=[14.55, 17.45]
    P["C604"] = (17.80, 16.00,   0.0, "B.Cu") # 10uF decap under U602 (P1=+3V3 0.38mm from U602.5!)

    # --------------------------------------------------------------------------
    # 2. TOP STRIP — BATTERY ENTRY & MAIN SWITCH (X = [33.0, 44.0], Y = [1.0, 16.5])
    #    F501 & F502 flipped rot=180° -> ZERO crossings with SW1 & J501!
    # --------------------------------------------------------------------------
    P["SW1"]  = (35.80,  2.00,   0.0, "F.Cu") # X=[33.55, 43.05], Y=[1.05, 6.25]
    P["F502"] = (35.60,  7.70, 180.0, "F.Cu") # 0.5A PTC -2S_BAT (P2=SW1.1 LEFT, P1=-2S_BAT RIGHT -> J501.3)
    P["F501"] = (40.80,  7.70, 180.0, "F.Cu") # 0.5A PTC +2S_BAT (P2=SW1.6 LEFT, P1=+2S_BAT RIGHT -> J501.1)
    P["J501"] = (40.95, 13.10, 180.0, "F.Cu") # X=[33.00, 43.90], Y=[9.20, 15.95]

    # --------------------------------------------------------------------------
    # 3. TOP STRIP — ZONE D: 4-RAIL LOW-NOISE LDO ARRAY (X = [44.5, 79.8], Y = [0.8, 16.5])
    #    Restores exact user C510/C518 offset dx=-4.89 so ZERO overlap with U502/U504!
    # --------------------------------------------------------------------------
    def place_ldo_module(anchor_x, anchor_y, u_ref, c_nr, c_in, c_out, c_ff, r_top, r_bot, fb_ref, c_b1, c_b2, r_damp, is_neg=False):
        P[u_ref]  = (anchor_x,         anchor_y,         180.0, "F.Cu")
        if not is_neg:
            P[c_nr] = (anchor_x - 3.66, anchor_y - 1.50,  90.0, "F.Cu")
            P[c_in] = (anchor_x - 4.17, anchor_y + 1.19, -90.0, "F.Cu")
        else:
            P[c_nr] = (anchor_x + 0.29, anchor_y - 2.27,   0.0, "F.Cu")
            P[c_in] = (anchor_x - 4.89, anchor_y + 0.50, 180.0, "F.Cu") # exact user offset -> clear of U502/U504!
        P[c_out]  = (anchor_x + 4.17,  anchor_y - 0.23,   90.0, "F.Cu")
        P[c_ff]   = (anchor_x + 4.68,  anchor_y + 2.01,  180.0, "F.Cu")
        P[r_top]  = (anchor_x + 4.68,  anchor_y + 3.00,  180.0, "F.Cu")
        P[r_bot]  = (anchor_x + 2.77,  anchor_y + 2.32,  180.0, "F.Cu") # +0.30mm clear of U501-504 silkscreen!
        P[fb_ref] = (anchor_x + 6.68,  anchor_y + 0.76,    0.0, "F.Cu")
        P[c_b1]   = (anchor_x + 6.26,  anchor_y - 1.77,   90.0, "F.Cu")
        P[c_b2]   = (anchor_x + 8.31,  anchor_y - 1.77,   90.0, "F.Cu")
        P[r_damp] = (anchor_x + 3.70,  anchor_y - 2.72,  180.0, "F.Cu")

    # Left Pair: Front-End ±6V_FE (X_U=50.90 -> C510 X_min=44.31 clear of J501 43.90; C522 X_max=60.19)
    place_ldo_module(50.90,  4.10, "U501", "C505", "C506", "C507", "C508", "R501", "R502", "FB501", "C521", "C522", "R512", is_neg=False)
    place_ldo_module(50.90, 11.70, "U502", "C509", "C510", "C511", "C512", "R503", "R504", "FB502", "C531", "C532", "R513", is_neg=True)

    # 6V_JFET RC Filter (15R + 2x10uF) at X=62.00 (X=[60.3, 63.7], clean gap to C522(60.2) & C518(64.0)!)
    P["R511"] = (62.00,  2.80,   0.0, "F.Cu") # 15R 0603 (X=[60.52, 63.48])
    P["C561"] = (62.00,  5.60,   0.0, "F.Cu") # 10uF 0805 (X=[60.30, 63.70])
    P["C562"] = (62.00,  8.00,   0.0, "F.Cu") # 10uF 0805

    # Right Pair: Post-Stage ±5V_POST (X_U=70.60 -> C518 X_min=64.01; C542 X_max=79.89 < J3 X_min=80.45!)
    place_ldo_module(70.60,  4.10, "U503", "C513", "C514", "C515", "C516", "R505", "R506", "FB503", "C541", "C542", "R514", is_neg=False)
    place_ldo_module(70.60, 11.70, "U504", "C517", "C518", "C519", "C520", "R507", "R508", "FB504", "C551", "C552", "R515", is_neg=True)

    # --------------------------------------------------------------------------
    # 4. PURE ANALOG HIGHWAY — ZONE A: INPUT PROTECTION (X = [0.0, 24.8], Y = [18.5, 55.0])
    # --------------------------------------------------------------------------
    # AC Input Launch (J101 @ (2.66, 29.0), X_max=5.26)
    P["R101"] = ( 6.50, 28.60,  90.0, "F.Cu") # 2.2R MELF (X=[5.35, 7.65], Y=[26.1, 31.1])
    P["R102"] = ( 7.20, 24.40, -90.0, "F.Cu") # 50R DNP 0603 (X=[6.47, 7.93], Y=[22.92, 25.88], clear of J101/R101/K101!)
    P["C101"] = ( 8.20, 28.60, -90.0, "F.Cu") # 220pF DNP
    P["K101"] = (13.55, 24.20,   0.0, "F.Cu") # G6KU-2F-Y (X=[8.90, 18.20], Y=[18.95, 29.45], coils UP!)
    P["R103"] = (19.05, 26.50, -90.0, "F.Cu") # 100R 0603 (X=[18.32, 19.78], clear of K101 18.20 & K103 19.80!)

    # K103 Fast Discharge Photorelay on F.Cu (X=[19.8, 24.6], Y=[19.85, 27.55], clear of SH1 silk 25.05!)
    P["K103"] = (22.20, 23.70, -90.0, "F.Cu") # GAQY221S (LED UP, switch DOWN)
    P["R606"] = (22.20, 18.90,   0.0, "F.Cu") # 300R K103 LED limit (Y=[18.43, 19.37])
    P["R110"] = (22.20, 29.00, 180.0, "F.Cu") # 100R 1206 (P1=K103.4 RIGHT, P2=VIN_AC LEFT -> C102, saves 1.54mm!)

    # 5x 470nF 50V 1206 C0G AC Coupling Bank (vertical anti-flex, Y=[31.3, 35.9])
    for idx, cref in enumerate(["C106", "C105", "C104", "C103", "C102"]):
        P[cref] = (7.80 + idx * 2.50, 33.60, -90.0, "F.Cu") # X=7.8, 10.3, 12.8, 15.3, 17.8
    P["R105"] = (21.60, 33.60,  90.0, "F.Cu") # 1M MELF (X=[20.45, 22.75], Y=[31.1, 36.1])

    # Direct Input Launch + User's Clean Zero-Crossing Zone A Tweaks (K102 @ 180°, R106 @ 38.25, D101/D102 on B.Cu!)
    P["R108"] = ( 7.10, 46.00,   0.0, "F.Cu") # 2.2R 0603 (X=[5.62, 8.58], Y=[45.27, 46.73])
    P["D104"] = (10.30, 43.20,  90.0, "F.Cu") # LBAV199
    P["R109"] = (10.30, 46.00,   0.0, "F.Cu") # 10M 0603
    P["R106"] = (10.25, 38.25,   0.0, "F.Cu") # 4.7R MELF directly above K102.5/4 (VIN_AC_ISO -> zero VIN_AC/DIR crossing!)
    P["D101"] = (11.75, 33.05, -90.0, "B.Cu") # S1M on B.Cu right under C102-C106 (>42mm from LDOs!)
    P["D102"] = (15.50, 33.00,  90.0, "B.Cu") # S1M anti-parallel on B.Cu
    P["K102"] = (17.50, 42.30, 180.0, "F.Cu") # G6KU-2F-Y @ 180° (VIN_AC_ISO TOP, VIN_DIRECT BOT -> ZERO crossing!)
    P["D103"] = (23.95, 39.20,   0.0, "F.Cu") # LBAV199 vertical right at VIN_INT gate
    P["R107"] = (23.95, 42.80, -90.0, "F.Cu") # 10M 0603 vertical

    # --------------------------------------------------------------------------
    # 5. PURE ANALOG HIGHWAY — ZONE B: SHIELDED DUAL EXACT-CLONE FRONT-END
    #    Shield Can SH1 centered at (38.00, 39.00) -> inner clear X=[26.8, 49.2], Y=[19.3, 58.7]
    #    EXACT TRANSLATIONAL CLONE (ΔY = +19.20 mm):
    #      * Guarantees 100.00% identical CH1/CH2 pin-to-pin parasitics (R201->G1=2.46mm, R202->G2=2.72mm,
    #        zero Q202/Q203 crossover, identical VO_M/VO_P, C202/C302 right of U201/U301).
    #      * BOTH U201.1 (OUT_CH1 @ Y=30.26) & U301.1 (OUT_CH2 @ Y=49.46) shoot STRAIGHT RIGHT through
    #        SH1's two right-side signal gates directly into C401/R421 and C403 with zero crossing!
    # --------------------------------------------------------------------------
    Q2_X, Q2_Y = 34.50, 26.20
    Q3_X, Q3_Y = 34.50, 45.40  # exact ΔY = +19.20 mm clone

    fe2_rel = {
        "Q301": ( +0.000,  +0.000,  -90.0, "F.Cu"),
        "R301": ( -3.401,  -4.930,    0.0, "F.Cu"),
        "Q302": ( +4.595,  -1.025,   90.0, "F.Cu"),
        "Q303": ( +4.595,  +1.475,   90.0, "F.Cu"),
        "Q304": ( -2.898,  +6.782,   90.0, "F.Cu"),
        "R302": ( +2.920,  +5.150,    0.0, "F.Cu"),
        "R303": ( +2.907,  +7.562,    0.0, "F.Cu"),
        "C301": ( +2.929,  +9.259,    0.0, "F.Cu"),
        "R304": ( +8.802,  -1.025,  180.0, "F.Cu"),
        "R305": ( +8.808,  +1.333,  180.0, "F.Cu"),
        "C307": ( +5.650,  -3.823,    0.0, "F.Cu"), # +0.47mm right -> clears Q301/Q201 silkscreen!
        "R311": ( +5.716,  -5.404,  180.0, "F.Cu"),
        "R312": ( +3.803,  -5.404,  180.0, "F.Cu"),
        "R310": ( -1.449, +10.299,  -90.0, "F.Cu"),
        "C317": ( +0.256, +11.156,    0.0, "F.Cu"),
        "C318": ( +0.256, +12.126,    0.0, "F.Cu"),
        "U301": ( +8.863,  +6.531,  -90.0, "F.Cu"),
        "C302": (+12.220,  +3.422,  -90.0, "F.Cu"), # +0.30mm right -> clears U301/U201 silkscreen (1.4mm to pins 1-2)!
        "R313": ( +7.119, +11.271,  -90.0, "F.Cu"),
        "C313": ( +8.241, +11.277,  -90.0, "F.Cu"), # flipped -90° -> P1(Pin7) TOP, P2(Pin6) BOT (uncrosses tail loop!)
        "R309": ( +9.428, +11.281,   90.0, "F.Cu"), # flipped +90° -> P1(Pin7) TOP, P2(Q304.B) BOT (eliminates 4x tail crossings!)
        "C314": (+10.487,  -0.939,    0.0, "B.Cu"),
        "C316": (+10.487,  +1.350,    0.0, "B.Cu"),
        "C311": ( +5.990,  +3.316,  180.0, "B.Cu"), # flipped 180° -> P1(-6V) 0.89mm directly under U301.4/U201.4!
        "C306": ( +6.480,  +6.531,   90.0, "B.Cu"),
        "C219": ( +8.094,  +5.198,   90.0, "B.Cu"),
        "R307": ( +9.671,  +4.171,   90.0, "B.Cu"),
        "R306": ( +9.671,  +6.096,   90.0, "B.Cu"),
        "R308": ( +8.098,  +8.950,  -90.0, "B.Cu"), # shifted +0.56mm -> ZERO overlap with C219!
        "C309": (+10.757,  +9.135,   90.0, "B.Cu"),
    }
    fe2_to_fe1 = {
        "Q301": "Q201", "R301": "R201", "Q302": "Q202", "Q303": "Q203", "Q304": "Q204",
        "R302": "R202", "R303": "R203", "C301": "C201", "R304": "R204", "R305": "R205",
        "C307": "C207", "R311": "R211", "R312": "R212", "R310": "R210", "C317": "C217",
        "C318": "C218", "U301": "U201", "C314": "C214", "C316": "C216",
        "C302": "C202", "R313": "R213", "C313": "C213", "R309": "R209",
        "C311": "C211", "C306": "C206", "C219": "C208", "R307": "R207",
        "R306": "R206", "R308": "R208", "C309": "C209",
    }
    for r3, (dx, dy, rot, lay) in fe2_rel.items():
        r2 = fe2_to_fe1[r3]
        P[r3] = (Q3_X + dx, Q3_Y + dy, rot, lay)
        P[r2] = (Q2_X + dx, Q2_Y + dy, rot, lay)

    # --------------------------------------------------------------------------
    # 6. PURE ANALOG HIGHWAY — ZONE C: SUMMING + 2x2 CAP MATRIX + 3 POST LANES (0603 Analog Passives!)
    #    Box: X = [51.0, 88.0], Y = [18.5, 60.5]
    #    All 15 <=1MHz Zone C resistors upgraded to 0603 Thin-Film; R416/R417/R418 kept 0402 for 800MHz OPA843!
    # --------------------------------------------------------------------------
    # Col 1 (X = 51.1..59.0): R421 (0603), K401, C401/C403 summing, R401/R402/R403 (0603), R420 (0603)
    P["R607"] = (54.70, 18.60,   0.0, "F.Cu") # 300R K401 LED limit
    P["K401"] = (54.70, 23.50, -90.0, "F.Cu") # GAQY221S (X=[52.3, 57.1], Y=[19.65, 27.35], LED UP!)
    P["R421"] = (51.85, 29.00,  90.0, "F.Cu") # 330K 0603 right outside SH1 OUT_CH1 gate (Y=[27.52, 30.48])

    P["C401"] = (52.90, 33.40,   0.0, "F.Cu") # 10uF BP Ø5 (X=[51.15, 56.65], Y=[30.65, 36.15])
    P["C402"] = (53.55, 37.50,   0.0, "F.Cu") # 100nF C0G 1206 (X=[51.25, 55.85])
    P["C404"] = (53.55, 42.30,   0.0, "F.Cu") # 100nF C0G 1206
    P["C403"] = (52.90, 46.80,   0.0, "F.Cu") # 10uF BP Ø5 (aligned to OUT_CH2!)

    P["R401"] = (57.85, 34.40, -90.0, "F.Cu") # 220R MELF (X=[56.70, 59.00], Y=[31.90, 36.90])
    P["R402"] = (57.85, 43.60,  90.0, "F.Cu") # 220R MELF (X=[56.70, 59.00], Y=[41.10, 46.10])
    P["R403"] = (57.50, 39.00, 180.0, "F.Cu") # 10K 0603 VSUM star (X=[56.02, 58.98], Y=[38.27, 39.73])
    P["R420"] = (57.95, 29.80, -90.0, "F.Cu") # 100R 0603 VSUM -> K401.4 (X=[57.22, 58.68], Y=[28.32, 31.28])

    # --------------------------------------------------------------------------
    # Col 2 & 3 (X = 59.8..85.8): ZERO-OBSTACLE VSUM SPINE (X=59.8) + 2x2 Ø8mm CAP MATRIX!
    # --------------------------------------------------------------------------
    # Top row (rot=+90°: Pin 1 Signal on BOTTOM @ Y=23.65 facing U401, Y=[17.65, 26.15])
    P["C406"] = (65.80, 23.65,  90.0, "F.Cu") # OUT_100K (body center 65.80, 21.90; X=[61.55, 70.05])
    P["C407"] = (74.80, 23.65,  90.0, "F.Cu") # OUT_100K (body center 74.80, 21.90; X=[70.55, 79.05])
    # Mid row (rot=-90°: Pin 1 Signal on TOP @ Y=42.25 facing U402, Y=[39.75, 48.25])
    P["C412"] = (65.80, 42.25, -90.0, "F.Cu") # OUT_1M Stage 1 (body center 65.80, 44.00; X=[61.55, 70.05])
    P["C416"] = (74.80, 42.25, -90.0, "F.Cu") # OUT_1M Stage 2 (body center 74.80, 44.00; X=[70.55, 79.05])

    # 100nF C0G 1206 HF bypasses directly on B.Cu beside each electrolytic's THT legs!
    P["C409"] = (68.20, 21.90,  90.0, "B.Cu") # // C406/407
    P["C415"] = (63.40, 44.00, -90.0, "B.Cu") # // C412
    P["C419"] = (77.20, 44.00, -90.0, "B.Cu") # // C416

    # Lane 1 (Y = 29.60 mm -> J401 @ 25.00 mm): OUT_100K BW3 (all 0603 resistors!)
    U401_X, U401_Y = 67.80, 29.60
    P["U401"] = (U401_X, U401_Y,   0.0, "F.Cu") # X=[64.10, 71.50], Y=[26.90, 32.30]
    P["C432"] = (U401_X + 2.55, U401_Y - 1.91, 180.0, "B.Cu") # +5V under Pin 8
    P["C434"] = (U401_X - 2.55, U401_Y + 1.91,   0.0, "B.Cu") # -5V under Pin 4
    # Left of U401 (X=62.10 -> 0603 X=[60.62, 63.58], clean VSUM corridor X=59.0..60.6!)
    P["R406"] = (62.10, 27.05,   0.0, "F.Cu") # 100R 0603 (top, facing C406.1!)
    P["C405"] = (62.10, 28.40,   0.0, "F.Cu") # 180pF C0G 0402
    P["R405"] = (62.10, 29.75,   0.0, "F.Cu") # 7.9K 0603
    P["R404"] = (62.10, 31.35,   0.0, "F.Cu") # 680R 0603 (P1=VSUM LEFT directly on VSUM spine!)
    # Planar Zero-Crossing Sallen-Key (right of U401, R422/R423 = 0603 1.43K 1%!)
    P["C430"] = (73.20, 29.10, 180.0, "F.Cu") # 2.2nF C0G 0402
    P["R423"] = (73.40, 30.50, 180.0, "F.Cu") # 1.43K 0603 (X=[71.92, 74.88], Y=[29.77, 31.23])
    P["C431"] = (72.70, 32.15, 180.0, "F.Cu") # 560pF C0G 0402
    P["R422"] = (75.50, 32.15,   0.0, "F.Cu") # 1.43K 0603 (X=[74.02, 76.98], Y=[31.42, 32.88])
    # R407 (160R 0603) + C410 (1nF C0G) DIRECTLY AT J401!
    P["R407"] = (82.10, 25.00, -90.0, "F.Cu")
    P["C410"] = (82.10, 27.60,   0.0, "F.Cu")

    # Lane 2 (Y = 36.70 mm -> J402 @ 37.50 mm): OUT_1M 2-Stage (all 0603 resistors!)
    U402_X, U402_Y = 67.80, 36.70
    P["U402"] = (U402_X, U402_Y,   0.0, "F.Cu") # X=[64.10, 71.50], Y=[34.00, 39.40]
    P["C436"] = (U402_X + 2.55, U402_Y - 1.91, 180.0, "B.Cu") # +5V under Pin 8
    P["C438"] = (U402_X - 2.55, U402_Y + 1.91,   0.0, "B.Cu") # -5V under Pin 4
    # Left of U402 (X=62.10 -> directly on VSUM spine!)
    P["C411"] = (62.10, 34.45,   0.0, "F.Cu") # 82pF C0G 0402
    P["R409"] = (62.10, 35.80,   0.0, "F.Cu") # 900R 0603
    P["R410"] = (62.10, 37.40, 180.0, "F.Cu") # 100R 0603 (P2=C412 LEFT/DOWN to C412.1!)
    P["R408"] = (62.10, 39.00,   0.0, "F.Cu") # 680R 0603 (P1=VSUM LEFT directly on VSUM spine!)
    # Inter-stage & Stage 2 feedback (all 0603!)
    P["R411"] = (67.80, 33.15,   0.0, "F.Cu") # 680R 0603 cleanly in 1.70mm slot between U401 & U402!
    P["R412"] = (72.60, 35.50,  90.0, "F.Cu") # 700R 0603 (X=[71.87, 73.33], Y=[34.02, 36.98])
    P["C420"] = (74.00, 35.50,  90.0, "F.Cu") # 100pF C0G 0402
    P["R413"] = (75.40, 37.90, -90.0, "F.Cu") # 100R 0603 directly above C416.1 (74.80, 42.25) -> 3.6mm straight!
    # R414 (160R 0603) & C421 (390pF) directly at J402!
    P["R414"] = (82.10, 37.50,  90.0, "F.Cu")
    P["C421"] = (82.10, 34.90,   0.0, "F.Cu")

    # Lane 3 (Y = 51.30 mm -> J403 @ 50.00 mm): OUT_10M 800MHz Danger Zone (R416/R417/R418 KEPT 0402!)
    U403_X, U403_Y = 68.20, 51.30
    U404_X, U404_Y = 77.30, 51.30
    P["U403"] = (U403_X, U403_Y,   0.0, "F.Cu") # Y=[48.60, 54.00], 0.35mm clear below C412/C416!
    P["U404"] = (U404_X, U404_Y,   0.0, "F.Cu")
    P["R415"] = (68.80, 55.00,   0.0, "F.Cu") # 470R 0603 (X=[67.32, 70.28], clear of U403 & user's C423!)
    P["R416"] = (72.75, 51.50,  90.0, "F.Cu") # 220R 1% 0402 KEPT 0402 for 800MHz!
    P["R417"] = (76.60, 54.80,   0.0, "F.Cu") # 2K 0402 KEPT 0402 for 800MHz OPA843 IN- stability!
    P["R418"] = (76.60, 56.00, 180.0, "F.Cu") # 100R 0402 KEPT 0402 for 800MHz!
    # Preserves user's tight C422/C423 placement (flipped 180° beside R418)!
    P["C423"] = (73.03, 55.30, 180.0, "F.Cu") # 470nF C0G 1206 (X=[70.73, 75.33], Y=[54.15, 56.45])
    P["C422"] = (73.03, 57.80, 180.0, "F.Cu") # 470nF C0G 1206 (Y=[56.65, 58.95])
    P["R419"] = (82.10, 50.60,  90.0, "F.Cu") # 50R 1% 0603 right between U404.6 and J403!
    # B.Cu tight bypass & cross-input BAV99 clamp
    P["C426"] = (U404_X + 2.77, U404_Y - 0.22, 180.0, "B.Cu") # 100nF +5V
    P["C427"] = (U404_X + 2.76, U404_Y - 1.21, 180.0, "B.Cu") # 10nF C0G +5V
    P["C428"] = (U404_X - 2.76, U404_Y + 3.05,   0.0, "B.Cu") # 100nF -5V
    P["C429"] = (U404_X - 2.76, U404_Y + 2.05,   0.0, "B.Cu") # 10nF C0G -5V
    P["D402"] = (U404_X - 2.24, U404_Y - 0.44, -90.0, "B.Cu") # BAV99 cross-input clamp
    P["C440"] = (U403_X + 2.55, U403_Y - 1.91, 180.0, "B.Cu") # 100nF U403.8 +5V
    P["C442"] = (U403_X - 2.55, U403_Y + 1.91,   0.0, "B.Cu") # 100nF U403.4 -5V

    return P

def load_shield_footprint(rx, ry):
    """Load ShieldCan_24x41mm_SMTClips.kicad_mod and attach net 'GND' to pad '1' + position at (X0+rx, Y0+ry)."""
    raw = open(SHIELD_MOD, "r", encoding="utf-8").read()
    fp = parse_sexp(raw)
    # Remove footprint-file-only headers (version, generator, generator_version) for embedding in .kicad_pcb
    fp[:] = [fp[0], QStr("lna_v13_footprints:ShieldCan_24x41mm_SMTClips")] + [
        c for c in fp[2:] if not (isinstance(c, list) and str(c[0]) in ("version", "generator", "generator_version"))
    ]
    # Insert uuid and (at x y) right after (layer ...)
    lay_idx = next(i for i, c in enumerate(fp) if isinstance(c, list) and str(c[0]) == "layer")
    fp.insert(lay_idx + 1, [Atom("uuid"), QStr(str(uuid.uuid4()))])
    fp.insert(lay_idx + 2, [Atom("at"), Atom(fmt_num(X0 + rx)), Atom(fmt_num(Y0 + ry))])
    # Attach (net "GND") to every pad "1"
    for pad in get_children(fp, "pad"):
        if str(pad[1]) == "1":
            pad.append([Atom("net"), QStr("GND")])
            pad.append([Atom("uuid"), QStr(str(uuid.uuid4()))])
    return fp

def escape_kicad_net_name(nname):
    """KiCad 10 PCB escapes '/' inside Net-(...) and unconnected-(...) pin names as '{slash}'."""
    if nname.startswith(("Net-(", "unconnected-(")):
        return nname.replace("/", "{slash}")
    return nname

def sync_nets_from_xml(root, xml_path):
    """Synchronize KiCad 10 PCB footprint pad nets and R611 Description from KiCad XML netlist."""
    if not os.path.exists(xml_path):
        print(f"Warning: {xml_path} not found, skipping net sync.")
        return
    tree = ET.parse(xml_path)
    pin_to_net = {}
    for net_el in tree.findall(".//nets/net"):
        nname = escape_kicad_net_name(net_el.attrib.get("name", ""))
        for node in net_el.findall("node"):
            pin_to_net[(node.attrib["ref"], node.attrib["pin"])] = nname

    updated_pads = 0
    for fp in get_children(root, "footprint"):
        ref = get_fp_ref(fp)
        if ref == "R611":
            for prop in get_children(fp, "property"):
                if len(prop) >= 3 and str(prop[1]) == "Description" and "PA8" in str(prop[2]):
                    prop[2] = QStr(str(prop[2]).replace("PA8", "PB3/USART1_DE"))
        for pad in get_children(fp, "pad"):
            pnum = str(pad[1])
            if (ref, pnum) in pin_to_net:
                target_net = pin_to_net[(ref, pnum)]
                nn = get_child(pad, "net")
                if nn is None:
                    if target_net:
                        pad.append([Atom("net"), QStr(target_net)])
                        updated_pads += 1
                else:
                    cur_net = str(nn[-1])
                    if cur_net != target_net:
                        if target_net:
                            nn[-1] = QStr(target_net)
                        else:
                            pad.remove(nn)
                        updated_pads += 1
    print(f"Synced pad nets from XML: {updated_pads} pad net updates.")

UPGRADE_0603_REFS = {
    "R102", "R403", "R404", "R405", "R406", "R408", "R409", "R410",
    "R411", "R412", "R413", "R415", "R420", "R421", "R422", "R423",
}

def upgrade_resistors_to_0603(root, target_refs, template_ref="R407"):
    """Replace 0402 resistor footprint geometry with board-native R_0603_1608Metric template cleanly."""
    tmpl_src = next(fp for fp in get_children(root, "footprint") if get_fp_ref(fp) == template_ref)
    tmpl = copy.deepcopy(tmpl_src)
    # Normalize template to F.Cu, rot=0°
    set_fp_layer_and_pose(tmpl, 0.0, 0.0, 0.0, "F.Cu")

    upgraded = 0
    for fp in get_children(root, "footprint"):
        ref = get_fp_ref(fp)
        if ref not in target_refs:
            continue
        # Preserve original metadata (including attr for DNP!) & pad net bindings
        keep_props = {str(p[1]): copy.deepcopy(p) for p in get_children(fp, "property")}
        keep_meta = [copy.deepcopy(c) for c in fp[1:] if isinstance(c, list) and str(c[0]) in ("path", "sheetname", "sheetfile", "uuid", "tedit", "attr")]
        pad_nets = {}
        for pad in get_children(fp, "pad"):
            nn = get_child(pad, "net")
            pad_nets[str(pad[1])] = copy.deepcopy(nn) if nn else None

        # Clone fresh 0603 geometry from normalized template
        new_fp = copy.deepcopy(tmpl)
        # Re-attach original metadata (replace template's path/sheetname/sheetfile/uuid/attr)
        new_fp[:] = [new_fp[0], new_fp[1]] + [
            c for c in new_fp[2:] if not (isinstance(c, list) and str(c[0]) in ("property", "path", "sheetname", "sheetfile", "uuid", "tedit", "attr"))
        ]
        # Insert kept properties (re-using template's Reference/Value positions/styles!)
        tmpl_props = {str(p[1]): p for p in get_children(tmpl, "property")}
        prop_nodes = []
        for pname, pnode in keep_props.items():
            if pname in ("Reference", "Value") and pname in tmpl_props:
                tp = copy.deepcopy(tmpl_props[pname])
                tp[2] = pnode[2]
                # keep hide if original was hidden
                if get_child(pnode, "hide") and not get_child(tp, "hide"):
                    tp.append([Atom("hide"), Atom("yes")])
                prop_nodes.append(tp)
            else:
                prop_nodes.append(pnode)
        # Insert after (at ...)
        at_idx = next(i for i, c in enumerate(new_fp) if isinstance(c, list) and str(c[0]) == "at")
        new_fp[at_idx + 1:at_idx + 1] = prop_nodes + keep_meta

        # Re-attach pad nets & assign fresh pad/graphic UUIDs
        for ch in new_fp[2:]:
            if isinstance(ch, list) and ch:
                u = get_child(ch, "uuid")
                if u is not None and str(ch[0]) != "footprint":
                    u[1] = QStr(str(uuid.uuid4()))
                if str(ch[0]) == "pad":
                    pnum = str(ch[1])
                    old_nn = get_child(ch, "net")
                    if old_nn is not None:
                        ch.remove(old_nn)
                    if pad_nets.get(pnum) is not None:
                        ch.append(pad_nets[pnum])
        fp[:] = new_fp
        upgraded += 1
    print(f"Upgraded {upgraded} resistors to {tmpl[1]} (template: {template_ref}).")

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    dst = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DST

    print(f"Loading source PCB: {src}")
    root = parse_sexp(open(src, "r", encoding="utf-8").read())

    # 0a. Upgrade 16 analog resistors (Zone C + R102) from 0402 -> 0603 Thin-Film!
    upgrade_resistors_to_0603(root, UPGRADE_0603_REFS, template_ref="R407")

    # 0b. Sync schematic netlist (picks up U601 pin-swap cleanly!)
    sync_nets_from_xml(root, NETLIST_XML)

    # 1. Remove old tracks, arcs, vias, zones, and old Dwgs.User / Cmts.User / F.SilkS lines
    keep_children = [root[0]]
    edge_updated = False
    for item in root[1:]:
        if not isinstance(item, list) or not item:
            keep_children.append(item)
            continue
        tag = str(item[0])
        if tag in ("segment", "arc", "via", "zone"):
            continue
        if tag in ("gr_line", "gr_rect", "gr_arc", "gr_text", "gr_poly"):
            lay = get_child(item, "layer")
            if lay and str(lay[1]) == "Edge.Cuts":
                # Update Edge.Cuts rounded rect to 88.0 x 62.0 mm!
                if tag == "gr_rect":
                    st = get_child(item, "start")
                    en = get_child(item, "end")
                    st[1], st[2] = Atom(fmt_num(X0)), Atom(fmt_num(Y0))
                    en[1], en[2] = Atom(fmt_num(X0 + BW)), Atom(fmt_num(Y0 + BH))
                    edge_updated = True
                keep_children.append(item)
            # drop old Dwgs.User / Cmts.User / F.SilkS annotations from old 80x54 layout
            continue
        # Remove any previous SH1 shield footprint if re-running
        if tag == "footprint" and get_fp_ref(item) == "SH1":
            continue
        keep_children.append(item)

    root[:] = keep_children
    assert edge_updated, "Failed to update Edge.Cuts gr_rect!"

    # 2. Apply Scheme A Placement to all 239 schematic footprints
    P = build_placement()
    seen = set()
    missing_in_table = []
    for fp in get_children(root, "footprint"):
        ref = get_fp_ref(fp)
        if ref in P:
            rx, ry, rot, lay = P[ref]
            set_fp_layer_and_pose(fp, rx, ry, rot, lay)
            tidy_ref_text(fp, lay)
            seen.add(ref)
        else:
            missing_in_table.append(ref)

    extra_in_table = sorted(set(P.keys()) - seen)
    print(f"Placed {len(seen)} footprints. Missing in table: {missing_in_table}. Extra in table: {extra_in_table}")
    if missing_in_table:
        raise RuntimeError(f"Unplaced footprints: {missing_in_table}")

    # 3. Embed SMT-Clip RF Shield Can footprint SH1 at Zone B center (38.00, 39.00)
    sh1 = load_shield_footprint(38.00, 39.00)
    root.append(sh1)
    print("Embedded SH1 (ShieldCan_24x41mm_SMTClips) at board-rel (38.00, 39.00).")

    # 4. Add crisp Zone divider guidelines on Dwgs.User
    guides = [
        ((0.5, 17.8), (87.5, 17.8)),  # Top strip / Analog highway boundary
        ((25.0, 17.8), (25.0, 61.5)), # Zone A / B boundary
        ((50.8, 17.8), (50.8, 61.5)), # Zone B / C boundary
        ((32.5, 0.5), (32.5, 17.8)),  # Zone E / Battery boundary
        ((44.2, 0.5), (44.2, 17.8)),  # Battery / LDO boundary
    ]
    for (x1, y1), (x2, y2) in guides:
        root.append([
            Atom("gr_line"),
            [Atom("start"), Atom(fmt_num(X0 + x1)), Atom(fmt_num(Y0 + y1))],
            [Atom("end"), Atom(fmt_num(X0 + x2)), Atom(fmt_num(Y0 + y2))],
            [Atom("stroke"), [Atom("width"), Atom("0.1")], [Atom("type"), Atom("dash")]],
            [Atom("layer"), QStr("Dwgs.User")],
            [Atom("uuid"), QStr(str(uuid.uuid4()))],
        ])

    # 5. Write output PCB
    with open(dst, "w", encoding="utf-8") as f:
        f.write(dump_sexp(root) + "\n")
    print(f"Wrote Stage 2 Scheme A PCB: {dst}")

if __name__ == "__main__":
    main()
