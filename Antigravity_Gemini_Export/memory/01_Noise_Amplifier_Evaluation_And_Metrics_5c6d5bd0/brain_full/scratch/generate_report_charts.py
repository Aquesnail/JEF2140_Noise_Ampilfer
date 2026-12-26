import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
NVG = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND")
SRC_CIR = NVG / "New_3Branch_100k_1M_10M.cir"
ART_DIR = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9")
WORK_DIR = NVG / "tests" / "mmbfj309_mismatch"  # relative paths already match!
REL_MODELS = r"..\..\..\models"
REL_BIAS = r"..\.."

BASE_JFE_BETA = 14.24e-3
BASE_JFE_VTO = -0.975
BASE_J309_BETA = 4.682e-3
BASE_J309_VTO = -2.075
BASE_J309_LAM = 14.5e-3

# Fonts (Microsoft YaHei for crisp CJK + Consolas for numbers if needed)
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
FONT_BD_PATH = r"C:\Windows\Fonts\msyhbd.ttc"
if not Path(FONT_PATH).exists():
    FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"
if not Path(FONT_BD_PATH).exists():
    FONT_BD_PATH = FONT_PATH


def get_font(sz, bold=False):
    return ImageFont.truetype(FONT_BD_PATH if bold else FONT_PATH, sz)


def load_base():
    out = []
    for l in SRC_CIR.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".lib {REL_MODELS}\\{nm}")
        elif l.startswith(".loadbias "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".loadbias {REL_BIAS}\\{nm}")
        elif l.startswith(".meas AC "):
            continue
        elif l.startswith(".ac "):
            out.append(".ac dec 25 1 20Meg")
        else:
            out.append(l)
    return out


def build_cir(mode, *, rd=None, rlo=None, rhi=None, rc7v=False,
              jfe_dvto=0.0, jfe_dbeta_pct=0.0, jfe_dlam_pct=0.0,
              j309_dvto=0.0, j309_dbeta_pct=0.0, drd_pct=0.0,
              noise_node="OUT_10M"):
    lines = load_base()
    extra = []
    need_jfe = (jfe_dvto or jfe_dbeta_pct or jfe_dlam_pct)
    if need_jfe:
        b = BASE_JFE_BETA * (1 + jfe_dbeta_pct / 100)
        v = BASE_JFE_VTO + jfe_dvto
        lm = 11.9e-3 * (1 + jfe_dlam_pct / 100)
        extra.extend([
            ".SUBCKT JFEx140_MM D G S VCH VCL",
            ".model DJFEx140_MM D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
            f".model NJFEx140_MM NJF (BETA={b:.6g} BETATCE=-0.22 VTO={v:.6g} VTOTC=0.45m LAMBDA={lm:.6g} RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
            "J_J1 D G S NJFEx140_MM",
            "D_D1 G D DJFEx140_MM",
            "X_U1 D VCH VCL ESD_OUT_JFEx140",
            "X_U2 G VCH VCL ESD_OUT_JFEx140",
            "X_U3 S VCH VCL ESD_OUT_JFEx140",
            ".ENDS JFEx140_MM",
        ])
    need_j309 = (j309_dvto or j309_dbeta_pct)
    if need_j309:
        b = BASE_J309_BETA * (1 + j309_dbeta_pct / 100)
        v = BASE_J309_VTO + j309_dvto
        extra.append(
            f".model MMBFJ309_MM NJF(Beta={b:.6g} Betatce=-0.5 Rd=1 Rs=1 Lambda={BASE_J309_LAM:.6g} Vto={v:.6g}"
            " Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u"
            " Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)"
        )
    out = []
    for l in lines:
        if l.startswith(".ac "):
            if mode == "noise":
                out.append(f".noise V({noise_node}) V2 dec 25 1 20Meg")
            else:
                out.append(l)
            continue
        if l.startswith("V2 VIN 0 "):
            l = "V2 VIN 0 AC 1" if mode in ("vin", "noise") else "V2 VIN 0 DC 0"
        elif l.startswith("V3 7V 0 "):
            l = "V3 7V 0 DC 7 AC 1" if mode == "p7" else "V3 7V 0 7V"
        elif l.startswith("V4 -3V 0 "):
            l = "V4 -3V 0 DC -3 AC 1" if mode == "m3" else "V4 -3V 0 -3V"
        elif rc7v and l.startswith("R6 7V VO1-"):
            out.extend([
                "Rfilt7 7V 7V_JFET 22R",
                "Cfilt7a 7V_JFET 0 10uF Rser=0.01 Lser=2nH",
                "Cfilt7b 7V_JFET 0 100nF Lser=1nH",
                "Cfilt7c 7V_JFET 0 10nF Lser=0.8nH",
                "R6 7V_JFET VO1- 1.8K",
            ])
            continue
        elif rc7v and l.startswith(("R7 7V VO1+", "R14 7V VO2-", "R17 7V VO2+")):
            l = l.replace(" 7V ", " 7V_JFET ", 1)
        if rd and l.startswith(("R6 ", "R7 ", "R14 ", "R17 ")):
            p = l.split(); p[3] = rd; l = " ".join(p)
        if drd_pct and l.startswith(("R6 ", "R14 ")):
            p = l.split()
            rnum = float(p[3].replace("K", "e3")) * (1 + drd_pct / 100)
            p[3] = f"{rnum:.4f}"
            l = " ".join(p)
        if rlo and l.startswith(("R39 ", "R3 ")):
            p = l.split(); p[3] = rlo; l = " ".join(p)
        if rhi and l.startswith(("R40 ", "R4 ")):
            p = l.split(); p[3] = rhi; l = " ".join(p)
        if need_jfe and l.startswith(("X§U2 ", "X§U6 ")):
            l = l.replace(" JFEx140", " JFEx140_MM")
        if need_j309 and l.startswith(("JF1 ", "JF3 ")):
            l = l.replace(" MMBFJ309", " MMBFJ309_MM")
        if l.startswith(".end"):
            out.extend(extra)
            if mode == "noise":
                out.append(".save V(inoise) V(onoise)")
            else:
                out.append(".save V(OUT_100K) V(OUT_1M) V(OUT_10M)")
            out.append(l)
            continue
        out.append(l)
    return out


