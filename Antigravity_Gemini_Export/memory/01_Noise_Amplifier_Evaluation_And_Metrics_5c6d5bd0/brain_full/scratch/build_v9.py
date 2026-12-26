import re
from collections import defaultdict
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
NVG = REPO / "Simulation" / "No_Virtual_GND"
ART_DIR = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9")

RC7V_BLOCK = """* --- +7V JFET Drain RC Decoupling (v9: 22R + 10uF//100nF//10nF, +8.5dB PSRR+) ---
Rfilt_7V 7V 7V_JFET 22R
Cfilt_10u 7V_JFET 0 10uF Rser=20m
Cfilt_100n 7V_JFET 0 100nF Rser=20m Lser=1nH
Cfilt_10n 7V_JFET 0 10nF Rser=20m Lser=0.6nH"""

CG_BYPASS_INSTS = {"Cg_B1c", "Cg_B2ac", "Cg_B2bc", "Cg_B3c"}
CG_MAIN_INSTS = {"Cg_B1", "Cg_B2a", "Cg_B2b", "Cg_B3"}


def update_cir_v9(cir_path: Path, is_psrr_tb: bool = False):
    lines = cir_path.read_text(encoding="utf-8").splitlines()
    out = []
    # Strip existing optional RC block lines so we insert a single canonical v9 block
    skip_rc_header = False
    for i, l in enumerate(lines):
        if i == 0:
            if is_psrr_tb:
                out.append(
                    "* JFE2140 Composite Front-End PSRR+ Testbench (v9: V3=7V AC 1, V2=0, Rd=1.5K, VG=0.88V, +7V 22R RC Decoupling, 4x2.2uF AC-In + Relay + BAV199, 50R OUT_10M, Realistic Cg ESR)"
                )
            else:
                out.append(
                    "* JFE2140 Composite Front-End (v9: Rd=1.5K, VG=0.88V, +7V 22R RC Decoupling, 4x2.2uF AC-In + Relay + BAV199, 50R OUT_10M, Realistic Cg ESR) + 3-Branch Post-Stage"
                )
            continue

        # Remove old optional 7V RC filter lines in New_3Branch_with_7V_RC_Filter.cir
        if l.startswith("* --- Optional RC Filter on +7V JFET Drain Rail"):
            skip_rc_header = True
            continue
        if skip_rc_header and re.match(r"^(Rfilt_7V|Cfilt_10u|Cfilt_100n|Cfilt_10n)\s+", l):
            continue
        skip_rc_header = False

        # Route JFE2140 ESD VCH and drain resistors to 7V_JFET
        if re.match(r"^X§(U2|U3|U6|U7)\s+", l) and l.endswith(" 7V -3V JFEx140"):
            l = l.replace(" 7V -3V JFEx140", " 7V_JFET -3V JFEx140")
        elif re.match(r"^(R6|R7|R14|R17)\s+7V\s+", l):
            l = l.replace(" 7V ", " 7V_JFET ", 1)

        # Realistic Cg_B* ESR (leave Csum1c/Csum2c untouched!)
        if re.match(r"^(Cg_B1|Cg_B2a|Cg_B2b|Cg_B3)\s+", l):
            l = l.replace("470uF Rser=0.004 Lser=25nH", "470uF Rser=50m Lser=25nH")
        elif re.match(r"^(Cg_B1c|Cg_B2ac|Cg_B2bc|Cg_B3c)\s+", l):
            l = l.replace("100nF Lser=1nH", "100nF Rser=20m Lser=1nH")

        out.append(l)

        # Insert canonical v9 +7V RC block right after OPA843_LT2410.lib
        if l.strip() == r".lib ..\models\OPA843_LT2410.lib":
            out.append(RC7V_BLOCK)

    # Sanity assertions
    joined = "\n".join(out)
    assert joined.count("Rfilt_7V 7V 7V_JFET 22R") == 1, f"Rfilt_7V count bad in {cir_path.name}"
    assert joined.count("7V_JFET -3V JFEx140") == 4, f"JFEx140 7V_JFET count bad in {cir_path.name}"
    assert joined.count("470uF Rser=50m Lser=25nH") == 4, f"Cg_B* 470uF count bad in {cir_path.name}"
    assert joined.count("100nF Rser=20m Lser=1nH") == 5, f"100nF Rser=20m Lser=1nH count bad in {cir_path.name}"
    assert "Csum1c OUT1 OUT1_AC 100nF Lser=1nH" in joined, f"Csum1c accidentally touched in {cir_path.name}"
    assert "Csum2c OUT2 OUT2_AC 100nF Lser=1nH" in joined, f"Csum2c accidentally touched in {cir_path.name}"

    cir_path.write_text(joined + "\n", encoding="utf-8")
    print(f"Updated {cir_path.name} -> v9")


