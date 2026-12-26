import re
from collections import defaultdict
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
NVG = REPO / "Simulation" / "No_Virtual_GND"
ART_DIR = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9")

INPUT_BLOCK_CIR = """* ============================================================================
* INPUT DC-BLOCKING (4x 2.2uF 5mm Film) + PRECHARGE + SIGNAL RELAY + BAV199
* ============================================================================
R_pre VIN VIN_PRE 100R
* RUN mode: short R_pre (comment out R_run_sw for PRECHARGE mode: +12V surge <= 120mA, 5tau=4.5ms)
R_run_sw VIN VIN_PRE 0.05
Cin1a VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH
Cin1b VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH
Cin1c VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH
Cin1d VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH
Cin_hf1 VIN_PRE VIN_AC 100nF Rser=10m Lser=1nH
Cin_hf2 VIN_PRE VIN_AC 10nF Rser=10m Lser=0.8nH
Rbias_ac VIN_AC 0 1Meg
* Signal relay (G6KU-2 equivalent): AC-coupled path active; swap to R_direct_sw for Direct/Ext-Cap mode
R_relay VIN_AC VIN_INT 0.1
* R_direct_sw VIN VIN_INT 0.1
C_relay VIN_INT 0 2pF
R_bleed VIN_INT 0 10Meg
X§D_prot 0 0 VIN_INT BAV199
"""


def update_cir_v8(cir_path: Path):
    txt = cir_path.read_text(encoding="utf-8")
    txt = re.sub(
        r"(?m)^\* JFE2140 Composite Front-End .*$",
        "* JFE2140 Composite Front-End (v8: Rd=1.5K, VG=0.88V, 4x2.2uF AC-In + Relay + BAV199, 50R OUT_10M) + 3-Branch Post-Stage",
        txt,
    )
    txt = txt.replace("R12 N013 VIN 10R", "R12 N013 VIN_INT 10R")
    txt = txt.replace("R22 N027 VIN 10R", "R22 N027 VIN_INT 10R")
    if r".lib ..\models\BAV199.lib" not in txt:
        txt = txt.replace(
            r".lib ..\models\BCM847.lib",
            ".lib ..\\models\\BAV199.lib\n.lib ..\\models\\BCM847.lib",
        )
    if "Cin1a" not in txt:
        m = re.search(r"(?m)^\* ={20,}\r?\n\* NEW 3-BRANCH POST-STAGE", txt)
        assert m, f"Marker not found in {cir_path.name}"
        txt = txt[:m.start()] + INPUT_BLOCK_CIR + "\n" + txt[m.start():]
    cir_path.write_text(txt, encoding="utf-8")
    print(f"Updated {cir_path.name} -> v8")