def parse_raw_ascii(raw_p: Path, is_complex: bool):
    lines = raw_p.read_text(encoding="utf-8", errors="replace").splitlines()
    nvars = npts = 0
    names = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("No. Variables:"):
            nvars = int(lines[i].split(":", 1)[1].strip())
        elif lines[i].startswith("No. Points:"):
            npts = int(lines[i].split(":", 1)[1].strip())
        elif lines[i].startswith("Variables:"):
            i += 1
            for _ in range(nvars):
                names.append(lines[i].strip().split()[1].lower())
                i += 1
            continue
        elif lines[i].startswith("Values:"):
            i += 1
            break
        i += 1
    data = {n: [] for n in names}
    for _ in range(npts):
        tok0 = lines[i].strip().split()[1]
        if is_complex:
            re0, _ = tok0.split(",")
            data[names[0]].append(float(re0))
        else:
            data[names[0]].append(float(tok0))
        i += 1
        for v in range(1, nvars):
            tok = lines[i].strip().split()[0]
            if is_complex:
                rv, iv = tok.split(",")
                data[names[v]].append(math.hypot(float(rv), float(iv)))
            else:
                data[names[v]].append(float(tok))
            i += 1
    return data


def run_job(args):
    name, mode, kw = args
    cir = WORK_DIR / f"_rep_{name}.cir"
    lines = build_cir(mode, **kw)
    cir.write_text("\n".join(lines) + "\n", encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(WORK_DIR), capture_output=True, text=True)
    raw_p = cir.with_suffix(".raw")
    data = None
    if r.returncode == 0 and raw_p.exists():
        data = parse_raw_ascii(raw_p, is_complex=(mode != "noise"))
    for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):
        p = cir.with_suffix(ext)
        if p.exists():
            p.unlink()
    print(f"  done {name} ({'OK' if data else 'FAIL'})", flush=True)
    return name, data


# =============================================================================
# Reusable clean plotting helpers (Pillow 2D plots)
# =============================================================================
PALETTE = {
    "bg": (255, 255, 255),
    "plot_bg": (250, 251, 253),
    "grid": (222, 227, 235),
    "axis": (65, 75, 92),
    "text": (30, 38, 52),
    "muted": (105, 115, 132),
    "blue": (31, 119, 180),
    "orange": (235, 112, 32),
    "green": (40, 155, 85),
    "red": (214, 48, 49),
    "purple": (132, 85, 195),
    "teal": (0, 155, 165),
    "gray": (125, 135, 150),
    "amber": (230, 165, 25),
}


def db20(x):
    return 20.0 * math.log10(max(x, 1e-18))


