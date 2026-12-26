import subprocess
from collections import defaultdict
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
OUT_ASC = REPO / "Simulation" / "No_Virtual_GND" / "New_3Branch_100k_1M_10M.asc"
ART_DIR = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9")


def build_asc():
    raw = subprocess.check_output(
        ["git", "show", "sim/v4-psrr-measure:Simulation/No_Virtual_GND/3V_VGND__JFET_CASCODE_BJT.asc"]
    )
    v4_txt = raw.decode("utf-16-le", errors="replace").lstrip("\ufeff")
    v4_lines = v4_txt.splitlines()

    # Keep header + front-end (everything belonging to x < 350)
    out = []
    skip_block = False
    i = 0
    while i < len(v4_lines):
        line = v4_lines[i]
        if line.startswith("SHEET "):
            # Expand sheet bounds to comfortably include post-stage
            out.append("SHEET 1 5600 3200")
            i += 1
            continue
        if line.startswith("WIRE "):
            _, x1, y1, x2, y2 = line.split()
            if max(int(x1), int(x2)) >= 350:
                i += 1
                continue
            out.append(line)
            i += 1
            continue
        if line.startswith("FLAG "):
            parts = line.split()
            if int(parts[1]) >= 350:
                i += 1
                continue
            out.append(line)
            i += 1
            continue
        if line.startswith("SYMBOL "):
            parts = line.split()
            x = int(parts[2])
            if x >= 350:
                skip_block = True
                i += 1
                continue
            skip_block = False
            out.append(line)
            i += 1
            continue
        if skip_block:
            if line.startswith(("WINDOW ", "SYMATTR ")):
                i += 1
                continue
            skip_block = False
        if line.startswith("TEXT "):
            # Keep only MMBFJ309 model (we will place tidy directives separately)
            if ".model MMBFJ309" in line:
                out.append("TEXT -968 -488 Left 2 !.model MMBFJ309 NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-2.075\\n+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u\\n+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)")
            i += 1
            continue
        # Update C3 from 100nF -> 22µF to match New_3Branch_100k_1M_10M.cir
        if line.strip() == "SYMATTR InstName C3":
            out.append(line)
            if i + 1 < len(v4_lines) and v4_lines[i + 1].startswith("SYMATTR Value"):
                out.append("SYMATTR Value 22uF")
                i += 2
                continue
        out.append(line)
        i += 1

    # Helper emitters (16-px LTspice grid)
    def wire(x1, y1, x2, y2):
        out.append(f"WIRE {x1} {y1} {x2} {y2}")

    def flag(x, y, name):
        out.append(f"FLAG {x} {y} {name}")

    def res_v(x, y, inst, val):
        # pin1=(x,y), pin2=(x,y+80)
        out.append(f"SYMBOL res {x-16} {y-16} R0")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")

    def res_h(x, y, inst, val):
        # pin1=(x,y), pin2=(x+80,y)
        out.append(f"SYMBOL res {x+96} {y-16} R90")
        out.append("WINDOW 0 0 56 VBottom 2")
        out.append("WINDOW 3 32 56 VTop 2")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")

    def cap_v(x, y, inst, val, spice=None):
        # pin1=(x,y), pin2=(x,y+64)
        out.append(f"SYMBOL cap {x-16} {y} R0")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")
        if spice:
            out.append(f"SYMATTR SpiceLine {spice}")

    def cap_h(x, y, inst, val, spice=None):
        # pin1=(x,y), pin2=(x+64,y)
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
    # NEW 3-BRANCH POST-STAGE (clean orthogonal grid layout)
    # =========================================================================
    text(496, 432, ";=== Passive Dual-Channel Summing Bus (VSUM = 0.5*(OUT1+OUT2)) ===", 2)

    # Top summing leg: OUT1 (y=640) + Csum1c (y=560)
    flag(528, 640, "OUT1")
    wire(528, 640, 608, 640)
    wire(608, 560, 608, 640)
    wire(608, 560, 656, 560)
    cap_h(656, 560, "Csum1c", "100nF", "Lser=1nH")
    wire(720, 560, 768, 560)
    wire(768, 560, 768, 640)

    wire(608, 640, 656, 640)
    cap_h(656, 640, "Csum1", "220uF", "Lser=20nH")
    wire(720, 640, 768, 640)

    wire(768, 640, 816, 640)
    res_h(816, 640, "Rsum1", "220R")
    wire(896, 640, 960, 640)

    # Bottom summing leg: OUT2 (y=896) + Csum2c (y=816)
    flag(528, 896, "OUT2")
    wire(528, 896, 608, 896)
    wire(608, 816, 608, 896)
    wire(608, 816, 656, 816)
    cap_h(656, 816, "Csum2c", "100nF", "Lser=1nH")
    wire(720, 816, 768, 816)
    wire(768, 816, 768, 896)

    wire(608, 896, 656, 896)
    cap_h(656, 896, "Csum2", "220uF", "Lser=20nH")
    wire(720, 896, 768, 896)

    wire(768, 896, 816, 896)
    res_h(816, 896, "Rsum2", "220R")
    wire(896, 896, 960, 896)

    # VSUM vertical bus + tap + Rsum_gnd
    wire(960, 640, 960, 896)
    wire(960, 768, 1056, 768)
    flag(1056, 768, "VSUM")

    wire(960, 896, 960, 944)
    res_v(960, 944, "Rsum_gnd", "10K")
    wire(960, 1024, 960, 1056)
    flag(960, 1056, "0")

    # Reusable non-inverting post-stage branch builder
    def post_branch(
        *,
        idx: int,
        title: str,
        sym_name: str,
        half_w: int,
        op_x: int,
        op_y: int,
        rf_val: str,
        out_flag: str,
        rlp_val: str = None,
        clp_val: str = None,
    ):
        text(op_x - 240, op_y - 224, f";--- {title} ---", 2)
        out.append(f"SYMBOL {sym_name} {op_x} {op_y} R0")
        out.append(f"SYMATTR InstName U_B{idx}")

        x_in = op_x - half_w
        x_out = op_x + half_w
        y_inp = op_y - 16
        y_inn = op_y + 16
        y_vcc = op_y - 32
        y_vee = op_y
        y_out = op_y + 32

        # IN+ from VSUM
        wire(x_in - 160, y_inp, x_in, y_inp)
        flag(x_in - 160, y_inp, "VSUM")

        # Power rails (short stubs, zero crossings)
        wire(x_out, y_vcc, x_out + 48, y_vcc)
        flag(x_out + 48, y_vcc, "7V")
        wire(x_out, y_vee, x_out + 48, y_vee)
        flag(x_out + 48, y_vee, "-3V")

        # Feedback Rf above op-amp
        x_fb = x_in - 80
        x_out_tap = x_out + 128
        y_rf = op_y - 128
        wire(x_fb, y_inn, x_in, y_inn)
        wire(x_fb, y_rf, x_fb, y_inn)
        wire(x_fb, y_rf, op_x - 48, y_rf)
        res_h(op_x - 48, y_rf, f"Rf_B{idx}", rf_val)
        wire(op_x + 32, y_rf, x_out_tap, y_rf)
        wire(x_out_tap, y_rf, x_out_tap, y_out)

        # Output stem past VCC/VEE stubs
        wire(x_out, y_out, x_out_tap, y_out)

        # Rg + parallel Cg // Cgc to GND
        wire(x_fb, y_inn, x_fb, op_y + 64)
        res_v(x_fb, op_y + 64, f"Rg_B{idx}", "100R")
        wire(x_fb, op_y + 144, x_fb, op_y + 176)
        wire(x_fb - 64, op_y + 176, x_fb + 64, op_y + 176)
        wire(x_fb - 64, op_y + 176, x_fb - 64, op_y + 192)
        cap_v(x_fb - 64, op_y + 192, f"Cg_B{idx}", "470uF", "Rser=0.004 Lser=25nH")
        wire(x_fb - 64, op_y + 256, x_fb - 64, op_y + 288)
        wire(x_fb + 64, op_y + 176, x_fb + 64, op_y + 192)
        cap_v(x_fb + 64, op_y + 192, f"Cg_B{idx}c", "100nF", "Lser=1nH")
        wire(x_fb + 64, op_y + 256, x_fb + 64, op_y + 288)
        wire(x_fb - 64, op_y + 288, x_fb + 64, op_y + 288)
        wire(x_fb, op_y + 288, x_fb, op_y + 304)
        flag(x_fb, op_y + 304, "0")

        # Output RC LPF or direct out
        if rlp_val and clp_val:
            wire(x_out_tap, y_out, x_out_tap + 48, y_out)
            res_h(x_out_tap + 48, y_out, f"Rlp_B{idx}", rlp_val)
            x_lp = x_out_tap + 176
            wire(x_out_tap + 128, y_out, x_lp, y_out)
            wire(x_lp, y_out, x_lp, y_out + 48)
            cap_v(x_lp, y_out + 48, f"Clp_B{idx}", clp_val)
            wire(x_lp, y_out + 112, x_lp, y_out + 144)
            flag(x_lp, y_out + 144, "0")
            wire(x_lp, y_out, x_lp + 96, y_out)
            flag(x_lp + 96, y_out, out_flag)
        else:
            wire(x_out_tap, y_out, x_out_tap + 144, y_out)
            flag(x_out_tap + 144, y_out, out_flag)

    post_branch(
        idx=1,
        title="Branch 1: OUT_100K (OPA161x, 80 V/V, 100 kHz LPF)",
        sym_name="OPA161x",
        half_w=64,
        op_x=1520,
        op_y=240,
        rf_val="7.9K",
        rlp_val="160R",
        clp_val="10nF",
        out_flag="OUT_100K",
    )
    post_branch(
        idx=2,
        title="Branch 2: OUT_1M (OPA843, 80 V/V, 1 MHz LPF)",
        sym_name="OPA843",
        half_w=48,
        op_x=1520,
        op_y=864,
        rf_val="7.9K",
        rlp_val="160R",
        clp_val="1nF",
        out_flag="OUT_1M",
    )
    post_branch(
        idx=3,
        title="Branch 3: OUT_10M (OPA843, 21 V/V, Wideband 13.2 MHz)",
        sym_name="OPA843",
        half_w=48,
        op_x=1520,
        op_y=1488,
        rf_val="2K",
        out_flag="OUT_10M",
    )

    # Simulation directives block (cleanly grouped above summing bus, zero overlap)
    dx, dy = 496, 16
    text(dx, dy, ";=== Simulation Directives ===", 2)
    text(dx, dy + 40, "!.options solver=alt", 2)
    text(dx, dy + 80, "!.loadbias 3V_VGND_JFET_FILTER_BJT.txt", 2)
    text(dx, dy + 120, "!.ac dec 100 1 20Meg", 2)
    text(dx, dy + 160, ";.noise V(OUT_10M) V2 dec 50 1 20Meg", 2)
    text(dx, dy + 200, "!.meas AC gain_100k FIND mag(V(OUT_100K)) AT=1k", 2)
    text(dx, dy + 240, "!.meas AC gain_1m FIND mag(V(OUT_1M)) AT=1k", 2)
    text(dx, dy + 280, "!.meas AC gain_10m FIND mag(V(OUT_10M)) AT=1k", 2)

    asc_text = "\n".join(out) + "\n"
    # Replace micro symbol with ASCII 'u' to prevent locale/encoding misparse in LTspice
    asc_text = asc_text.replace("µ", "u")
    OUT_ASC.write_bytes(asc_text.encode("utf-16-le"))
    print(f"Wrote {OUT_ASC} ({len(out)} lines, utf-16-le)")