def update_asc_v8():
    asc_path = NVG / "New_3Branch_100k_1M_10M.asc"
    lines = asc_path.read_bytes().decode("utf-16-le").splitlines()
    out = []
    for l in lines:
        # Disconnect V2 (VIN) from front-end Vg, route R12/R22 through VIN_INT
        if l == "WIRE -1600 416 -2048 416":
            continue
        if l == "FLAG -1600 416 Vg":
            continue
        if l == "FLAG -1344 416 Vg":
            out.append("FLAG -1344 416 VIN_INT")
            continue
        if l == "FLAG -1296 1584 Vg":
            out.append("FLAG -1296 1584 VIN_INT")
            continue
        if ";=== Simulation Directives (v7:" in l:
            out.append("TEXT 496 16 Left 2 ;=== Simulation Directives (v8: Rd=1.5K, VG=0.88V, 4x2.2uF+BAV199, 50R) ===")
            continue
        out.append(l)

    def wire(x1, y1, x2, y2):
        out.append(f"WIRE {x1} {y1} {x2} {y2}")

    def flag(x, y, name):
        out.append(f"FLAG {x} {y} {name}")

    def res_v(x, y, inst, val):
        # pins: (x, y) and (x, y+80)
        out.append(f"SYMBOL res {x-16} {y-16} R0")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")

    def res_h(x, y, inst, val):
        # pins: (x, y) and (x+80, y)
        out.append(f"SYMBOL res {x+96} {y-16} R90")
        out.append("WINDOW 0 0 56 VBottom 2")
        out.append("WINDOW 3 32 56 VTop 2")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")

    def cap_v(x, y, inst, val, spice=None):
        # pins: (x, y) and (x, y+64)
        out.append(f"SYMBOL cap {x-16} {y} R0")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")
        if spice:
            out.append(f"SYMATTR SpiceLine {spice}")

    def cap_h(x, y, inst, val, spice=None):
        # pins: (x, y) and (x+64, y)
        out.append(f"SYMBOL cap {x+64} {y-16} R90")
        out.append("WINDOW 0 0 32 VBottom 2")
        out.append("WINDOW 3 32 32 VTop 2")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")
        if spice:
            out.append(f"SYMATTR SpiceLine {spice}")

    def text(x, y, s, size=2):
        out.append(f"TEXT {x} {y} Left {size} {s}")

    # =========================================================================
    # Input DC-Blocking + Precharge + Signal Relay + BAV199 Clamp Block
    # Placed in clean open region x=[-2784, -1488], y=[928, 1600]
    # =========================================================================
    y_main = 1232
    text(-2768, 928, ";=== Input DC-Blocking (4x 2.2uF 5mm Film) + Precharge + Relay + BAV199 ===", 2)

    # VIN -> R_pre // R_run_sw -> VIN_PRE
    flag(-2752, y_main, "VIN")
    wire(-2752, y_main, -2688, y_main)
    # Upper branch: R_pre = 100R
    wire(-2688, 1136, -2688, y_main)
    wire(-2688, 1136, -2640, 1136)
    res_h(-2640, 1136, "R_pre", "100R")
    wire(-2560, 1136, -2512, 1136)
    wire(-2512, 1136, -2512, y_main)
    # Lower branch: R_run_sw = 0.05 (short in RUN mode; comment out for PRECHARGE)
    wire(-2688, y_main, -2640, y_main)
    res_h(-2640, y_main, "R_run_sw", "0.05")
    wire(-2560, y_main, -2512, y_main)

    # VIN_PRE flag + distribution rail x = -2448
    wire(-2512, y_main, -2448, y_main)
    flag(-2480, y_main, "VIN_PRE")

    # Parallel capacitor bank (6 rows, clean 80-px vertical pitch)
    cap_specs = [
        ("Cin1a", "2.2uF", "Rser=25m Lser=6nH", 1072),
        ("Cin1b", "2.2uF", "Rser=25m Lser=6nH", 1152),
        ("Cin1c", "2.2uF", "Rser=25m Lser=6nH", 1232),
        ("Cin1d", "2.2uF", "Rser=25m Lser=6nH", 1312),
        ("Cin_hf1", "100nF", "Rser=10m Lser=1nH", 1392),
        ("Cin_hf2", "10nF", "Rser=10m Lser=0.8nH", 1472),
    ]
    wire(-2448, 1072, -2448, 1472)
    wire(-2256, 1072, -2256, 1472)
    for cname, cval, cspice, cy in cap_specs:
        wire(-2448, cy, -2384, cy)
        cap_h(-2384, cy, cname, cval, cspice)
        wire(-2320, cy, -2256, cy)

    # VIN_AC node -> Rbias_ac = 1Meg to GND + Signal Relay R_relay = 0.1 -> VIN_INT
    wire(-2256, y_main, -2176, y_main)
    flag(-2208, y_main, "VIN_AC")
    wire(-2176, y_main, -2176, 1296)
    res_v(-2176, 1296, "Rbias_ac", "1Meg")
    wire(-2176, 1376, -2176, 1408)
    flag(-2176, 1408, "0")

    wire(-2176, y_main, -2112, y_main)
    res_h(-2112, y_main, "R_relay", "0.1")
    wire(-2032, y_main, -1936, y_main)
    flag(-1936, y_main, "VIN_INT")

    # VIN_INT shunt elements: C_relay=2pF, R_bleed=10Meg, BAV199 clamp (P1_A1=0, P2_K2=0, P3_COM=VIN_INT)
    wire(-1936, y_main, -1936, 1296)
    cap_v(-1936, 1296, "C_relay", "2pF")
    wire(-1936, 1360, -1936, 1408)
    flag(-1936, 1408, "0")

    wire(-1936, y_main, -1808, y_main)
    wire(-1808, y_main, -1808, 1296)
    res_v(-1808, 1296, "R_bleed", "10Meg")
    wire(-1808, 1376, -1808, 1408)
    flag(-1808, 1408, "0")

    # BAV199 at (-1616, 1216):
    #   P1_A1 (-96, 0)   -> (-1712, 1216) -> GND
    #   P2_K2 (112, -16) -> (-1504, 1200) -> GND
    #   P3_COM (112, 16) -> (-1504, 1232) -> VIN_INT
    wire(-1808, y_main, -1728, y_main)  # short visual cue not touching P1_A1
    # Connect VIN_INT cleanly over/under BAV199 via flag to avoid wire crossing!
    flag(-1728, y_main, "VIN_INT")
    out.append("SYMBOL BAV199 -1616 1216 R0")
    out.append("SYMATTR InstName D_prot")
    wire(-1744, 1216, -1712, 1216)
    wire(-1744, 1136, -1744, 1216)
    flag(-1744, 1136, "0")
    wire(-1504, 1200, -1456, 1200)
    wire(-1456, 1136, -1456, 1200)
    flag(-1456, 1136, "0")
    wire(-1504, 1232, -1456, 1232)
    flag(-1456, 1232, "VIN_INT")

    # Note: remove the awkward extra wire (-1808, y_main) -> (-1728, y_main) to avoid crowding P1_A1 (-1712, 1216)!
    # Better: just keep FLAG -1808 y_main VIN_INT? Already have FLAG -1936 y_main VIN_INT!
    # Replace that last wire + flag cleanly.
    idx_rm = out.index("WIRE -1808 1232 -1728 1232")
    del out[idx_rm:idx_rm + 2]

    asc_text = "\n".join(out).replace("µ", "u") + "\n"
    asc_path.write_bytes(asc_text.encode("utf-16-le"))
    print(f"Updated {asc_path.name} -> v8 ({len(out)} lines, utf-16-le)")