def draw_log_axes(d, box, title, xlabel, ylabel, x_min, x_max, y_min, y_max, y_step, x_ticks=None):
    lx, ty, rx, by = box
    d.rectangle(box, fill=PALETTE["plot_bg"], outline=PALETTE["axis"], width=2)
    f_title = get_font(20, bold=True)
    f_lbl = get_font(16, bold=False)
    f_tk = get_font(13, bold=False)

    def mx(x):
        return lx + (math.log10(x) - math.log10(x_min)) / (math.log10(x_max) - math.log10(x_min)) * (rx - lx)

    def my(y):
        return by - (y - y_min) / (y_max - y_min) * (by - ty)

    if x_ticks is None:
        x_ticks = [1, 10, 100, 1e3, 1e4, 1e5, 1e6, 1e7]
    # Minor log grid
    exp0 = int(math.floor(math.log10(x_min)))
    exp1 = int(math.ceil(math.log10(x_max)))
    for e in range(exp0, exp1 + 1):
        for m in range(2, 10):
            xv = m * (10 ** e)
            if x_min < xv < x_max:
                px = mx(xv)
                d.line([(px, ty), (px, by)], fill=(238, 241, 246), width=1)
    for xv in x_ticks:
        px = mx(xv)
        if lx <= px <= rx:
            d.line([(px, ty), (px, by)], fill=PALETTE["grid"], width=1)
            lbl = (
                f"{int(xv/1e6)}M" if xv >= 1e6 else
                f"{int(xv/1e3)}k" if xv >= 1e3 else
                f"{int(xv)}"
            )
            bb = d.textbbox((0, 0), lbl, font=f_tk)
            d.text((px - (bb[2] - bb[0]) / 2, by + 6), lbl, fill=PALETTE["text"], font=f_tk)

    y = y_min
    while y <= y_max + 1e-6:
        py = my(y)
        d.line([(lx, py), (rx, py)], fill=PALETTE["grid"], width=1)
        lbl = f"{y:.0f}" if abs(y - round(y)) < 1e-6 else f"{y:.1f}"
        bb = d.textbbox((0, 0), lbl, font=f_tk)
        d.text((lx - (bb[2] - bb[0]) - 8, py - (bb[3] - bb[1]) / 2 - 1), lbl, fill=PALETTE["text"], font=f_tk)
        y += y_step

    # Re-stroke axes border cleanly
    d.rectangle(box, outline=PALETTE["axis"], width=2)
    # Title & labels
    tbb = d.textbbox((0, 0), title, font=f_title)
    d.text(((lx + rx) / 2 - (tbb[2] - tbb[0]) / 2, ty - 34), title, fill=PALETTE["text"], font=f_title)
    xbb = d.textbbox((0, 0), xlabel, font=f_lbl)
    d.text(((lx + rx) / 2 - (xbb[2] - xbb[0]) / 2, by + 28), xlabel, fill=PALETTE["muted"], font=f_lbl)
    d.text((lx, ty - 58 if False else ty - 34), "", fill=PALETTE["muted"], font=f_lbl)
    # Vertical Y label via temp rotated image
    yimg = Image.new("RGBA", (360, 34), (255, 255, 255, 0))
    yd = ImageDraw.Draw(yimg)
    yd.text((0, 4), ylabel, fill=PALETTE["muted"], font=f_lbl)
    ybb = yd.textbbox((0, 4), ylabel, font=f_lbl)
    yimg = yimg.crop((0, 0, ybb[2] + 6, 30)).rotate(90, expand=True)
    d._image.paste(yimg, (lx - 58, int((ty + by) / 2 - yimg.height / 2)), yimg)
    return mx, my


def draw_polyline_clipped(d, box, xs, ys, mx, my, color, width=3, dashed=False):
    lx, ty, rx, by = box
    pts = []
    for x, y in zip(xs, ys):
        px, py = mx(x), my(y)
        py = max(ty, min(by, py))
        if lx <= px <= rx:
            pts.append((px, py))
    if len(pts) < 2:
        return
    if not dashed:
        d.line(pts, fill=color, width=width, joint="curve")
    else:
        for i in range(0, len(pts) - 1):
            if i % 2 == 0:
                d.line([pts[i], pts[i + 1]], fill=color, width=width)


def draw_legend(d, x, y, items):
    f = get_font(13, bold=False)
    w = max(d.textbbox((0, 0), lbl, font=f)[2] for lbl, _, _ in items) + 46
    h = len(items) * 22 + 12
    d.rectangle([x, y, x + w, y + h], fill=(255, 255, 255), outline=(200, 208, 220), width=1)
    for idx, (lbl, col, dashed) in enumerate(items):
        cy = y + 16 + idx * 22
        if dashed:
            d.line([(x + 10, cy), (x + 20, cy)], fill=col, width=3)
            d.line([(x + 24, cy), (x + 34, cy)], fill=col, width=3)
        else:
            d.line([(x + 10, cy), (x + 34, cy)], fill=col, width=3)
        d.text((x + 40, cy - 9), lbl, fill=PALETTE["text"], font=f)


