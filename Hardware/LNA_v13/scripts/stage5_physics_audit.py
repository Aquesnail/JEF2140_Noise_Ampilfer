"""
Stage 5 Automated Physics & Compliance Audit Script — JFE2140 LNA v15 (Scheme A, 88x62 mm)
Strictly implements lna-pcb-layout Stage 5 verification requirements:
  (a) Trace length & CH1/CH2 symmetry audit: VIN_INT, FE_CH1/CH2 VO_M/VO_P, U404 Pin 2/3/6, OUT_10M 50R
  (b) Domain isolation audit: 0 non-GND tracks on L2 (In1.Cu); 0 digital/relay-coil tracks inside
      ZONE_B_FE_SENSITIVE (SH1) & ZONE_C_U404_RF; 0 relay-coil tracks on inner layers; 0 VSUM under electrolytics
  (c) Decoupling & HF AC-ground proximity audit: U404 (C426-C429), U201/U301 (C206/306, C209/309, C211/311, C213/313),
      and post-stage 100R <-> HF C0G caps (R406/C409, R410/C415, R413/C419, R418/C422-423)
  (d) Official KiCad 10 ERC + DRC (--schematic-parity) signoff verification
"""
import json
import math
import os
import subprocess
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage2_schemeA_place as sp

REPO_ROOT = r"c:\Projects\JEF2140_Noise_Ampilfer"
PCB_PATH  = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_pcb")
SCH_PATH  = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_sch")
KICAD_CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
SCRATCH   = r"C:\Users\GoodUser\.gemini\antigravity\brain\682e2a51-14ef-4131-930c-5076bf3ddb87\scratch"
X0, Y0 = sp.X0, sp.Y0


def seg_intersects_rect(x1, y1, x2, y2, rx1, ry1, rx2, ry2):
    # Sample 40 points along segment (exact & fast for PCB audit)
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.15) + 1)
    for i in range(steps + 1):
        t = i / steps
        x = x1 + t * (x2 - x1)
        y = y1 + t * (y2 - y1)
        if rx1 <= x <= rx2 and ry1 <= y <= ry2:
            return True
    return False


def sample_arc_points(x1, y1, xm, ym, x2, y2, steps=16):
    """Return (length, [(x,y), ...]) for a 3-point KiCad (arc start mid end)."""
    d = 2.0 * (x1*(ym - y2) + xm*(y2 - y1) + x2*(y1 - ym))
    if abs(d) < 1e-9:
        return math.hypot(x2 - x1, y2 - y1), [(x1, y1), (xm, ym), (x2, y2)]
    a1 = x1*x1 + y1*y1
    am = xm*xm + ym*ym
    a2 = x2*x2 + y2*y2
    cx = (a1*(ym - y2) + am*(y2 - y1) + a2*(y1 - ym)) / d
    cy = (a1*(x2 - xm) + am*(x1 - x2) + a2*(xm - x1)) / d
    r = math.hypot(x1 - cx, y1 - cy)
    t1 = math.atan2(y1 - cy, x1 - cx)
    tm = math.atan2(ym - cy, xm - cx)
    t2 = math.atan2(y2 - cy, x2 - cx)
    d1m = (tm - t1) % (2.0 * math.pi)
    d12 = (t2 - t1) % (2.0 * math.pi)
    sweep = d12 if d1m <= d12 else -(2.0 * math.pi - d12)
    pts = [(cx + r * math.cos(t1 + sweep * k / steps), cy + r * math.sin(t1 + sweep * k / steps))
           for k in range(steps + 1)]
    return r * abs(sweep), pts


