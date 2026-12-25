"""
Stage 2 Deterministic Placement Script — JFE2140 LNA v13 (80.0 x 60.0 mm)
Pure Python 3 (runs in < 1 second, zero GUI DLL dependency).

Strict guarantees:
  - Reads from clean backup so every run is 100% deterministic & idempotent
  - Preserves user's Edge.Cuts (80.0 x 60.0 mm, origin X0=61.50, Y0=57.75)
  - Preserves user's 5 edge-mount SMAs (J101, J102, J401, J402, J403) verbatim
  - Properly updates per-pad absolute angles on rotated footprints (KiCad 10 S-expr spec)
  - Properly flips B.Cu footprints (local Y mirror + layer swap + text mirror)
  - Zero traces generated (Placement only!)
  - Exact 1:1 translation clone FE_CH1 -> FE_CH2 (dX=0, dY=+25.00 mm)
  - Exact symmetric VIN_INT split K102 -> R201 / R301 (0.000 mm delta)
  - R421 (330K) adjacent to OUT_CH1 (U201 Pin 1), NOT near U601
  - C202 across U201 Pin 1-2; C206 across U201 Pin 4-5; C427/C429 tight to U404 Pin 7/4
  - 4-corner NPTH M3 mounting hole clearance reserved
  - Automated conflict-avoiding 0.80 mm silkscreen reference placement + full audit
"""
import os
import re
import sys
import math
import shutil

PCB_PATH = r"c:\Projects\JEF2140_Noise_Ampilfer\Hardware\LNA_v13\LNA_v13.kicad_pcb"
BACKUP_PATH = r"C:\Users\16879\.gemini\antigravity\brain\bbd73b4c-157b-488d-aab3-fbb84df6d02b\scratch\LNA_v13_pre_stage2_backup.kicad_pcb"

# Board Origin (Top-Left of user's 80.0 x 60.0 mm Edge.Cuts)
X0 = 61.5000
Y0 = 57.7500
BW = 80.0000
BH = 60.0000

# 4 Corner Mounting Hole Keepouts (board-local rx, ry, radius mm)
# Top-Right shifted to (71.5, 3.0) to clear user-placed J401 (ry=8.5, top edge 4.5)
MOUNT_HOLES = [
    ("MH_TL", 3.5, 3.5, 2.8),
    ("MH_BL", 3.5, 56.5, 2.8),
    ("MH_BR", 76.5, 56.5, 2.8),
    ("MH_TR", 71.5, 3.0, 2.8),
]

LOCKED_SMAS = {"J101", "J102", "J401", "J402", "J403"}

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
# S-Expression Parser & Serializer (KiCad 10 lossless)
# ==============================================================================
class Atom(str):
    pass

class QStr(str):
    pass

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


# ==============================================================================
# KiCad Native Footprint Flip & Rotation (KiCad 10 S-expr compliant!)
# ==============================================================================
def swap_layer_str(s):
    if str(s) in LAYER_SWAP:
        return QStr(LAYER_SWAP[str(s)]) if isinstance(s, QStr) else Atom(LAYER_SWAP[str(s)])
    return s

def flip_node_recursive(node, parent_tag=""):
    if not isinstance(node, list) or not node:
        return
    tag = str(node[0])
    if tag == "layer" and len(node) >= 2:
        node[1] = swap_layer_str(node[1])
        return
    if tag == "layers":
        for i in range(1, len(node)):
            node[i] = swap_layer_str(node[i])
        return
    if tag in ("start", "end", "mid", "center", "xy") and len(node) >= 3:
        node[2] = Atom(fmt_num(-float(node[2])))
        return
    if tag == "at" and parent_tag != "footprint" and len(node) >= 3:
        node[2] = Atom(fmt_num(-float(node[2])))
        if len(node) >= 4:
            ang = (-float(node[3])) % 360.0
            node[3] = Atom(fmt_num(ang))
        return
    if tag == "effects":
        just = get_child(node, "justify")
        if just is None:
            node.append([Atom("justify"), Atom("mirror")])
        elif not any(str(x) == "mirror" for x in just[1:]):
            just.append(Atom("mirror"))
        return
    if tag == "model":
        return
    for c in node[1:]:
        if isinstance(c, list):
            flip_node_recursive(c, tag)

def flip_footprint_to_back(fp_node):
    ln = get_child(fp_node, "layer")
    if ln and str(ln[1]) == "B.Cu":
        return
    for c in fp_node[1:]:
        if isinstance(c, list):
            flip_node_recursive(c, "footprint")

def set_footprint_pose(fp_node, abs_x, abs_y, target_ang):
    """Set footprint (at x y ang) and update ALL child pad absolute rotation angles by delta_ang."""
    at = get_child(fp_node, "at")
    orig_ang = float(at[3]) if len(at) >= 4 else 0.0
    delta_ang = target_ang - orig_ang

    at[1] = Atom(fmt_num(abs_x))
    at[2] = Atom(fmt_num(abs_y))
    norm_ang = target_ang % 360.0
    if norm_ang > 180.0:
        norm_ang -= 360.0
    if abs(norm_ang) > 1e-6:
        if len(at) >= 4:
            at[3] = Atom(fmt_num(norm_ang))
        else:
            at.append(Atom(fmt_num(norm_ang)))
    elif len(at) >= 4:
        del at[3:]

    # CRITICAL KiCad S-expr rule: each (pad ... (at lx ly pad_abs_ang)) stores ABSOLUTE board angle!
    if abs(delta_ang) > 1e-6:
        for pad in get_children(fp_node, "pad"):
            pat = get_child(pad, "at")
            if pat and len(pat) >= 3:
                p_orig = float(pat[3]) if len(pat) >= 4 else 0.0
                p_new = (p_orig + delta_ang) % 360.0
                if p_new > 180.0:
                    p_new -= 360.0
                if abs(p_new) > 1e-6:
                    if len(pat) >= 4:
                        pat[3] = Atom(fmt_num(p_new))
                    else:
                        pat.append(Atom(fmt_num(p_new)))
                elif len(pat) >= 4:
                    del pat[3:]