def make_fig1(res):
    img = Image.new("RGB", (1500, 620), PALETTE["bg"])
    d = ImageDraw.Draw(img)
    # Left: AC Gain
    box1 = (88, 72, 708, 535)
    mx, my = draw_log_axes(d, box1, "三路输出幅频响应（AC 增益）", "频率 f [Hz]", "增益 [dB]", 1, 2e7, 25, 76, 10)
    vin_nom = res["ac_vin_nom"]
    vin_opt = res["ac_vin_opt"]
    f = vin_nom["frequency"]
    draw_polyline_clipped(d, box1, f, [db20(v) for v in vin_nom["v(out_100k)"]], mx, my, PALETTE["green"], 3)
    draw_polyline_clipped(d, box1, f, [db20(v) for v in vin_nom["v(out_1m)"]], mx, my, PALETTE["blue"], 3)
    draw_polyline_clipped(d, box1, f, [db20(v) for v in vin_nom["v(out_10m)"]], mx, my, PALETTE["orange"], 3)
    draw_polyline_clipped(d, box1, vin_opt["frequency"], [db20(v) for v in vin_opt["v(out_10m)"]], mx, my, PALETTE["purple"], 3, dashed=True)
    draw_legend(d, 104, 390, [
        ("OUT_100K (70.0 dB, 100 kHz)", PALETTE["green"], False),
        ("OUT_1M   (70.0 dB, 1.0 MHz)", PALETTE["blue"], False),
        ("OUT_10M  (58.4 dB, 原版 1.8k)", PALETTE["orange"], False),
        ("OUT_10M  (Rd=1.5k + VG=0.88V)", PALETTE["purple"], True),
    ])

    # Right: Input-Referred Noise Density
    box2 = (820, 72, 1455, 535)
    mx2, my2 = draw_log_axes(d, box2, "输入等效电压噪声密度 e_n,in", "频率 f [Hz]", "e_n,in [nV/√Hz]", 1, 2e7, 1.0, 8.0, 1.0)
    for key, lbl, col, dsh in [
        ("ns_100k", "OUT_100K (10Hz: 1.430)", PALETTE["green"], False),
        ("ns_1m", "OUT_1M   (10Hz: 1.564)", PALETTE["blue"], False),
        ("ns_10m", "OUT_10M  (10Hz: 1.559)", PALETTE["orange"], False),
        ("ns_opt", "OUT_10M  (Rd=1.5k, +0.007)", PALETTE["purple"], True),
    ]:
        nd = res[key]
        draw_polyline_clipped(d, box2, nd["frequency"], [v * 1e9 for v in nd["v(inoise)"]], mx2, my2, col, 3, dashed=dsh)
    draw_legend(d, 1095, 92, [
        ("OUT_100K (10Hz: 1.430)", PALETTE["green"], False),
        ("OUT_1M   (10Hz: 1.564)", PALETTE["blue"], False),
        ("OUT_10M  (10Hz: 1.559)", PALETTE["orange"], False),
        ("Rd=1.5k  (白噪: 1.219)", PALETTE["purple"], True),
    ])
    # Annotation for 1 Hz crosstalk
    d.text((840, 130), "1 Hz 尖峰: OPA843 基极\n1/f 电流噪声经 VSUM 串扰", fill=PALETTE["red"], font=get_font(12, bold=True))
    # Annotation for white noise floor
    d.text((1040, 480), "白噪声平台: 1.211 nV/√Hz (≈ 88.5 Ω)", fill=PALETTE["muted"], font=get_font(13, bold=True))
    img.save(ART_DIR / "fig1_freq_response_noise.png")
    print("Saved fig1_freq_response_noise.png")