def update_asc_v9():
    asc_path = NVG / "New_3Branch_100k_1M_10M.asc"
    raw_lines = asc_path.read_bytes().decode("utf-16-le").splitlines()
    out = []
    last_inst = None
    renamed_flags = 0
    upd_cg_main = 0
    upd_cg_byp = 0
    upd_hdr = 0

    for l in raw_lines:
        if l.startswith("SYMBOL "):
            last_inst = None
        elif l.startswith("SYMATTR InstName "):
            last_inst = l.split("SYMATTR InstName ", 1)[1].strip()

        if l in ("FLAG -592 -32 7V", "FLAG -592 1136 7V"):
            out.append(l[:-2] + "7V_JFET")
            renamed_flags += 1
            continue
        if l.startswith("TEXT 496 16 Left 2 ;=== Simulation Directives (v8:"):
            out.append(
                "TEXT 496 16 Left 2 ;=== Simulation Directives (v9: Rd=1.5K, VG=0.88V, +7V 22R RC, 4x2.2uF+BAV199, 50R) ==="
            )
            upd_hdr += 1
            continue
        if last_inst in CG_MAIN_INSTS and l == "SYMATTR SpiceLine Rser=0.004 Lser=25nH":
            out.append("SYMATTR SpiceLine Rser=50m Lser=25nH")
            upd_cg_main += 1
            continue
        if last_inst in CG_BYPASS_INSTS and l == "SYMATTR SpiceLine Lser=1nH":
            out.append("SYMATTR SpiceLine Rser=20m Lser=1nH")
            upd_cg_byp += 1
            continue
        out.append(l)

    assert renamed_flags == 2, f"Expected 2 7V->7V_JFET flags, got {renamed_flags}"
    assert upd_hdr == 1, f"Expected 1 header line, got {upd_hdr}"
    assert upd_cg_main == 4, f"Expected 4 Cg_B* main SpiceLines, got {upd_cg_main}"
    assert upd_cg_byp == 4, f"Expected 4 Cg_B*c bypass SpiceLines, got {upd_cg_byp}"

    def wire(x1, y1, x2, y2):
        out.append(f"WIRE {x1} {y1} {x2} {y2}")

    def flag(x, y, name):
        out.append(f"FLAG {x} {y} {name}")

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

    def text(x, y, s, size=2):
        out.append(f"TEXT {x} {y} Left {size} {s}")

    # +7V JFET Drain RC Decoupling block immediately right of V3 (-2816, 128; top pin (-2816, 144))
    text(-2752, 64, ";+7V JFET Drain RC Decoupling (v9: +8.5dB PSRR+)")
    wire(-2816, 144, -2736, 144)
    res_h(-2736, 144, "Rfilt_7V", "22R")
    wire(-2656, 144, -2256, 144)
    flag(-2256, 144, "7V_JFET")

    for x, inst, val, spice in [
        (-2576, "Cfilt_10u", "10uF", "Rser=20m"),
        (-2448, "Cfilt_100n", "100nF", "Rser=20m Lser=1nH"),
        (-2320, "Cfilt_10n", "10nF", "Rser=20m Lser=0.6nH"),
    ]:
        wire(x, 144, x, 176)
        cap_v(x, 176, inst, val, spice)
        wire(x, 240, x, 272)
        flag(x, 272, "0")

    joined = "\r\n".join(out) + "\r\n"
    assert "\u00b5" not in joined and "µ" not in joined, "Found non-ASCII micro sign in ASC!"
    asc_path.write_bytes(joined.encode("utf-16-le"))
    print(f"Updated {asc_path.name} -> v9 ({len(out)} lines, utf-16-le no BOM)")