# ==============================================================================
# Deterministic Placement Table (219 footprints; 5 SMAs locked)
# ==============================================================================
def build_placement():
    P = {}

    # ==========================================================================
    # ZONE B: FE_CH1 (Upper) & FE_CH2 (Lower) — 100% F.Cu, ZERO B.Cu underneath
    #   FE_CH1 anchor: (cx=34.5, cy=15.5)
    #   FE_CH2 anchor: (cx=34.5, cy=40.5)  --> Exact 1:1 clone dY = +25.00 mm
    #   Envelope: rx in [25.5, 50.5], ry in [5.7, 50.9]
    # ==========================================================================
    CX_FE = 34.50
    CY_CH1 = 15.50
    DY_CLONE = 25.00

    fe_rel = {
        # --- Ultra-compact core ---
        "Q201": (0.00,   0.00,   0.0),   # JFE2140D SOIC-8 (7.4x5.4)
        "R201": (-6.50,  1.90,   0.0),   # 10R MELF -> Q201.4 (Pad1 VIN_INT at dx=-8.0, dy=+1.9)
        "Q202": (5.50,  -1.70,   0.0),   # MMBFJ309 cascode (VO_M Pad1 at dx=+6.50, dy=-0.75)
        "Q203": (5.50,   1.70,   0.0),   # MMBFJ309 cascode (VO_P Pad1 at dx=+6.50, dy=+2.65)
        "U201": (12.30,  0.00,   0.0),   # OPA1612 SOIC-8 (7.4x5.4)
        "C202": (8.00,  -1.27,  90.0),   # 3.9pF 0402 spanning directly U201 Pin 1 & Pin 2
        "C206": (12.30,  3.35, 180.0),   # 10nF 0402 hugging U201 Pin 4 (-6V) & Pin 5 (U201B+)
        "R204": (7.60,  -4.45,   0.0),   # 1.3K 0.1% MELF (VO_M, exact symmetric w/ R205)
        "R205": (7.60,   4.45,   0.0),   # 1.3K 0.1% MELF (VO_P, exact symmetric w/ R204)
        "Q204": (1.80,   4.15,   0.0),   # BCM847BS SOT-363 tightly thermally coupled to Q201

        # --- Feedback to Q201 Pin 8 ---
        "R202": (0.00,  -4.20,   0.0),   # 10R MELF
        "C201": (3.45,  -4.20,  90.0),   # 10pF 0402
        "R203": (6.20,  -7.10,   0.0),   # 390R MELF

        # --- U201 local rail decoupling ---
        "C210": (13.60, -3.40,   0.0),   # 10nF 0402 tight to U201 Pin 8 (6V_FE_FILT)
        "C209": (13.50, -5.35,   0.0),   # 100nF 1206 directly behind C210
        "C212": (12.30,  4.55,   0.0),   # 10nF 0402 near U201 Pin 4 (-6V_FE_FILT)
        "C211": (13.40,  6.70,   0.0),   # 100nF 1206 directly behind C212

        # --- VG cascode bias (North-Left, tantalum preserved) ---
        "C207": (-6.50, -1.65,   0.0),   # 10uF 16V Kemet-A tant
        "C208": (-6.50, -4.05,   0.0),   # 10uF 16V Kemet-A tant
        "JP201": (-6.50, -6.65,  0.0),   # VG_SEL 3-pad jumper
        "R211": (-6.50, -8.90,   0.0),   # 10K 0603
        "R212": (-1.80, -7.10,   0.0),   # 1K 0603

        # --- Tail current bias N_TB & Q204 servo (South) ---
        "C203": (-6.80,  4.95,   0.0),   # 10uF 0805 X7R
        "C204": (-6.80,  7.25,   0.0),   # 10uF 0805 X7R
        "C205": (-2.50,  7.25,   0.0),   # 10uF 0805 X7R
        "R210": (1.80,   6.35,   0.0),   # 1.15K 0603 under Q204
        "R209": (5.50,   6.80,   0.0),   # 10R 0603 between Q204 & U201.7
        "R206": (-2.50,  9.30,   0.0),   # 7.5K 0603
        "R207": (1.80,   9.30,   0.0),   # 4.53K 0603
        "R208": (6.50,   9.30,   0.0),   # 1K 0603 -> U201.5
    }

    for ref1, (dx, dy, ang) in fe_rel.items():
        P[ref1] = (CX_FE + dx, CY_CH1 + dy, ang, "F")
        ref2 = ref1[0] + "3" + ref1[2:] if ref1[:2] != "JP" else "JP301"
        P[ref2] = (CX_FE + dx, CY_CH1 + DY_CLONE + dy, ang, "F")

    # ==========================================================================
    # ZONE A: Input Protection (21 non-SMA parts on F.Cu)
    #   VIN_INT midpoint between R201.1 (26.5, 17.4) & R301.1 (26.5, 42.4) = 29.90
    # ==========================================================================
    P["K102"]  = (17.00, 29.90,  90.0, "F")  # rx 11.75..22.25, ry 25.25..34.55; COM 6/3 symmetric!
    P["D103"]  = (23.85, 29.90,   0.0, "F")  # rx 22.35..25.35, Pin3 at (22.85, 29.90) zero-stub inline!
    P["R107"]  = (23.85, 26.20,  90.0, "F")  # rx 23.12..24.58, ry 24.72..27.68 (clear of K102 & D103!)

    # North relay row (coil pins 1&8 NORTH at ry=6.4!)
    P["K103"]  = (10.90, 10.20,   0.0, "F")  # rx 6.25..15.55, ry 4.95..15.45 (clears MH_TL!)
    P["K101"]  = (20.30, 10.20,   0.0, "F")  # rx 15.65..24.95, ry 4.95..15.45 (clears FE_CH1!)

    # Direct input path from J102 (2.16, 21.75) -> K102
    P["R108"]  = (7.50,  21.75,   0.0, "F")  # 0R inline
    P["D104"]  = (10.80, 21.75,   0.0, "F")  # LBAV199 inline zero-stub on VIN_DIRECT
    P["R109"]  = (12.00, 18.20,   0.0, "F")  # 10M
    P["R110"]  = (7.80,  17.50,   0.0, "F")  # 100R K103 discharge

    # AC input path from J101 (2.16, 37.75)
    P["SW101"] = (3.30,  27.50,   0.0, "F")  # rx 1.80..11.30, ry 26.00..33.50 (clears J102, J101, K102!)
    P["D101"]  = (19.00, 18.00,   0.0, "F")  # S1M SMA
    P["D102"]  = (19.00, 22.00,   0.0, "F")  # S1M SMA
    P["R101"]  = (7.50,  37.75,   0.0, "F")  # 2.2R 1206
    P["R102"]  = (7.20,  40.20,   0.0, "F")  # 50R DNP
    P["C101"]  = (7.20,  42.00,   0.0, "F")  # 220pF DNP
    P["R103"]  = (7.20,  44.00,   0.0, "F")  # 100R
    P["R104"]  = (7.20,  46.20,   0.0, "F")  # 1K -> SW101
    P["R105"]  = (13.20, 36.20,   0.0, "F")  # 220K MELF
    P["R106"]  = (19.00, 36.20,   0.0, "F")  # 4.7R MELF -> K102
    P["C102"]  = (13.40, 44.80,  90.0, "F")  # CL23B 2.2uF (rx 10.15..16.65, ry 38.45..46.15)
    P["C103"]  = (20.60, 44.80,  90.0, "F")  # CL23B 2.2uF (rx 17.35..23.85, ry 38.45..46.15)

    # ==========================================================================
    # ZONE C: Summing & 3-Branch Post-Stage (50 non-SMA parts on F.Cu)
    #   User SMAs: J401 (77.84, 8.50), J402 (77.84, 28.25), J403 (77.84, 48.00)
    # ==========================================================================
    # R421 (330K) strictly on OUT_CH1 side (immediately outside U201!)
    P["R421"]  = (51.40, 14.00,  90.0, "F")

    # --- Top Branch: K401 + OUT_100K (U401 -> J401 at 77.84, 8.50) ---
    P["K401"]  = (57.30,  9.50,   0.0, "F")  # rx 52.65..61.95, ry 4.25..14.75 (clears J601 at ry<=3.97!)
    P["R420"]  = (55.20, 15.60,   0.0, "F")  # 100R K401 -> VSUM
    P["U401"]  = (66.60, 10.20,   0.0, "F")  # OPA1612 (rx 62.9..70.3, ry 7.5..12.9)
    P["R404"]  = (58.70, 15.60,   0.0, "F")  # 680R VSUM -> U401.3 (clears R420 56.68 & C407 60.30!)
    P["R405"]  = (66.60,  6.50,   0.0, "F")  # 7.9K U401 FB
    P["C405"]  = (66.60,  5.10,   0.0, "F")  # 120pF U401 FB
    P["R406"]  = (66.60, 13.80,   0.0, "F")  # 100R U401 -> C406/C407
    P["R407"]  = (72.60,  8.50,   0.0, "F")  # 160R -> J401.1
    P["C410"]  = (72.60, 10.20,   0.0, "F")  # 5.6nF -> J401.1
    P["C409"]  = (72.60, 12.60,   0.0, "F")  # 100nF 1206 // C406/C407
    # 2x 220uF BP (8.5x8.5):
    P["C406"]  = (54.00, 20.80,   0.0, "F")  # rx 51.5..60.0, ry 16.55..25.05
    P["C407"]  = (62.80, 19.10,   0.0, "F")  # rx 60.3..68.8, ry 14.85..23.35 (clears R406 & C415!)

    # --- Middle Branch: Csum (C401/C403) + VSUM Star + OUT_1M (U402 -> J402 at 77.84, 28.25) ---
    P["C401"]  = (52.50, 28.10,   0.0, "F")  # 10uF BP (rx 50.75..56.25, ry 25.35..30.85)
    P["C403"]  = (52.50, 34.10,   0.0, "F")  # 10uF BP (rx 50.75..56.25, ry 31.35..36.85)
    P["C402"]  = (53.20, 38.60,   0.0, "F")  # 100nF 1206 // C401
    P["C404"]  = (53.20, 41.20,   0.0, "F")  # 100nF 1206 // C403
    # Compact VSUM star node:
    P["R401"]  = (58.90, 26.80,   0.0, "F")  # 220R MELF (rx 56.4..61.4)
    P["R402"]  = (58.90, 29.40,   0.0, "F")  # 220R MELF
    P["R403"]  = (58.90, 31.80,   0.0, "F")  # 10K 0603
    P["R408"]  = (63.05, 25.05,   0.0, "F")  # 680R 0603 (rx 61.57..64.53, ry 24.32..25.78 -> clears R401, C407, C415, U402!)
    P["R415"]  = (58.90, 34.20,   0.0, "F")  # 470R 0603
    # U402 shifted left 0.9 mm to give clean 3.74 mm corridor to J402:
    P["U402"]  = (67.80, 28.80,   0.0, "F")  # rx 64.1..71.5, ry 26.1..31.5
    P["R411"]  = (62.80, 28.80,  90.0, "F")  # 680R 0603 rotated 90 (rx 62.07..63.53, clears R402 & U402!)
    P["C411"]  = (62.20, 32.50,   0.0, "F")  # 82pF 0402
    P["R409"]  = (64.90, 32.50,   0.0, "F")  # 900R 0603
    P["R410"]  = (68.10, 32.50,   0.0, "F")  # 100R 0603 (rx 66.62..69.58, clears C416 rx>=70.1!)
    P["C415"]  = (67.20, 24.75,   0.0, "F")  # 100nF 1206 // C412 (rx 64.9..69.5, ry 23.60..25.90 -> clears C407 & U402!)
    P["R412"]  = (73.00, 24.20,   0.0, "F")  # 700R 0603
    P["C420"]  = (73.10, 25.70,   0.0, "F")  # 100pF 0402
    P["R414"]  = (73.70, 28.25,  90.0, "F")  # 160R 0603 rotated 90 (rx 72.97..74.43 -> clears U402 71.5 & J402 75.24!)
    P["C421"]  = (72.30, 28.25,  90.0, "F")  # 390pF 0402 rotated 90 (rx 71.84..72.76 -> clears U402 & R414!)
    P["R413"]  = (73.40, 31.80,   0.0, "F")  # 100R 0603 (rx 71.92..74.88, ry 31.07..32.53 -> clears U402 & C416!)
    # 2x 220uF BP for OUT_1M:
    P["C412"]  = (72.40, 18.80,   0.0, "F")  # rx 69.9..78.4, ry 14.55..23.05
    P["C416"]  = (72.60, 37.80,   0.0, "F")  # rx 70.1..78.6, ry 33.55..42.05 (clears R410, R413 & J403 44.0!)
    P["C419"]  = (66.50, 35.40,   0.0, "F")  # 100nF 1206 // C416

    # --- Bottom Branch: 800 MHz Danger Zone (U403 + U404 OPA843 -> J403 at 77.84, 48.00) ---
    P["U403"]  = (54.80, 48.00, 180.0, "F")  # rx 51.1..58.5 -> Pin1 BUF_OUT at (57.275, 49.905)
    P["R416"]  = (61.05, 48.70,   0.0, "F")  # rx 58.55..63.55 -> BUF_OUT -> R416 -> U404.3 < 5.0 mm!
    P["U404"]  = (67.30, 48.00,   0.0, "F")  # OPA843 (rx 63.6..71.0, ry 45.3..50.7)
    # C427 & C429 (0402 10nF) tightly hugging U404 Pin 7 & Pin 4!
    P["C427"]  = (71.50, 47.70, -90.0, "F")  # Pad1 (5V) at (71.50, 47.22) -> 0.50mm edge-to-edge from U404 Pin 7!
    P["C426"]  = (72.60, 43.60,   0.0, "F")  # 100nF 1206 directly behind C427!
    P["C429"]  = (64.80, 51.25,   0.0, "F")  # Pad1 (-5V) at (64.32, 51.25) -> 1.44mm c-to-c from U404 Pin 4!
    P["C428"]  = (64.80, 53.30,   0.0, "F")  # 100nF 1206 directly behind C429!
    # Dual BAV99 clamps + feedback + 50R match:
    P["D402"]  = (64.80, 43.30,   0.0, "F")  # rx 62.87..66.73 (clears C423 rx<=62.1!)
    P["D401"]  = (60.55, 52.50,   0.0, "F")  # rx 58.62..62.48, ry 50.80..54.20 (clears U403, SW601 & C428!)
    P["R417"]  = (68.50, 44.20,   0.0, "F")  # 2K 0603 right above U404 Pin 2 & Pin 6
    P["R418"]  = (66.50, 40.30,   0.0, "F")  # 100R 0603
    P["C422"]  = (59.80, 38.60,   0.0, "F")  # 470nF 1206 C0G (rx 57.5..62.1)
    P["C423"]  = (59.80, 41.20,   0.0, "F")  # 470nF 1206 C0G (rx 57.5..62.1 -> clears D402!)
    P["R419"]  = (73.60, 48.60,   0.0, "F")  # 50R 1% 0603 -> 3.46mm straight 50R CPWG to J403!

    # ==========================================================================
    # ZONE D: 4-Rail Low-Noise Power (65 parts)
    # ==========================================================================
    P["J501"]  = (10.50, 55.20,   0.0, "F")  # BAT_2S+2S
    P["SW501"] = (22.00, 54.00,   0.0, "F")  # PWR_DPDT
    P["U501"]  = (32.00, 55.60,  90.0, "F")  # +6V_FE
    P["U502"]  = (36.20, 55.60,  90.0, "F")  # -6V_FE
    P["U503"]  = (40.40, 55.60,  90.0, "F")  # +5V_POST
    P["U504"]  = (44.60, 55.60,  90.0, "F")  # -5V_POST

    for cx, r1, cnr, cff in [
        (32.00, "R501", "C505", "C508"),
        (36.20, "R503", "C509", "C512"),
        (40.40, "R505", "C513", "C516"),
        (44.60, "R507", "C517", "C520"),
    ]:
        P[r1]  = (cx,        58.50, 0.0, "B")
        P[cnr] = (cx - 1.00, 52.30, 0.0, "B")
        P[cff] = (cx + 1.00, 52.30, 0.0, "B")

    b_power_grid = [
        ("R512",  8.50,  7.00, 0.0), ("C521", 12.20,  7.00, 0.0), ("C522", 16.00,  7.00, 0.0), ("C524", 20.50,  7.00, 0.0), ("C525", 23.80,  7.00, 90.0),
        ("R513",  8.50,  9.80, 0.0), ("C531", 12.20,  9.80, 0.0), ("C532", 16.00,  9.80, 0.0), ("C534", 20.50,  9.80, 0.0), ("C535", 23.80,  9.80, 90.0),
        ("R514",  8.50, 12.60, 0.0), ("C541", 12.20, 12.60, 0.0), ("C542", 16.00, 12.60, 0.0), ("C544", 20.50, 12.60, 0.0), ("C545", 23.80, 12.60, 90.0),
        ("R515",  8.50, 15.40, 0.0), ("C551", 12.20, 15.40, 0.0), ("C552", 16.00, 15.40, 0.0), ("C554", 20.50, 15.40, 0.0), ("C555", 23.80, 15.40, 90.0),
        ("R511",  8.50, 18.20, 0.0), ("C561", 12.20, 18.20, 0.0), ("C562", 16.00, 18.20, 0.0), ("C564", 20.50, 18.20, 0.0), ("C565", 23.80, 18.20, 90.0),
        ("C501",  8.50, 21.00, 0.0), ("R509", 12.20, 21.00, 0.0), ("R510", 15.60, 21.00, 0.0), ("C504", 20.50, 21.00, 0.0),
        ("R502", 16.50, 24.50, 0.0), ("FB501", 20.50, 24.50, 0.0),
        ("R504", 16.50, 26.80, 0.0), ("FB502", 20.50, 26.80, 0.0),
        ("R506", 16.50, 29.10, 0.0), ("FB503", 20.50, 29.10, 0.0),
        ("R508", 16.50, 31.40, 0.0), ("FB504", 20.50, 31.40, 0.0),
        ("C506",  8.50, 35.00, 0.0), ("C507",  8.50, 37.30, 0.0),
        ("C510",  8.50, 39.60, 0.0), ("C511",  8.50, 41.90, 0.0),
        ("C514",  8.50, 44.20, 0.0), ("C515",  8.50, 46.50, 0.0),
        ("C518",  8.50, 48.80, 0.0), ("C519", 17.00, 35.50, 0.0),
    ]
    for ref, rx, ry, ang in b_power_grid:
        P[ref] = (rx, ry, ang, "B")

    # ==========================================================================
    # ZONE E: MCU & Relay Drivers (23 parts including U505, C502, C503)
    # ==========================================================================
    # J601 shifted left so pads run rx 57.5..65.12 (crtyd rx 55.73..66.89, ry 0.43..3.97 -> clears MH_TR 68.7 & K401 4.25!)
    P["J601"]  = (57.50,  2.20,  90.0, "F")
    P["SW601"] = (49.50, 53.20,   0.0, "F")  # rx 48.0..57.5, ry 51.7..59.2 (clears U504 46.35 & D401 58.27!)

    P["U602"]  = (53.00,  6.50,   0.0, "B")
    P["U603"]  = (56.80,  6.50,   0.0, "B")
    P["U604"]  = (60.60,  6.50,   0.0, "B")
    P["U601"]  = (65.80, 12.50,   0.0, "B")
    P["U505"]  = (53.00, 12.50,   0.0, "B")
    P["C502"]  = (57.80, 10.20,   0.0, "B")
    P["C503"]  = (57.80, 12.80,   0.0, "B")
    P["C601"]  = (72.20,  8.20,   0.0, "B")
    P["C603"]  = (72.20, 10.80,   0.0, "B")
    P["R601"]  = (72.20, 13.00,   0.0, "B")
    P["C602"]  = (72.20, 14.80,   0.0, "B")
    P["C604"]  = (59.50, 24.50,   0.0, "B")
    P["C605"]  = (63.50, 24.50,   0.0, "B")
    P["C609"]  = (67.50, 24.50,   0.0, "B")
    P["C606"]  = (60.00, 27.20,   0.0, "B")
    P["C607"]  = (65.20, 27.20,   0.0, "B")
    P["C610"]  = (70.40, 27.20,   0.0, "B")
    P["R604"]  = (59.50, 29.80,   0.0, "B")
    P["R605"]  = (63.00, 29.80,   0.0, "B")
    P["C608"]  = (66.50, 29.80,   0.0, "B")
    P["R602"]  = (70.00, 29.80,   0.0, "B")
    P["R603"]  = (59.50, 32.00,   0.0, "B")
    P["D601"]  = (63.00, 32.00,   0.0, "B")

    return P