def make_fig2():
    img = Image.new("RGB", (1500, 620), PALETTE["bg"])
    d = ImageDraw.Draw(img)
    f_title = get_font(20, bold=True)
    f_sub = get_font(15, bold=True)
    f_tk = get_font(13, bold=False)

    # Exact verified Sum/Tot = 1.0000 breakdown data
    freqs = ["1 Hz", "10 Hz", "100 Hz", "1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"]
    cats = [
        ("JFE2140 (U2/3/6/7)", PALETTE["blue"]),
        ("Rd 1.8kΩ (R6/7/14/17)", PALETTE["teal"]),
        ("输入/反馈 10Ω 电阻", PALETTE["green"]),
        ("前级 OPA161x (U5/14)", PALETTE["amber"]),
        ("后级 B3 OPA843", PALETTE["red"]),
        ("后级 B2 OPA843", PALETTE["purple"]),
        ("其他 (<1%)", PALETTE["gray"]),
    ]

    # OUT_10M % power
    data_10m = [
        [3.25, 0.17, 0.28, 3.03, 62.09, 31.15, 0.03],
        [51.00, 3.97, 6.65, 8.32, 22.98, 6.90, 0.18],
        [75.59, 6.19, 10.38, 3.13, 3.47, 0.98, 0.26],
        [79.41, 6.53, 10.96, 2.26, 0.45, 0.11, 0.28],
        [79.81, 6.57, 11.02, 2.17, 0.13, 0.03, 0.27],
        [79.85, 6.57, 11.02, 2.16, 0.10, 0.02, 0.28],
        [79.83, 6.58, 11.02, 2.18, 0.10, 0.02, 0.27],
        [77.94, 6.56, 10.77, 3.78, 0.23, 0.05, 0.67],
    ]
    # OUT_100K % power (focus on 1 Hz, 10 Hz, 100 Hz, 1 kHz, 10 kHz, 100 kHz)
    freqs_100k = ["1 Hz", "10 Hz", "100 Hz", "1 kHz", "10 kHz", "100 kHz"]
    data_100k = [
        [4.70, 0.24, 0.41, 4.38, 45.05, 45.05, 0.17],
        [60.64, 4.71, 7.90, 9.89, 8.20, 8.20, 0.46],
        [77.46, 6.34, 10.63, 3.20, 1.00, 1.00, 0.37],
        [79.63, 6.55, 10.98, 2.27, 0.11, 0.11, 0.35],
        [79.85, 6.57, 11.02, 2.17, 0.02, 0.02, 0.35],
        [79.87, 6.58, 11.02, 2.16, 0.01, 0.01, 0.35],
    ]

    def draw_stacked(box, title, flbls, rows):
        lx, ty, rx, by = box
        d.rectangle(box, fill=PALETTE["plot_bg"], outline=PALETTE["axis"], width=2)
        tbb = d.textbbox((0, 0), title, font=f_title)
        d.text(((lx + rx) / 2 - (tbb[2] - tbb[0]) / 2, ty - 34), title, fill=PALETTE["text"], font=f_title)
        for pct in range(0, 101, 20):
            py = by - pct / 100 * (by - ty)
            d.line([(lx, py), (rx, py)], fill=PALETTE["grid"], width=1)
            lbl = f"{pct}%"
            bb = d.textbbox((0, 0), lbl, font=f_tk)
            d.text((lx - (bb[2] - bb[0]) - 8, py - 8), lbl, fill=PALETTE["text"], font=f_tk)
        n = len(flbls)
        step = (rx - lx) / n
        bw = step * 0.62
        for i, row in enumerate(rows):
            cx = lx + step * (i + 0.5)
            x0, x1 = cx - bw / 2, cx + bw / 2
            cur_y = by
            for val, (_, col) in zip(row, cats):
                h = val / 100 * (by - ty)
                if h >= 0.8:
                    d.rectangle([x0, cur_y - h, x1, cur_y], fill=col, outline=(255, 255, 255), width=1)
                if val >= 12:
                    t = f"{val:.0f}%"
                    bb = d.textbbox((0, 0), t, font=f_tk)
                    d.text((cx - (bb[2] - bb[0]) / 2, cur_y - h / 2 - 8), t, fill=(255, 255, 255), font=f_tk)
                cur_y -= h
            lbb = d.textbbox((0, 0), flbls[i], font=f_tk)
            d.text((cx - (lbb[2] - lbb[0]) / 2, by + 8), flbls[i], fill=PALETTE["text"], font=f_tk)
        d.rectangle(box, outline=PALETTE["axis"], width=2)

    draw_stacked((78, 72, 748, 505), "OUT_10M 分频段噪声功率占比 (Sum=100%)", freqs, data_10m)
    draw_stacked((830, 72, 1450, 505), "OUT_100K 反向串扰验证 (1 Hz 时 B2+B3 占 90.1%!)", freqs_100k, data_100k)

    # Bottom shared horizontal legend
    lx = 115
    ly = 562
    for lbl, col in cats:
        d.rectangle([lx, ly, lx + 20, ly + 16], fill=col, outline=(180, 180, 180))
        d.text((lx + 26, ly - 1), lbl, fill=PALETTE["text"], font=f_tk)
        lx += d.textbbox((0, 0), lbl, font=f_tk)[2] + 54
    img.save(ART_DIR / "fig2_noise_breakdown_stacked.png")
    print("Saved fig2_noise_breakdown_stacked.png")