def render_input_preview():
    asc_path = NVG / "New_3Branch_100k_1M_10M.asc"
    lines = asc_path.read_bytes().decode("utf-16-le").splitlines()
    wires, flags, syms, texts = [], [], [], []
    cur = None
    for l in lines:
        if l.startswith("WIRE "):
            _, x1, y1, x2, y2 = l.split()
            wires.append((int(x1), int(y1), int(x2), int(y2)))
        elif l.startswith("FLAG "):
            p = l.split(None, 3)
            flags.append((int(p[1]), int(p[2]), p[3]))
        elif l.startswith("SYMBOL "):
            p = l.split()
            cur = {"type": p[1], "x": int(p[2]), "y": int(p[3]), "ori": p[4], "attrs": {}}
            syms.append(cur)
        elif l.startswith("SYMATTR ") and cur is not None:
            p = l.split(None, 2)
            if len(p) == 3:
                cur["attrs"][p[1]] = p[2]
        elif l.startswith("TEXT "):
            p = l.split(None, 5)
            if len(p) == 6:
                texts.append((int(p[1]), int(p[2]), p[5]))

    bbox = (-2860, 880, -1380, 1580)
    scale = 0.95
    x0, y0, x1, y1 = bbox
    W, H = int((x1 - x0) * scale), int((y1 - y0) * scale)
    img = Image.new("RGB", (W, H), (252, 252, 248))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 13)
    font_b = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14)

    def P(x, y):
        return (int((x - x0) * scale), int((y - y0) * scale))

    def rot(dx, dy, ori):
        return (-dy, dx) if ori == "R90" else (dx, dy)

    deg = defaultdict(int)
    for a, b, c, e in wires:
        if max(a, c) < x0 - 50 or min(a, c) > x1 + 50 or max(b, e) < y0 - 50 or min(b, e) > y1 + 50:
            continue
        d.line([P(a, b), P(c, e)], fill=(0, 96, 0), width=2)
        deg[(a, b)] += 1
        deg[(c, e)] += 1
    for (jx, jy), cnt in deg.items():
        if cnt >= 3 and x0 <= jx <= x1 and y0 <= jy <= y1:
            px, py = P(jx, jy)
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(0, 96, 0))

    for s in syms:
        st, sx, sy, ori = s["type"], s["x"], s["y"], s["ori"]
        if not (x0 - 150 <= sx <= x1 + 150 and y0 - 150 <= sy <= y1 + 150):
            continue
        inst = s["attrs"].get("InstName", "")
        val = s["attrs"].get("Value", "")
        def T(dx, dy):
            rx, ry = rot(dx, dy, ori)
            return P(sx + rx, sy + ry)
        if st == "res":
            pts = [T(16, 16), T(16, 24), T(32, 32), T(0, 48), T(32, 64), T(0, 80), T(16, 88), T(16, 96)]
            d.line(pts, fill=(0, 0, 140), width=2)
            if ori == "R0":
                d.text(T(36, 32), inst, fill=(140, 0, 0), font=font)
                d.text(T(36, 54), val, fill=(0, 0, 140), font=font)
            else:
                tx, ty = T(48, 38)
                d.text((tx - 20, ty - 56), inst, fill=(140, 0, 0), font=font)
                d.text((tx - 16, ty + 2), val, fill=(0, 0, 140), font=font)
        elif st == "cap":
            d.line([T(16, 0), T(16, 28)], fill=(0, 0, 140), width=2)
            d.line([T(16, 36), T(16, 64)], fill=(0, 0, 140), width=2)
            d.line([T(0, 28), T(32, 28)], fill=(0, 0, 140), width=3)
            d.line([T(0, 36), T(32, 36)], fill=(0, 0, 140), width=3)
            if ori == "R0":
                d.text(T(36, 10), inst, fill=(140, 0, 0), font=font)
                d.text(T(36, 34), val, fill=(0, 0, 140), font=font)
            else:
                tx, ty = T(36, 32)
                d.text((tx - 22, ty - 50), inst, fill=(140, 0, 0), font=font)
                d.text((tx - 18, ty + 2), val, fill=(0, 0, 140), font=font)
        elif st == "BAV199":
            p1, p2 = T(-96, -40), T(112, 40)
            d.rectangle([p1, p2], fill=(255, 242, 232), outline=(140, 40, 0), width=2)
            d.text(T(-90, -8), "P1_A1", fill=(0, 0, 140), font=font)
            d.text(T(62, -26), "P2_K2", fill=(0, 0, 140), font=font)
            d.text(T(54, 8), "P3_COM", fill=(0, 0, 140), font=font)
            d.text(T(-20, -60), inst, fill=(140, 0, 0), font=font_b)
            d.text(T(-20, 46), "BAV199", fill=(0, 0, 140), font=font)

    for fx, fy, name in flags:
        if not (x0 - 40 <= fx <= x1 + 40 and y0 - 40 <= fy <= y1 + 40):
            continue
        px, py = P(fx, fy)
        if name == "0":
            s = 11
            d.polygon([(px - s, py), (px + s, py), (px, py + s)], outline=(0, 96, 0), fill=(252, 252, 248))
        else:
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(0, 100, 180))
            d.text((px + 4, py - 16), name, fill=(0, 100, 180), font=font_b)

    for tx, ty, content in texts:
        if x0 <= tx <= x1 and y0 <= ty <= y1:
            d.text(P(tx, ty), content, fill=(0, 110, 110), font=font_b)

    d.rectangle([0, 0, W, 30], fill=(35, 55, 80))
    d.text((12, 6), "v8 Input DC-Blocking + Precharge + Signal Relay + BAV199 Preview", fill=(255, 255, 255), font=font_b)
    out_png = ART_DIR / "v8_asc_preview_input.png"
    img.save(out_png)
    print(f"Rendered {out_png} ({W}x{H})")


if __name__ == "__main__":
    for nm in ("New_3Branch_100k_1M_10M.cir", "New_3Branch_with_7V_RC_Filter.cir", "New_3Branch_Noise_Breakdown.cir"):
        update_cir_v8(NVG / nm)
    update_asc_v8()
    render_input_preview()