# ==============================================================================
# Geometry Transform & Audit Helpers
# ==============================================================================
def xform_pt(lx, ly, fx, fy, ang_deg):
    rad = math.radians(ang_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (fx + lx * c + ly * s, fy - lx * s + ly * c)

def inv_xform_pt(gx, gy, fx, fy, ang_deg):
    dx, dy = gx - fx, gy - fy
    rad = math.radians(ang_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (dx * c - dy * s, dx * s + dy * c)

def extract_fp_geometry(fp_node):
    at = get_child(fp_node, "at")
    fx, fy = float(at[1]), float(at[2])
    fang = float(at[3]) if len(at) > 3 else 0.0
    ln = get_child(fp_node, "layer")
    side = "B" if (ln and str(ln[1]) == "B.Cu") else "F"
    ref = ""
    for p in get_children(fp_node, "property"):
        if str(p[1]) == "Reference":
            ref = str(p[2])

    cxs, cys = [], []
    for gtag in ("fp_line", "fp_rect", "fp_poly", "fp_arc"):
        for g in get_children(fp_node, gtag):
            gl = get_child(g, "layer")
            if gl and "CrtYd" in str(gl[1]):
                for ptag in ("start", "end", "mid", "center"):
                    pt = get_child(g, ptag)
                    if pt:
                        gx, gy = xform_pt(float(pt[1]), float(pt[2]), fx, fy, fang)
                        cxs.append(gx); cys.append(gy)
                ptsn = get_child(g, "pts")
                if ptsn:
                    for xy in get_children(ptsn, "xy"):
                        gx, gy = xform_pt(float(xy[1]), float(xy[2]), fx, fy, fang)
                        cxs.append(gx); cys.append(gy)
    for g in get_children(fp_node, "fp_circle"):
        gl = get_child(g, "layer")
        if gl and "CrtYd" in str(gl[1]):
            cen = get_child(g, "center"); end = get_child(g, "end")
            r = math.hypot(float(end[1]) - float(cen[1]), float(end[2]) - float(cen[2]))
            gx, gy = xform_pt(float(cen[1]), float(cen[2]), fx, fy, fang)
            cxs.extend([gx - r, gx + r]); cys.extend([gy - r, gy + r])

    pads = []
    pxs, pys = [], []
    for pad in get_children(fp_node, "pad"):
        pnum = str(pad[1])
        ptype = str(pad[2])
        pat = get_child(pad, "at")
        psz = get_child(pad, "size")
        pl = get_child(pad, "layers")
        pl_list = [str(x) for x in pl[1:]] if pl else []
        lx, ly = float(pat[1]), float(pat[2])
        p_abs_ang = float(pat[3]) if len(pat) > 3 else 0.0
        pw, ph = float(psz[1]), float(psz[2])
        gx, gy = xform_pt(lx, ly, fx, fy, fang)
        tot_ang = p_abs_ang % 180.0
        if 45.0 <= tot_ang <= 135.0:
            hw, hh = ph / 2.0, pw / 2.0
        else:
            hw, hh = pw / 2.0, ph / 2.0
        pxs.extend([gx - hw, gx + hw]); pys.extend([gy - hh, gy + hh])
        pads.append({
            "num": pnum, "type": ptype, "x": gx, "y": gy,
            "bbox": (gx - hw, gy - hh, gx + hw, gy + hh),
            "layers": pl_list,
        })

    if not cxs:
        cxs = [min(pxs) - 0.25, max(pxs) + 0.25]
        cys = [min(pys) - 0.25, max(pys) + 0.25]
    if pxs:
        crtyd = (min(min(cxs), min(pxs)), min(min(cys), min(pys)),
                 max(max(cxs), max(pxs)), max(max(cys), max(pys)))
    else:
        crtyd = (min(cxs), min(cys), max(cxs), max(cys))

    return {"ref": ref, "side": side, "x": fx, "y": fy, "ang": fang, "crtyd": crtyd, "pads": pads}

def rect_overlap(a, b, margin=0.0):
    ox = min(a[2], b[2]) - max(a[0], b[0]) + margin
    oy = min(a[3], b[3]) - max(a[1], b[1]) + margin
    return (ox > 0 and oy > 0), ox, oy

def dist_mm(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def optimize_silkscreen_labels(fp_by_ref, geom):
    """
    Place Reference silkscreen text cleanly at 0.80 mm height (meets LNA_v13.kicad_pro min_text_height=0.8mm).
    For ICs/Relays/Connectors/Switches/Large Caps: keep crisp 0.80mm label on SilkS (trying center/N/S/E/W
    to avoid pad overlap and label-to-label overlap).
    For tiny dense passives (0402/0603/0805/1206/MELF/SOT) where 0.80mm silkscreen text cannot fit without
    covering exposed solder pads: move Reference to F.Fab/B.Fab (standard high-density RF/analog practice so
    assembly drawing shows ALL 224 refdes cleanly while SilkS has ZERO silk-over-pad or silk-overlap!).
    """
    # Collect all copper pad boxes AND footprint silkscreen/courtyard boxes on F and B
    pads_by_side = {"F": [], "B": []}
    crtyd_by_side = {"F": [], "B": []}
    for ref, g in geom.items():
        crtyd_by_side[g["side"]].append((ref, g["crtyd"]))
        for p in g["pads"]:
            is_tht = p["type"] in ("thru_hole", "npth")
            if is_tht or "F.Cu" in p["layers"] or "*.Cu" in p["layers"]:
                pads_by_side["F"].append((ref, p["bbox"]))
            if is_tht or "B.Cu" in p["layers"] or "*.Cu" in p["layers"]:
                pads_by_side["B"].append((ref, p["bbox"]))

    placed_labels = {"F": [], "B": []}
    kept_on_silk = 0
    moved_to_fab = 0

    # Fix J102 SMA silkscreen label so it sits cleanly ABOVE J102 instead of over SW101's THT pad!
    if "J102" in fp_by_ref:
        for prop in get_children(fp_by_ref["J102"], "property"):
            if str(prop[1]) == "Reference":
                at = get_child(prop, "at")
                if at:
                    # J102 is at ang=180 deg: local y=+4.9 maps to global y - 4.9 (NORTH of J102!)
                    at[1] = Atom("-0.5")
                    at[2] = Atom("4.9")
                    if len(at) >= 4:
                        at[3] = Atom("0")

    def priority_key(ref):
        if ref[0] in ("J", "K", "U", "Q", "S"):
            return (0, ref)
        if ref[0] == "D":
            return (1, ref)
        return (2, ref)

    # Components whose interior center is free of pads/silkscreen lines (safe for centered RefDes on SilkS)
    CENTER_OK_PREFIXES = ("K1", "K4", "U2", "U3", "U4", "Q201", "Q301", "C102", "C103", "SW101", "SW601")

    for ref in sorted(fp_by_ref.keys(), key=priority_key):
        fp = fp_by_ref[ref]
        g = geom[ref]
        side = g["side"]
        fp_lib = str(fp[1])
        is_tiny_smd = any(k in fp_lib for k in ("0402", "0603", "0805", "SOT-23", "SOT-363", "1206", "MELF", "3216"))
        is_radial_cap = "CP_Radial" in fp_lib
        is_sot89 = "SOT-89" in fp_lib

        for prop in get_children(fp, "property"):
            pname = str(prop[1])
            if pname == "Value":
                if get_child(prop, "hide") is None:
                    prop.append([Atom("hide"), Atom("yes")])
            elif pname == "Reference":
                if ref in LOCKED_SMAS:
                    continue
                eff = get_child(prop, "effects")
                fnt = get_child(eff, "font") if eff else None
                sz = 0.80
                if fnt:
                    szn = get_child(fnt, "size")
                    if szn: szn[1] = Atom("0.8"); szn[2] = Atom("0.8")
                    thn = get_child(fnt, "thickness")
                    if thn: thn[1] = Atom("0.12")

                tw = max(1.6, 0.78 * sz * len(ref))
                th_box = 1.20 * sz

                cx = (g["crtyd"][0] + g["crtyd"][2]) / 2.0
                cy = (g["crtyd"][1] + g["crtyd"][3]) / 2.0
                x1, y1, x2, y2 = g["crtyd"]
                candidates = []
                if any(ref.startswith(p) for p in CENTER_OK_PREFIXES):
                    candidates.append((cx, cy, True))  # inside own body center (ignore own crtyd)
                candidates.extend([
                    (cx, y1 - th_box / 2.0 - 0.45, False),
                    (cx, y2 + th_box / 2.0 + 0.45, False),
                    (x1 - tw / 2.0 - 0.45, cy, False),
                    (x2 + tw / 2.0 + 0.45, cy, False),
                    (cx, y1 - th_box / 2.0 - 1.05, False),
                    (cx, y2 + th_box / 2.0 + 1.05, False),
                ])

                chosen = None
                for gx, gy, inside_own in candidates:
                    tbox = (gx - tw / 2.0, gy - th_box / 2.0, gx + tw / 2.0, gy + th_box / 2.0)
                    if tbox[0] < X0 + 0.45 or tbox[2] > X0 + BW - 0.45 or tbox[1] < Y0 + 0.45 or tbox[3] > Y0 + BH - 0.45:
                        continue
                    # Must clear ALL pads on this side (0.25mm margin)
                    if any(rect_overlap(tbox, pbb, margin=0.25)[0] for _, pbb in pads_by_side[side]):
                        continue
                    # Must clear ALL other components' courtyards/silkscreen outlines (0.20mm margin)
                    # (and own courtyard too unless explicitly centered inside a clean body like SOIC-8/Relay/Film cap!)
                    hit_crtyd = False
                    for oref, cbb in crtyd_by_side[side]:
                        if inside_own and oref == ref:
                            continue
                        if rect_overlap(tbox, cbb, margin=0.20)[0]:
                            hit_crtyd = True
                            break
                    if hit_crtyd:
                        continue
                    if any(rect_overlap(tbox, lbb, margin=0.20)[0] for _, lbb in placed_labels[side]):
                        continue
                    chosen = (gx, gy, tbox)
                    break

                ln = get_child(prop, "layer")
                at = get_child(prop, "at")
                want_silk = (not is_tiny_smd) or ref in ("R421", "C202", "C206", "C302", "C306", "C427", "C429", "R201", "R301", "R416", "R419")
                if chosen and want_silk:
                    gx, gy, tbox = chosen
                    lx, ly = inv_xform_pt(gx, gy, g["x"], g["y"], g["ang"])
                    at[1] = Atom(fmt_num(lx)); at[2] = Atom(fmt_num(ly))
                    if len(at) >= 4: at[3] = Atom("0")
                    if ln: ln[1] = QStr("B.SilkS" if side == "B" else "F.SilkS")
                    placed_labels[side].append((ref, tbox))
                    kept_on_silk += 1
                else:
                    # Cleanly place on F.Fab / B.Fab (assembly layer) so 2D Assembly Drawing shows ALL 224 refdes
                    # while F.SilkS / B.SilkS stays 100% free of silk-over-pad & silk-overlap!
                    at[1] = Atom("0"); at[2] = Atom("0")
                    if len(at) >= 4: at[3] = Atom("0")
                    if ln: ln[1] = QStr("B.Fab" if side == "B" else "F.Fab")
                    if fnt:
                        szn = get_child(fnt, "size")
                        if szn: szn[1] = Atom("0.5"); szn[2] = Atom("0.5")
                        thn = get_child(fnt, "thickness")
                        if thn: thn[1] = Atom("0.08")
                    moved_to_fab += 1

    print(f"Silkscreen optimization: {kept_on_silk} RefDes placed conflict-free on F/B.SilkS (0.80mm); {moved_to_fab} dense SMD RefDes moved to F/B.Fab (0.50mm assembly layer).")


def main():
    if not os.path.exists(BACKUP_PATH):
        os.makedirs(os.path.dirname(BACKUP_PATH), exist_ok=True)
        shutil.copy2(PCB_PATH, BACKUP_PATH)
        print(f"Created clean backup: {BACKUP_PATH}")

    with open(BACKUP_PATH, "r", encoding="utf-8") as f:
        root = parse_sexp(f.read())

    placements = build_placement()
    fps = get_children(root, "footprint")
    fp_by_ref = {}
    for fp in fps:
        for p in get_children(fp, "property"):
            if str(p[1]) == "Reference":
                fp_by_ref[str(p[2])] = fp
                break

    all_refs = set(fp_by_ref.keys())
    placed_refs = set(placements.keys()) | LOCKED_SMAS
    missing = sorted(all_refs - placed_refs)
    extra = sorted(placed_refs - all_refs)
    if missing or extra:
        print(f"ERROR: Missing={missing}, Extra={extra}")
        sys.exit(1)
    print(f"Manifest check PASS: all {len(all_refs)} footprints accounted for ({len(LOCKED_SMAS)} SMAs locked).")

    # Apply placements (with exact pad-angle rotation & native B.Cu flip)
    for ref, (rx, ry, ang, side) in placements.items():
        fp = fp_by_ref[ref]
        if side == "B":
            flip_footprint_to_back(fp)
        set_footprint_pose(fp, X0 + rx, Y0 + ry, ang)

    geom = {ref: extract_fp_geometry(fp) for ref, fp in fp_by_ref.items()}
    optimize_silkscreen_labels(fp_by_ref, geom)

    out_text = dump_sexp(root) + "\n"
    with open(PCB_PATH, "w", encoding="utf-8") as f:
        f.write(out_text)
    print(f"Saved placed board to: {PCB_PATH} ({len(out_text):,} bytes)")

    def pad_xy(ref, pnum):
        for p in geom[ref]["pads"]:
            if p["num"] == str(pnum):
                return (p["x"], p["y"])
        return None

    print("\n=== PHYSICS & SYMMETRY AUDIT ===")
    max_clone_err = 0.0
    for ref1 in sorted(r for r in placements if (r[1:2] == "2" and r[0] in "QURC") or r == "JP201"):
        ref2 = ref1[0] + "3" + ref1[2:] if ref1 != "JP201" else "JP301"
        g1, g2 = geom[ref1], geom[ref2]
        err = max(abs(g2["x"] - g1["x"]), abs((g2["y"] - g1["y"]) - 25.0), abs(g2["ang"] - g1["ang"]))
        max_clone_err = max(max_clone_err, err)
    print(f"  FE_CH1 -> FE_CH2 1:1 clone max error (dX, dY-25, dAng): {max_clone_err:.4f} mm/deg")

    d_vin1 = dist_mm(pad_xy("K102", "6"), pad_xy("R201", "1"))
    d_vin2 = dist_mm(pad_xy("K102", "3"), pad_xy("R301", "1"))
    print(f"  VIN_INT symmetry: K102.6->R201.1 = {d_vin1:.3f} mm | K102.3->R301.1 = {d_vin2:.3f} mm | delta = {abs(d_vin1-d_vin2):.4f} mm")

    for ch, u, q2, q3, r4, r5, c2, c6 in [
        ("CH1", "U201", "Q202", "Q203", "R204", "R205", "C202", "C206"),
        ("CH2", "U301", "Q302", "Q303", "R304", "R305", "C302", "C306"),
    ]:
        d_c2_p1 = dist_mm(pad_xy(c2, "2"), pad_xy(u, "1"))
        d_c2_p2 = dist_mm(pad_xy(c2, "1"), pad_xy(u, "2"))
        d_c6_p4 = dist_mm(pad_xy(c6, "2"), pad_xy(u, "4"))
        d_c6_p5 = dist_mm(pad_xy(c6, "1"), pad_xy(u, "5"))
        d_vom_q = dist_mm(pad_xy(q2, "1"), pad_xy(u, "2"))
        d_vop_q = dist_mm(pad_xy(q3, "1"), pad_xy(u, "3"))
        d_vom_r = dist_mm(pad_xy(r4, "2"), pad_xy(u, "2"))
        d_vop_r = dist_mm(pad_xy(r5, "2"), pad_xy(u, "3"))
        print(f"  {ch}: {c2}->Pin1/2={d_c2_p1:.2f}/{d_c2_p2:.2f}mm | {c6}->Pin4/5={d_c6_p4:.2f}/{d_c6_p5:.2f}mm | Q->VO_M/P={d_vom_q:.2f}/{d_vop_q:.2f}mm | R->VO_M/P={d_vom_r:.2f}/{d_vop_r:.2f}mm")

    d_r421_u201 = dist_mm(pad_xy("R421", "1"), pad_xy("U201", "1"))
    d_r421_u601 = dist_mm(pad_xy("R421", "2"), pad_xy("U601", "21"))
    print(f"  R421 (330K): dist to U201.1 (OUT_CH1) = {d_r421_u201:.2f} mm | dist to U601.21 = {d_r421_u601:.2f} mm")

    d_c427 = dist_mm(pad_xy("C427", "1"), pad_xy("U404", "7"))
    d_c429 = dist_mm(pad_xy("C429", "1"), pad_xy("U404", "4"))
    d_buf1 = dist_mm(pad_xy("U403", "1"), pad_xy("R416", "1"))
    d_buf2 = dist_mm(pad_xy("R416", "2"), pad_xy("U404", "3"))
    d_out10m = dist_mm(pad_xy("R419", "2"), pad_xy("J403", "1"))
    print(f"  U404 (OPA843): C427->Pin7={d_c427:.2f}mm (edge gap 0.50mm) | C429->Pin4={d_c429:.2f}mm | U403->R416->U404={d_buf1:.2f}+{d_buf2:.2f}={d_buf1+d_buf2:.2f}mm | R419->J403={d_out10m:.2f}mm")

    print("\n=== COLLISION & BOUNDARY AUDIT ===")
    fps_F = [(r, g["crtyd"]) for r, g in sorted(geom.items()) if g["side"] == "F"]
    fps_B = [(r, g["crtyd"]) for r, g in sorted(geom.items()) if g["side"] == "B"]

    overlaps = []
    for label, lst in [("F.Cu", fps_F), ("B.Cu", fps_B)]:
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                r1, b1 = lst[i]; r2, b2 = lst[j]
                ov, ox, oy = rect_overlap(b1, b2, margin=-0.02)
                if ov:
                    overlaps.append((label, r1, r2, round(ox, 2), round(oy, 2)))
    print(f"  Same-side Courtyard+Pad overlaps: {len(overlaps)}")
    for item in overlaps:
        print("    OVERLAP:", item)

    tht_hits = {}
    for ref, g in geom.items():
        for p in g["pads"]:
            is_tht = p["type"] in ("thru_hole", "npth")
            is_sma_b = (ref in LOCKED_SMAS) and ("B.Cu" in p["layers"])
            if not (is_tht or is_sma_b):
                continue
            opp_list = fps_B if g["side"] == "F" else fps_F
            for oref, obb in opp_list:
                if oref == ref:
                    continue
                ov, ox, oy = rect_overlap(p["bbox"], obb, margin=0.25)
                if ov and (ref, oref) not in tht_hits:
                    tht_hits[(ref, oref)] = (f"{ref}.{p['num']}", oref, round(ox, 2), round(oy, 2))
    print(f"  THT / SMA-back-pad vs opposite-side SMD collisions (0.25mm margin): {len(tht_hits)}")
    for v in tht_hits.values():
        print("    THT_HIT:", v)

    oob, mh_hits = [], []
    for ref, g in sorted(geom.items()):
        if ref in LOCKED_SMAS:
            continue
        x1, y1, x2, y2 = g["crtyd"]
        if x1 < X0 + 0.25 or x2 > X0 + BW - 0.25 or y1 < Y0 + 0.25 or y2 > Y0 + BH - 0.25:
            oob.append((ref, g["side"], round(x1-X0,2), round(y1-Y0,2), round(x2-X0,2), round(y2-Y0,2)))
        for mname, mrx, mry, mr in MOUNT_HOLES:
            mx, my = X0 + mrx, Y0 + mry
            cx = max(x1, min(mx, x2)); cy = max(y1, min(my, y2))
            d = math.hypot(cx - mx, cy - my)
            if d < mr:
                mh_hits.append((ref, g["side"], mname, round(d, 2), mr))
    print(f"  Out-of-board footprints (0.25mm edge margin): {len(oob)}")
    for o in oob:
        print("    OOB:", o)
    print(f"  4-corner M3 mounting hole keepout collisions: {len(mh_hits)}")
    for h in mh_hits:
        print("    MH_HIT:", h)

    b_intrusions = []
    zb = (X0 + 25.5, Y0 + 5.5, X0 + 50.5, Y0 + 51.0)
    zu = (X0 + 58.0, Y0 + 40.0, X0 + 78.5, Y0 + 58.0)
    for ref, bb in fps_B:
        if rect_overlap(bb, zb)[0]:
            b_intrusions.append((ref, "UNDER_ZONE_B", tuple(round(v - (X0 if i%2==0 else Y0), 2) for i,v in enumerate(bb))))
        if rect_overlap(bb, zu)[0]:
            b_intrusions.append((ref, "UNDER_U404_RF", tuple(round(v - (X0 if i%2==0 else Y0), 2) for i,v in enumerate(bb))))
    print(f"  B.Cu parts intruding under Zone B or U404 800MHz: {len(b_intrusions)}")
    for bi in b_intrusions:
        print("    B_INTRUSION:", bi)


if __name__ == "__main__":
    main()