def make_fig3(res):
    img = Image.new("RGB", (1500, 620), PALETTE["bg"])
    d = ImageDraw.Draw(img)

    def psrr_curve(vin_d, ps_d, node="v(out_10m)"):
        return [db20(a) - db20(b) for a, b in zip(vin_d[node], ps_d[node])]

    # Left: +7V PSRR+
    box1 = (88, 72, 708, 535)
    mx, my = draw_log_axes(d, box1, "+7V 电源抑制比 PSRR+ (RTI)", "频率 f [Hz]", "PSRR+ [dB]", 1, 2e7, 25, 125, 20)
    f = res["ac_vin_nom"]["frequency"]
    draw_polyline_clipped(d, box1, f, psrr_curve(res["ac_vin_nom"], res["p7_nom"]), mx, my, PALETTE["blue"], 3)
    draw_polyline_clipped(d, box1, f, psrr_curve(res["ac_vin_beta5"], res["p7_beta5"]), mx, my, PALETTE["orange"], 3)
    draw_polyline_clipped(d, box1, f, psrr_curve(res["ac_vin_lam30"], res["p7_lam30"]), mx, my, PALETTE["red"], 3)
    draw_polyline_clipped(d, box1, f, psrr_curve(res["ac_vin_rc7v"], res["p7_rc7v"]), mx, my, PALETTE["green"], 3, dashed=True)
    draw_legend(d, 104, 88, [
        ("标称 (无失配)", PALETTE["blue"], False),
        ("JFE2140 Δβ = +5%", PALETTE["orange"], False),
        ("JFE2140 Δλ = +30%", PALETTE["red"], False),
        ("标称 + 22Ω/MLCC 滤波 (+10 dB)", PALETTE["green"], True),
    ])

    # Right: -3V PSRR-
    box2 = (820, 72, 1455, 535)
    mx2, my2 = draw_log_axes(d, box2, "-3V 电源抑制比 PSRR- (RTI)", "频率 f [Hz]", "PSRR- [dB]", 1, 2e7, 25, 150, 25)
    draw_polyline_clipped(d, box2, f, psrr_curve(res["ac_vin_nom"], res["m3_nom"]), mx2, my2, PALETTE["blue"], 3)
    draw_polyline_clipped(d, box2, f, psrr_curve(res["ac_vin_beta5"], res["m3_beta5"]), mx2, my2, PALETTE["orange"], 3)
    draw_polyline_clipped(d, box2, f, psrr_curve(res["ac_vin_lam30"], res["m3_lam30"]), mx2, my2, PALETTE["purple"], 3)
    draw_polyline_clipped(d, box2, f, psrr_curve(res["ac_vin_j309_p1"], res["m3_j309_p1"]), mx2, my2, PALETTE["red"], 3)
    draw_polyline_clipped(d, box2, f, psrr_curve(res["ac_vin_opt_p1"], res["m3_opt_p1"]), mx2, my2, PALETTE["green"], 3, dashed=True)
    draw_legend(d, 1048, 88, [
        ("标称 (无失配)", PALETTE["blue"], False),
        ("JFE2140 Δβ = +5%", PALETTE["orange"], False),
        ("JFE2140 Δλ = +30% (压至64dB)", PALETTE["purple"], False),
        ("MMBFJ309 ΔVto=+1V (崩至34.5dB)", PALETTE["red"], False),
        ("Rd=1.5k+VG=0.88V, ΔVto=+1V", PALETTE["green"], True),
    ])
    img.save(ART_DIR / "fig3_psrr_curves.png")
    print("Saved fig3_psrr_curves.png")