# =============================================================================
# Visual Renderer: parses the ACTUAL .asc file back and renders crisp PNG!
# =============================================================================
def _rot(dx, dy, orient):
    if orient == "R0": return dx, dy
    if orient == "R90": return -dy, dx
    if orient == "R180": return -dx, -dy
    if orient == "R270": return dy, -dx
    if orient == "M0": return -dx, dy
    if orient == "M90": return -dy, -dx
    if orient == "M180": return dx, -dy
    if orient == "M270": return dy, dx
    return dx, dy


def render_asc(asc_path: Path, png_path: Path, bbox=None, scale=0.85, title=""):
    raw = asc_path.read_bytes()
    enc = "utf-16-le" if b"\x00" in raw[:100] else "utf-8"
    lines = raw.decode(enc, errors="replace").splitlines()
    wires, flags, syms, texts = [], [], [], []
    cur = None
    for l in lines:
        if l.startswith("WIRE "):
            _, x1, y1, x2, y2 = l.split()
            wires.append((int(x1), int(y1), int(x2), int(y2)))
        elif l.startswith("FLAG "):
            parts = l.split(None, 3)
            flags.append((int(parts[1]), int(parts[2]), parts[3]))
        elif l.startswith("SYMBOL "):
            parts = l.split()
            cur = {"type": parts[1], "x": int(parts[2]), "y": int(parts[3]), "ori": parts[4], "attrs": {}}
            syms.append(cur)
        elif l.startswith("SYMATTR ") and cur is not None:
            parts = l.split(None, 2)
            if len(parts) == 3:
                cur["attrs"][parts[1]] = parts[2]
        elif l.startswith("TEXT "):
            parts = l.split(None, 5)
            if len(parts) == 6:
                texts.append((int(parts[1]), int(parts[2]), parts[5]))

    if bbox is None:
        xs = [w[0] for w in wires] + [w[2] for w in wires] + [s["x"] for s in syms]
        ys = [w[1] for w in wires] + [w[3] for w in wires] + [s["y"] for s in syms]
        bbox = (min(xs) - 160, min(ys) - 160, max(xs) + 220, max(ys) + 180)

    x0, y0, x1, y1 = bbox
    W = int((x1 - x0) * scale)
    H = int((y1 - y0) * scale)
    img = Image.new("RGB", (W, H), (252, 252, 248))
    d = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", max(10, int(15 * scale)))
        font_b = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", max(11, int(17 * scale)))
        font_sm = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", max(9, int(12 * scale)))
    except Exception:
        font = font_b = font_sm = ImageFont.load_default()

    def P(x, y):
        return (int((x - x0) * scale), int((y - y0) * scale))

    # Light grid dots (every 64 px)
    for gx in range((x0 // 64) * 64, x1, 64):
        for gy in range((y0 // 64) * 64, y1, 64):
            px, py = P(gx, gy)
            if 0 <= px < W and 0 <= py < H:
                d.point((px, py), fill=(228, 228, 222))

    # Wires + junction count
    deg = defaultdict(int)
    for a, b, c, e in wires:
        d.line([P(a, b), P(c, e)], fill=(0, 96, 0), width=max(1, int(2 * scale)))
        deg[(a, b)] += 1
        deg[(c, e)] += 1

    # Draw T-junction dots (degree >= 3)
    for (jx, jy), cnt in deg.items():
        if cnt >= 3 and x0 <= jx <= x1 and y0 <= jy <= y1:
            px, py = P(jx, jy)
            r = max(2, int(4 * scale))
            d.ellipse([px - r, py - r, px + r, py + r], fill=(0, 96, 0))

    # Symbols
    for s in syms:
        st, sx, sy, ori = s["type"], s["x"], s["y"], s["ori"]
        inst = s["attrs"].get("InstName", "")
        val = s["attrs"].get("Value", "")
        def T(dx, dy):
            rx, ry = _rot(dx, dy, ori)
            return P(sx + rx, sy + ry)

        if st == "res":
            pts = [T(16, 16), T(16, 24), T(32, 32), T(0, 48), T(32, 64), T(0, 80), T(16, 88), T(16, 96)]
            d.line(pts, fill=(0, 0, 140), width=max(1, int(2 * scale)))
            if ori in ("R0", "R180"):
                d.text(T(38, 32), inst, fill=(140, 0, 0), font=font_sm)
                d.text(T(38, 56), val, fill=(0, 0, 140), font=font_sm)
            else:
                tx, ty = T(48, 38)
                d.text((tx - int(18 * scale), ty - int(58 * scale)), inst, fill=(140, 0, 0), font=font_sm)
                d.text((tx - int(18 * scale), ty + int(2 * scale)), val, fill=(0, 0, 140), font=font_sm)
        elif st == "cap":
            d.line([T(16, 0), T(16, 28)], fill=(0, 0, 140), width=max(1, int(2 * scale)))
            d.line([T(16, 36), T(16, 64)], fill=(0, 0, 140), width=max(1, int(2 * scale)))
            d.line([T(0, 28), T(32, 28)], fill=(0, 0, 140), width=max(2, int(2.5 * scale)))
            d.line([T(0, 36), T(32, 36)], fill=(0, 0, 140), width=max(2, int(2.5 * scale)))
            if ori in ("R0", "R180"):
                d.text(T(36, 8), inst, fill=(140, 0, 0), font=font_sm)
                d.text(T(36, 34), val, fill=(0, 0, 140), font=font_sm)
            else:
                tx, ty = T(36, 32)
                d.text((tx - int(20 * scale), ty - int(52 * scale)), inst, fill=(140, 0, 0), font=font_sm)
                d.text((tx - int(20 * scale), ty + int(2 * scale)), val, fill=(0, 0, 140), font=font_sm)
        elif st in ("OPA161x", "OPA843"):
            hw = 64 if st == "OPA161x" else 48
            p1, p2 = T(-hw, -56), T(hw, 56)
            d.rectangle([min(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[0], p2[0]), max(p1[1], p2[1])],
                        fill=(255, 255, 210), outline=(0, 0, 140), width=max(2, int(2 * scale)))
            d.text(T(-hw + 6, -24), "+", fill=(0, 0, 140), font=font_sm)
            d.text(T(-hw + 6, 8), "-", fill=(0, 0, 140), font=font_sm)
            d.text(T(hw - 32, -40), "V+", fill=(80, 80, 80), font=font_sm)
            d.text(T(hw - 32, -8), "V-", fill=(80, 80, 80), font=font_sm)
            d.text(T(-32, -78), inst, fill=(140, 0, 0), font=font_b)
            d.text(T(-36, 60), st, fill=(0, 0, 140), font=font_sm)
        elif st in ("JFEx140", "BCM847DS"):
            p1, p2 = T(-48, -48), T(48, 48)
            d.rectangle([min(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[0], p2[0]), max(p1[1], p2[1])],
                        fill=(235, 245, 255), outline=(0, 0, 140), width=max(1, int(2 * scale)))
            d.text(T(-30, -10), f"{inst}", fill=(140, 0, 0), font=font_sm)
        elif st == "voltage":
            p1, p2 = T(-24, 16), T(24, 64)
            d.ellipse([min(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[0], p2[0]), max(p1[1], p2[1])],
                      fill=(255, 240, 240), outline=(0, 0, 140), width=max(1, int(2 * scale)))
            d.text(T(26, 20), inst, fill=(140, 0, 0), font=font_sm)
        else:
            px, py = P(sx, sy)
            r = max(4, int(12 * scale))
            d.rectangle([px - r, py - r, px + r, py + r], outline=(100, 100, 180), width=1)
            d.text((px + r + 2, py - r), inst, fill=(140, 0, 0), font=font_sm)

    # Flags (GND triangle + net labels)
    for fx, fy, name in flags:
        if not (x0 - 40 <= fx <= x1 + 40 and y0 - 40 <= fy <= y1 + 40):
            continue
        px, py = P(fx, fy)
        if name == "0":
            s = max(6, int(14 * scale))
            d.polygon([(px - s, py), (px + s, py), (px, py + s)], outline=(0, 96, 0), fill=(252, 252, 248))
        else:
            col = (180, 0, 0) if name in ("7V", "-3V") else (0, 100, 180)
            r = max(2, int(3 * scale))
            d.ellipse([px - r, py - r, px + r, py + r], fill=col)
            d.text((px + 4, py - int(16 * scale)), name, fill=col, font=font_b)

    # Texts (comments + directives)
    for tx, ty, content in texts:
        if not (x0 - 40 <= tx <= x1 + 40 and y0 - 40 <= ty <= y1 + 40):
            continue
        px, py = P(tx, ty)
        shown = content.replace("\\n", " ")
        if len(shown) > 85:
            shown = shown[:82] + "..."
        is_dir = shown.startswith("!")
        col = (0, 0, 0) if is_dir else (0, 110, 110)
        d.text((px, py), shown, fill=col, font=font_b if "===" in shown or "---" in shown else font)

    if title:
        d.rectangle([0, 0, W, int(32 * scale)], fill=(35, 55, 80))
        d.text((12, 6), title, fill=(255, 255, 255), font=font_b)

    img.save(png_path)
    print(f"Rendered {png_path} ({W}x{H})")


if __name__ == "__main__":
    build_asc()
    render_asc(
        OUT_ASC,
        ART_DIR / "asc_preview_poststage.png",
        bbox=(450, -50, 2240, 1860),
        scale=0.80,
        title="New_3Branch_100k_1M_10M.asc — Post-Stage Preview (parsed directly from .asc)",
    )
    render_asc(
        OUT_ASC,
        ART_DIR / "asc_preview_full.png",
        bbox=(-3120, -540, 2260, 2180),
        scale=0.34,
        title="New_3Branch_100k_1M_10M.asc — Full Schematic Overview",
    )