def render_7vrc_preview():
    asc_path = NVG / "New_3Branch_100k_1M_10M.asc"
    lines = asc_path.read_bytes().decode("utf-16-le").splitlines()
    wires, flags, syms, texts = [], [], [], []
    cur = None
    for l in lines:
        if l.startswith("WIRE "):
            p = l.split()
            wires.append((int(p[1]), int(p[2]), int(p[3]), int(p[4])))
        elif l.startswith("FLAG "):
            p = l.split(None, 3)
            flags.append((int(p[1]), int(p[2]), p[3]))
        elif l.startswith("SYMBOL "):
            p = l.split()
            cur = {"type": p[1], "x": int(p[2]), "y": int(p[3]), "ori": p[4], "attrs": {}}
            syms.append(cur)
        elif l.startswith("SYMATTR ") and cur is not None:
            p = l.split(None, 2)
            cur["attrs"][p[1]] = p[2] if len(p) > 2 else ""
        elif l.startswith("TEXT "):
            p = l.split(None, 5)
            texts.append((int(p[1]), int(p[2]), p[5]))

    x0, y0, x1, y1 = -2920, 20, -2140, 340
    scale = 1.4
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
        spice = s["attrs"].get("SpiceLine", "")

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
                # For R90 placed at (x+96, y-16), body spans x..x+80 and y-16..y+16
                d.text(P(sx - 80, sy - 20), inst, fill=(140, 0, 0), font=font)
                d.text(P(sx - 68, sy + 42), val, fill=(0, 0, 140), font=font)
        elif st == "cap":
            d.line([T(16, 0), T(16, 28)], fill=(0, 0, 140), width=2)
            d.line([T(16, 36), T(16, 64)], fill=(0, 0, 140), width=2)
            d.line([T(0, 28), T(32, 28)], fill=(0, 0, 140), width=3)
            d.line([T(0, 36), T(32, 36)], fill=(0, 0, 140), width=3)
            d.text(T(36, 4), inst, fill=(140, 0, 0), font=font)
            d.text(T(36, 24), val, fill=(0, 0, 140), font=font)
            if spice:
                d.text(T(36, 44), spice, fill=(80, 80, 80), font=font)
        elif st == "voltage":
            # LTspice voltage R0: top pin (0,16), bottom pin (0,96), circle center (0,56) r=24
            p1, p2 = P(sx - 24, sy + 32), P(sx + 24, sy + 80)
            d.line([P(sx, sy + 16), P(sx, sy + 32)], fill=(0, 0, 140), width=2)
            d.line([P(sx, sy + 80), P(sx, sy + 96)], fill=(0, 0, 140), width=2)
            d.ellipse([p1, p2], outline=(0, 0, 140), width=2)
            d.text(P(sx - 5, sy + 34), "+", fill=(0, 0, 140), font=font_b)
            d.text(P(sx - 4, sy + 60), "-", fill=(0, 0, 140), font=font_b)
            d.text(P(sx - 48, sy + 36), inst, fill=(140, 0, 0), font=font_b)
            d.text(P(sx - 48, sy + 58), val, fill=(0, 0, 140), font=font)

    for fx, fy, name in flags:
        if not (x0 - 40 <= fx <= x1 + 40 and y0 - 40 <= fy <= y1 + 40):
            continue
        px, py = P(fx, fy)
        if name == "0":
            s = 11
            d.polygon([(px - s, py), (px + s, py), (px, py + s)], outline=(0, 96, 0), fill=(252, 252, 248))
        else:
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(0, 100, 180))
            d.text((px + 4, py - 20), name, fill=(0, 100, 180), font=font_b)

    for tx, ty, content in texts:
        if x0 <= tx <= x1 and y0 <= ty <= y1:
            d.text(P(tx, ty), content, fill=(0, 110, 110), font=font_b)

    d.rectangle([0, 0, W, 30], fill=(35, 55, 80))
    d.text((12, 6), "v9 +7V JFET Drain RC Decoupling Block Preview", fill=(255, 255, 255), font=font_b)
    out_png = ART_DIR / "v9_asc_preview_7vrc.png"
    img.save(out_png)
    print(f"Rendered {out_png} ({W}x{H})")


if __name__ == "__main__":
    update_cir_v9(NVG / "New_3Branch_100k_1M_10M.cir", is_psrr_tb=False)
    update_cir_v9(NVG / "New_3Branch_Noise_Breakdown.cir", is_psrr_tb=False)
    update_cir_v9(NVG / "New_3Branch_with_7V_RC_Filter.cir", is_psrr_tb=True)
    update_asc_v9()
    render_7vrc_preview()