def make_fig4():
    img = Image.new("RGB", (1500, 620), PALETTE["bg"])
    d = ImageDraw.Draw(img)
    f_title = get_font(20, bold=True)
    f_lbl = get_font(15, bold=False)
    f_tk = get_font(13, bold=False)

    # Left: Vds(U2) and Vds(JF1) margins across Vto = -1, Nom, +1 for 3 bias configs
    box1 = (88, 72, 738, 520)
    lx, ty, rx, by = box1
    d.rectangle(box1, fill=PALETTE["plot_bg"], outline=PALETTE["axis"], width=2)
    tbb = d.textbbox((0, 0), "两端管压降 Vds 裕量对比（U2 与 JF1）", font=f_title)
    d.text(((lx + rx) / 2 - (tbb[2] - tbb[0]) / 2, ty - 34), "两端管压降 Vds 裕量对比（U2 与 JF1）", fill=PALETTE["text"], font=f_title)

    y_max = 3.2
    for yv in [0, 0.6, 1.0, 1.5, 2.0, 2.5, 3.0]:
        py = by - yv / y_max * (by - ty)
        col = PALETTE["red"] if abs(yv - 0.6) < 1e-6 else PALETTE["grid"]
        w = 2 if abs(yv - 0.6) < 1e-6 else 1
        d.line([(lx, py), (rx, py)], fill=col, width=w)
        lbl = f"{yv:.1f}V"
        bb = d.textbbox((0, 0), lbl, font=f_tk)
        d.text((lx - (bb[2] - bb[0]) - 8, py - 8), lbl, fill=PALETTE["red"] if abs(yv - 0.6) < 1e-6 else PALETTE["text"], font=f_tk)
    d.text((lx + 8, by - 0.6 / y_max * (by - ty) - 20), "饱和安全线 ≈ 0.6 V", fill=PALETTE["red"], font=f_tk)

    groups = [
        ("原版\nRd=1.8k\nVG=0.55V", [(2.37, 0.52), (1.39, 1.49), (0.40, 2.49)]),
        ("仅抬VG\nRd=1.8k\nVG=1.05V", [(2.61, 0.27), (1.89, 0.99), (0.90, 1.99)]),
        ("推荐方案\nRd=1.5k\nVG=0.88V", [(2.71, 0.76), (1.72, 1.75), (0.73, 2.75)]),
    ]
    sub_lbls = ["-1V", "Nom", "+1V"]
    g_w = (rx - lx) / 3
    for gi, (gtitle, pairs) in enumerate(groups):
        gx0 = lx + gi * g_w
        if gi > 0:
            d.line([(gx0, ty), (gx0, by)], fill=(210, 216, 226), width=1)
        for si, (vu, vj) in enumerate(pairs):
            cx = gx0 + (si + 0.5) * (g_w / 3)
            bw = 18
            # U2 bar (blue)
            hu = vu / y_max * (by - ty)
            d.rectangle([cx - bw - 1, by - hu, cx - 1, by], fill=PALETTE["blue"])
            # JF1 bar (orange)
            hj = vj / y_max * (by - ty)
            d.rectangle([cx + 1, by - hj, cx + bw + 1, by], fill=PALETTE["orange"] if vj >= 0.6 else PALETTE["red"])
            sbb = d.textbbox((0, 0), sub_lbls[si], font=f_tk)
            d.text((cx - (sbb[2] - sbb[0]) / 2, by + 6), sub_lbls[si], fill=PALETTE["text"], font=f_tk)
        gt_line = gtitle.replace("\n", " / ")
        tbb2 = d.textbbox((0, 0), gt_line, font=f_tk)
        d.text((gx0 + g_w / 2 - (tbb2[2] - tbb2[0]) / 2, by + 28), gt_line, fill=PALETTE["muted"], font=f_tk)
    d.rectangle(box1, outline=PALETTE["axis"], width=2)
    draw_legend(d, 102, 86, [
        ("底管 Vds(U2) JFE2140", PALETTE["blue"], False),
        ("顶管 Vds(JF1) ≥ 0.6V 正常", PALETTE["orange"], False),
        ("顶管 Vds(JF1) < 0.6V 危险", PALETTE["red"], False),
    ])

    # Right: Peaking & Cascode Punch-through V(N011) @ 10 MHz
    box2 = (835, 72, 1455, 520)
    lx2, ty2, rx2, by2 = box2
    d.rectangle(box2, fill=PALETTE["plot_bg"], outline=PALETTE["axis"], width=2)
    tbb = d.textbbox((0, 0), "10 MHz 峰化根因：Cascode 漏穿对比", font=f_title)
    d.text(((lx2 + rx2) / 2 - (tbb[2] - tbb[0]) / 2, ty2 - 34), "10 MHz 峰化根因：Cascode 漏穿对比", fill=PALETTE["text"], font=f_title)

    y2_max = 22.0
    for yv in [0, 5, 10, 15, 20]:
        py = by2 - yv / y2_max * (by2 - ty2)
        d.line([(lx2, py), (rx2, py)], fill=PALETTE["grid"], width=1)
        lbl = f"{yv} dB"
        bb = d.textbbox((0, 0), lbl, font=f_tk)
        d.text((lx2 - (bb[2] - bb[0]) - 8, py - 8), lbl, fill=PALETTE["text"], font=f_tk)

    diag_rows = [
        ("Rd=1.8k, VG=1.05V\nNom (Vds_JF1=0.99V)", 0.97, 0.78, 0.51),
        ("Rd=1.8k, VG=1.05V\nVto=-1V (0.27V!)", 19.57, 2.81, 2.48),
        ("Rd=1.5k, VG=0.88V\nVto=-1V (0.76V)", 0.48, 0.02, 0.04),
    ]
    sw = (rx2 - lx2) / 3
    for i, (lbl, n11, o1pk, o10pk) in enumerate(diag_rows):
        cx = lx2 + (i + 0.5) * sw
        bars = [
            (n11, PALETTE["red"] if n11 > 10 else PALETTE["teal"]),
            (o1pk, PALETTE["orange"]),
            (o10pk, PALETTE["purple"]),
        ]
        bw = 32
        for bi, (val, col) in enumerate(bars):
            bx0 = cx + (bi - 1.5) * (bw + 6)
            bh = max(2, val / y2_max * (by2 - ty2))
            d.rectangle([bx0, by2 - bh, bx0 + bw, by2], fill=col)
            vt = f"{val:.2f}"
            vbb = d.textbbox((0, 0), vt, font=f_tk)
            d.text((bx0 + bw / 2 - (vbb[2] - vbb[0]) / 2, by2 - bh - 18), vt, fill=PALETTE["text"], font=f_tk)
        for li, ln in enumerate(lbl.split("\n")):
            lbb = d.textbbox((0, 0), ln, font=f_tk)
            d.text((cx - (lbb[2] - lbb[0]) / 2, by2 + 8 + li * 18), ln, fill=PALETTE["text"], font=f_tk)
    d.rectangle(box2, outline=PALETTE["axis"], width=2)
    draw_legend(d, 855, 86, [
        ("V(N011) @ 10MHz (Cascode 源极穿通)", PALETTE["red"], False),
        ("前级 OUT1 峰化 [dB]", PALETTE["orange"], False),
        ("后级 OUT_10M 峰化 [dB]", PALETTE["purple"], False),
    ])
    img.save(ART_DIR / "fig4_mmbfj309_headroom_and_peaking.png")
    print("Saved fig4_mmbfj309_headroom_and_peaking.png")