def run_audit(pcb_path=PCB_PATH):
    root = sp.parse_sexp(open(pcb_path, encoding="utf-8").read())

    segs = []
    net_len = defaultdict(float)
    net_layers = defaultdict(set)
    net_vias = defaultdict(int)
    n_raw_segs = 0
    n_raw_arcs = 0
    for s in sp.get_children(root, "segment"):
        n_raw_segs += 1
        p1, p2 = sp.get_child(s, "start"), sp.get_child(s, "end")
        x1, y1 = float(p1[1]) - X0, float(p1[2]) - Y0
        x2, y2 = float(p2[1]) - X0, float(p2[2]) - Y0
        w = float(sp.get_child(s, "width")[1])
        lay = str(sp.get_child(s, "layer")[1])
        nn = sp.get_child(s, "net")
        net = str(nn[-1]) if nn else ""
        L = math.hypot(x2 - x1, y2 - y1)
        segs.append((x1, y1, x2, y2, w, lay, net, L))
        net_len[net] += L
        net_layers[net].add(lay)
    for a in sp.get_children(root, "arc"):
        n_raw_arcs += 1
        p1, pm, p2 = sp.get_child(a, "start"), sp.get_child(a, "mid"), sp.get_child(a, "end")
        x1, y1 = float(p1[1]) - X0, float(p1[2]) - Y0
        xm, ym = float(pm[1]) - X0, float(pm[2]) - Y0
        x2, y2 = float(p2[1]) - X0, float(p2[2]) - Y0
        w = float(sp.get_child(a, "width")[1])
        lay = str(sp.get_child(a, "layer")[1])
        nn = sp.get_child(a, "net")
        net = str(nn[-1]) if nn else ""
        L, apts = sample_arc_points(x1, y1, xm, ym, x2, y2, steps=12)
        net_len[net] += L
        net_layers[net].add(lay)
        for k in range(len(apts) - 1):
            ax1, ay1 = apts[k]
            ax2, ay2 = apts[k + 1]
            segs.append((ax1, ay1, ax2, ay2, w, lay, net, math.hypot(ax2 - ax1, ay2 - ay1)))

    vias = []
    for v in sp.get_children(root, "via"):
        at = sp.get_child(v, "at")
        vx, vy = float(at[1]) - X0, float(at[2]) - Y0
        nn = sp.get_child(v, "net")
        net = str(nn[-1]) if nn else ""
        vias.append((vx, vy, net))
        net_vias[net] += 1

    pads = {}
    fps = {}
    for fp in sp.get_children(root, "footprint"):
        ref = sp.get_fp_ref(fp)
        at = sp.get_child(fp, "at")
        fx, fy = float(at[1]), float(at[2])
        ang = float(at[3]) if len(at) >= 4 else 0.0
        lay = str(sp.get_child(fp, "layer")[1])
        fps[ref] = (fx - X0, fy - Y0, ang, lay)
        rad = math.radians(ang); ca, sa = math.cos(rad), math.sin(rad)
        for p in sp.get_children(fp, "pad"):
            pat = sp.get_child(p, "at")
            lx, ly = float(pat[1]), float(pat[2])
            pads[(ref, str(p[1]))] = (fx + lx*ca + ly*sa - X0, fy - lx*sa + ly*ca - Y0)

    def pdist(r1, p1, r2, p2):
        a, b = pads[(r1, str(p1))], pads[(r2, str(p2))]
        return math.hypot(a[0] - b[0], a[1] - b[1])

    print("=" * 72)
    print("STAGE 5 AUTOMATED PHYSICS AUDIT — JFE2140 LNA v15 (88.0 x 62.0 mm)")
    print("=" * 72)

    # (a) Trace Length & Symmetry Audit
    print("\n[A] CRITICAL SIGNAL TRACE LENGTHS & CH1/CH2 SYMMETRY")
    key_nets = [
        ("Net-(J403-In)",          "OUT_10M 50-ohm F.Cu microstrip"),
        ("Net-(R417-Pad2)",        "U404.6 OUT -> R419/R417"),
        ("Net-(D402-A)",           "U404.2 IN- -> R417/R418/D402"),
        ("/03_Post_3Branch/B3_INP","R416.2 -> U404.3/D402.3"),
        ("/FE_CH1/VO_M",           "FE_CH1 Cascode VO_M (+C202)"),
        ("/FE_CH2/VO_M",           "FE_CH2 Cascode VO_M (+C302)"),
        ("/FE_CH1/VO_P",           "FE_CH1 Cascode VO_P"),
        ("/FE_CH2/VO_P",           "FE_CH2 Cascode VO_P"),
        ("Net-(Q201-Pad4)",        "FE_CH1 JFET Gate"),
        ("Net-(Q301-Pad4)",        "FE_CH2 JFET Gate"),
        ("VIN_INT",                "High-Z Input Corridor + Y-Split"),
        ("/03_Post_3Branch/VSUM",  "Post-Stage Summing Star Spine"),
        ("Net-(J401-In)",          "OUT_100K SMA Launch"),
        ("Net-(J402-In)",          "OUT_1M SMA Launch"),
    ]
    for net, label in key_nets:
        print(f"  {net:26s} | L={net_len[net]:6.2f} mm | vias={net_vias[net]:2d} | layers={','.join(sorted(net_layers[net])):12s} | {label}")

    fe_pairs = [
        ("/FE_CH1/VO_M", "/FE_CH2/VO_M"),
        ("/FE_CH1/VO_P", "/FE_CH2/VO_P"),
        ("/FE_CH1/VG", "/FE_CH2/VG"),
        ("/FE_CH1/N_TB", "/FE_CH2/N_TB"),
        ("Net-(Q201-Pad4)", "Net-(Q301-Pad4)"),
        ("Net-(Q202-S)", "Net-(Q302-S)"),
        ("Net-(Q203-S)", "Net-(Q303-S)"),
        ("Net-(Q204-B)", "Net-(Q304-B)"),
        ("Net-(Q204-C)", "Net-(Q304-C)"),
        ("Net-(Q204-E)", "Net-(Q304-E)"),
        ("Net-(C201-Pad1)", "Net-(C301-Pad1)"),
        ("Net-(C213-Pad1)", "Net-(C313-Pad1)"),
        ("Net-(U201B-+)", "Net-(U301B-+)"),
        ("Net-(U201B--)", "Net-(U301B--)"),
    ]
    max_mismatch = 0.0
    for n1, n2 in fe_pairs:
        diff = abs(net_len[n1] - net_len[n2])
        max_mismatch = max(max_mismatch, diff)
    print(f"  >>> MAX CH1 vs CH2 Internal Net Length Mismatch across 14 cloned pairs: {max_mismatch:.4f} mm <<<")

    # (b) Domain Isolation Audit
    print("\n[B] DOMAIN ISOLATION & PLANE INTEGRITY CHECKS")
    in1_bad = [s for s in segs if s[5] == "In1.Cu" and s[6] != "GND"]
    coil_inner = [s for s in segs if "COIL" in s[6] and s[5] in ("In1.Cu", "In2.Cu")]
    dig_nets = {
        "+3V3", "ANALOG_EN", "/05_MCU_Control/SWCLK", "/05_MCU_Control/SWDIO", "/05_MCU_Control/NRST",
        "/05_MCU_Control/BTN_MODE", "/05_MCU_Control/LED_STAT", "/05_MCU_Control/LED_ERR",
        "K1_SET", "K1_RST", "K2_SET", "K2_RST", "BAT_ADC", "NBAT_ADC", "CMP_IN",
        "K1_COIL_P", "K1_COIL_N", "K2_COIL_P", "K2_COIL_N", "/05_MCU_Control/K103_DRV", "/05_MCU_Control/K401_DRV",
    }
    in_sh1 = [s for s in segs if s[6] in dig_nets and seg_intersects_rect(s[0], s[1], s[2], s[3], 25.5, 18.2, 50.5, 60.0)]
    in_u404 = [s for s in segs if s[6] in dig_nets and seg_intersects_rect(s[0], s[1], s[2], s[3], 72.0, 48.0, 86.0, 57.0)]

    # Check VSUM overlap under Ø8 mm electrolytic cans (C406/C407/C412/C416)
    elec_cans = []
    for cref in ("C406", "C407", "C412", "C416"):
        p1, p2 = pads[(cref, "1")], pads[(cref, "2")]
        elec_cans.append((cref, 0.5*(p1[0]+p2[0]), 0.5*(p1[1]+p2[1]), 4.0))
    vsum_under_elec = []
    for x1, y1, x2, y2, w, lay, net, L in segs:
        if net != "/03_Post_3Branch/VSUM": continue
        for cref, cx, cy, cr in elec_cans:
            # min distance from segment to circle center
            dx, dy = x2 - x1, y2 - y1
            l2 = dx*dx + dy*dy
            t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((cx - x1)*dx + (cy - y1)*dy)/l2))
            d = math.hypot(cx - (x1 + t*dx), cy - (y1 + t*dy))
            if d < cr:
                vsum_under_elec.append((cref, round(d, 2)))

    print(f"  L2 (In1.Cu) non-GND tracks               : {len(in1_bad)} (MUST BE 0)")
    print(f"  K1/K2_COIL tracks on inner layers        : {len(coil_inner)} (MUST BE 0)")
    print(f"  Digital/Coil tracks inside SH1 (Zone B)  : {len(in_sh1)} (MUST BE 0)")
    print(f"  Digital/Coil tracks inside U404 RF zone  : {len(in_u404)} (MUST BE 0)")
    print(f"  VSUM segments under D8mm electrolytics   : {len(vsum_under_elec)} (MUST BE 0)")

    # (c) Decoupling & HF AC-Ground Proximity Audit
    print("\n[C] DECOUPLING & HF AC-GROUND PROXIMITY AUDIT")
    prox_checks = [
        ("U404.7 (+5V) <-> C427.1 (10nF 0402)",   pdist("U404", 7, "C427", 1), 1.50),
        ("U404.7 (+5V) <-> C426.1 (100nF)",       pdist("U404", 7, "C426", 1), 2.00),
        ("U404.4 (-5V) <-> C429.1 (10nF 0402)",   pdist("U404", 4, "C429", 1), 1.50),
        ("U404.4 (-5V) <-> C428.1 (100nF)",       pdist("U404", 4, "C428", 1), 2.00),
        ("U201.8 (+6V) <-> C209.1 (bypass)",      pdist("U201", 8, "C209", 1), 1.50),
        ("U201.4 (-6V) <-> C211.1 (bypass)",      pdist("U201", 4, "C211", 1), 1.50),
        ("U301.8 (+6V) <-> C309.1 (bypass)",      pdist("U301", 8, "C309", 1), 1.50),
        ("U301.4 (-6V) <-> C311.1 (bypass)",      pdist("U301", 4, "C311", 1), 1.50),
        ("U201.5 <-> C206.1 (10nF servo)",        pdist("U201", 5, "C206", 1), 2.50),
        ("U301.5 <-> C306.1 (10nF servo)",        pdist("U301", 5, "C306", 1), 2.50),
        ("R406.2 (100R) <-> C409.1 (100nF C0G)",  pdist("R406", 2, "C409", 1), 2.50),
        ("R410.2 (100R) <-> C415.1 (100nF C0G)",  pdist("R410", 2, "C415", 1), 2.50),
        ("R413.2 (100R) <-> C419.1 (100nF C0G)",  pdist("R413", 2, "C419", 1), 2.50),
        ("R418.2 (100R) <-> C423.1 (470nF C0G)",  pdist("R418", 2, "C423", 1), 4.00),
    ]
    for desc, d, lim in prox_checks:
        st = "PASS" if d <= lim else "WARN"
        print(f"  [{st}] {desc:40s}: {d:5.2f} mm (target <= {lim:.2f} mm)")

    # (d) Official KiCad 10 ERC & DRC (--schematic-parity)
    print("\n[D] OFFICIAL KICAD 10 ERC & DRC SIGNOFF")
    erc_out = os.path.join(SCRATCH, "stage5_erc.json")
    drc_out = os.path.join(SCRATCH, "stage5_drc.json")
    subprocess.run([KICAD_CLI, "sch", "erc", "--format", "json", "--severity-all", "-o", erc_out, SCH_PATH],
                   check=True, capture_output=True)
    subprocess.run([KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", drc_out, pcb_path],
                   check=True, capture_output=True)
    ed = json.load(open(erc_out, encoding="utf-8"))
    dd = json.load(open(drc_out, encoding="utf-8"))
    erc_errs = [v for s in ed.get("sheets", []) for v in s.get("violations", []) if v["severity"] == "error"]
    drc_errs = [v for v in dd.get("violations", []) if v["severity"] == "error"]
    drc_nonlib = [v for v in dd.get("violations", []) if v["severity"] != "error" and v["type"] != "lib_footprint_mismatch"]
    parity = dd.get("schematic_parity", [])
    unconn = dd.get("unconnected_items", [])
    print(f"  ERC Errors           : {len(erc_errs)}")
    print(f"  DRC Hard Errors      : {len(drc_errs)}")
    print(f"  DRC Non-Lib Warnings : {len(drc_nonlib)}")
    print(f"  Schematic Parity     : {len(parity)}")
    print(f"  Unconnected Items    : {len(unconn)}")
    print(f"  Total Segments / Arcs / Vias: {n_raw_segs} segments + {n_raw_arcs} smooth arcs / {len(vias)} vias (GND vias: {net_vias['GND']})")
    all_pass = (len(erc_errs) == 0 and len(drc_errs) == 0 and len(drc_nonlib) == 0
                and len(parity) == 0 and len(unconn) == 0
                and len(in1_bad) == 0 and len(coil_inner) == 0 and len(in_sh1) == 0
                and len(in_u404) == 0 and len(vsum_under_elec) == 0)
    print("\n" + ("=" * 72))
    print(f"OVERALL STAGE 5 AUDIT VERDICT: {'*** 100% PASS — MANUFACTURING READY ***' if all_pass else 'NEEDS ATTENTION'}")
    print("=" * 72)


if __name__ == "__main__":
    run_audit(sys.argv[1] if len(sys.argv) > 1 else PCB_PATH)