def main():
    jobs = [
        ("ac_vin_nom", "vin", dict()),
        ("ac_vin_opt", "vin", dict(rd="1.5K", rlo="3.92K", rhi="6.19K")),
        ("ns_100k", "noise", dict(noise_node="OUT_100K")),
        ("ns_1m", "noise", dict(noise_node="OUT_1M")),
        ("ns_10m", "noise", dict(noise_node="OUT_10M")),
        ("ns_opt", "noise", dict(noise_node="OUT_10M", rd="1.5K", rlo="3.92K", rhi="6.19K")),
        ("p7_nom", "p7", dict()),
        ("m3_nom", "m3", dict()),
        ("ac_vin_beta5", "vin", dict(jfe_dbeta_pct=5.0)),
        ("p7_beta5", "p7", dict(jfe_dbeta_pct=5.0)),
        ("m3_beta5", "m3", dict(jfe_dbeta_pct=5.0)),
        ("ac_vin_lam30", "vin", dict(jfe_dlam_pct=30.0)),
        ("p7_lam30", "p7", dict(jfe_dlam_pct=30.0)),
        ("m3_lam30", "m3", dict(jfe_dlam_pct=30.0)),
        ("ac_vin_rc7v", "vin", dict(rc7v=True)),
        ("p7_rc7v", "p7", dict(rc7v=True)),
        ("ac_vin_j309_p1", "vin", dict(j309_dvto=+1.0)),
        ("m3_j309_p1", "m3", dict(j309_dvto=+1.0)),
        ("ac_vin_opt_p1", "vin", dict(rd="1.5K", rlo="3.92K", rhi="6.19K", j309_dvto=+1.0)),
        ("m3_opt_p1", "m3", dict(rd="1.5K", rlo="3.92K", rhi="6.19K", j309_dvto=+1.0)),
    ]
    print(f"Running {len(jobs)} LTspice sweeps for smooth report curves...", flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        res = dict(ex.map(run_job, jobs))

    make_fig1(res)
    make_fig2()
    make_fig3(res)
    make_fig4()
    print("ALL 4 CHARTS GENERATED!", flush=True)


if __name__ == "__main__":
    main()
