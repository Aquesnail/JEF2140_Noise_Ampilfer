import re
import subprocess
import sys
from pathlib import Path

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
NVG = REPO / "Simulation" / "No_Virtual_GND"
ART_DIR = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_3branch_asc as asc_ren

NEW_POST_CIR = """* ============================================================================
* NEW 3-BRANCH POST-STAGE (v6: Rd=1.5K, VG=0.88V, B2 2x OPA1612, B3 Buffered)
* Post-stage ICs: 2x OPA1612 (U_B1+U_BUF, U_B2a+U_B2b) + 1x OPA843 (U_B3)
* ============================================================================

* --- Dual-Channel AC-Coupled Summing/Averaging Bus (VSUM = 0.5*(OUT1+OUT2) = 40*VIN) ---
Csum1 OUT1 OUT1_AC 220uF Lser=20nH
Csum1c OUT1 OUT1_AC 100nF Lser=1nH
Rsum1 OUT1_AC VSUM 220R

Csum2 OUT2 OUT2_AC 220uF Lser=20nH
Csum2c OUT2 OUT2_AC 100nF Lser=1nH
Rsum2 OUT2_AC VSUM 220R

Rsum_gnd VSUM 0 10K

* --- Branch 1: OPA1612 #1A, 80 V/V (Total ~3200 V/V = 70.0 dB) + RC LPF (100 kHz) ---
X§U_B1 VSUM B1_FB 7V -3V B1_AMP OPA161x
Rf_B1 B1_AMP B1_FB 7.9K
Rg_B1 B1_FB B1_CG 100R
Cg_B1 B1_CG 0 470uF Rser=0.004 Lser=25nH
Cg_B1c B1_CG 0 100nF Lser=1nH
Rlp_B1 B1_AMP OUT_100K 160R
Clp_B1 OUT_100K 0 10nF

* --- Branch 2: OPA1612 #2A + #2B Cascade, 10x * 8x = 80 V/V (Total 70.0 dB) + 1 MHz LPF ---
X§U_B2a VSUM B2a_FB 7V -3V B2a_OUT OPA161x
Rf_B2a B2a_OUT B2a_FB 900R
Rg_B2a B2a_FB B2a_CG 100R
Cg_B2a B2a_CG 0 470uF Rser=0.004 Lser=25nH
Cg_B2ac B2a_CG 0 100nF Lser=1nH

X§U_B2b B2a_OUT B2b_FB 7V -3V B2b_OUT OPA161x
Rf_B2b B2b_OUT B2b_FB 700R
Rg_B2b B2b_FB B2b_CG 100R
Cg_B2b B2b_CG 0 470uF Rser=0.004 Lser=25nH
Cg_B2bc B2b_CG 0 100nF Lser=1nH

Rlp_B2 B2b_OUT OUT_1M 160R
Clp_B2 OUT_1M 0 1nF

* --- Branch 3: OPA1612 #1B Unity-Gain Buffer (isolates VSUM) + OPA843 21 V/V (Wideband) ---
X§U_BUF VSUM BUF_OUT 7V -3V BUF_OUT OPA161x
X§U_B3 BUF_OUT B3_FB 7V -3V OUT_10M OPA843
Rf_B3 OUT_10M B3_FB 2K
Rg_B3 B3_FB B3_CG 100R
Cg_B3 B3_CG 0 470uF Rser=0.004 Lser=25nH
Cg_B3c B3_CG 0 100nF Lser=1nH
"""


def update_cir(cir_path: Path, analysis_override: str = None):
    txt = cir_path.read_text(encoding="utf-8")
    # Update front-end values: Rd=1.5K, R39/R3=3.92K, R40/R4=6.19K
    lines = []
    for l in txt.splitlines():
        if l.startswith(("R6 ", "R7 ", "R14 ", "R17 ")):
            p = l.split(); p[3] = "1.5K"; l = " ".join(p)
        elif l.startswith(("R39 ", "R3 ")):
            p = l.split(); p[3] = "3.92K"; l = " ".join(p)
        elif l.startswith(("R40 ", "R4 ")):
            p = l.split(); p[3] = "6.19K"; l = " ".join(p)
        elif l.startswith("* JFE2140 Composite Front-End"):
            l = "* JFE2140 Composite Front-End (v6: Rd=1.5K, VG=0.88V) + 3-Branch Post-Stage (2x OPA1612 + 1x OPA843)"
        lines.append(l)
    joined = "\n".join(lines)
    # Replace post-stage section up to .options solver=alt
    m_start = re.search(r"(?m)^\* ={20,}\r?\n\* NEW 3-BRANCH POST-STAGE", joined)
    m_end = re.search(r"(?m)^\.options solver=alt", joined)
    assert m_start and m_end, f"Markers not found in {cir_path.name}"
    new_txt = joined[:m_start.start()] + NEW_POST_CIR.strip() + "\n\n" + joined[m_end.start():]
    if analysis_override:
        new_txt = re.sub(r"(?m)^\.(ac|noise) .*$", analysis_override, new_txt, count=1)
    cir_path.write_text(new_txt + ("\n" if not new_txt.endswith("\n") else ""), encoding="utf-8")
    print(f"Updated {cir_path.name}")


def build_v6_asc():
    raw = subprocess.check_output(
        ["git", "show", "sim/v4-psrr-measure:Simulation/No_Virtual_GND/3V_VGND__JFET_CASCODE_BJT.asc"]
    )
    v4_lines = raw.decode("utf-16-le", errors="replace").lstrip("\ufeff").splitlines()

    out = []
    skip_block = False
    i = 0
    val_overrides = {
        "C3": "22uF",
        "R6": "1.5K",
        "R7": "1.5K",
        "R14": "1.5K",
        "R17": "1.5K",
        "R39": "3.92K",
        "R3": "3.92K",
        "R40": "6.19K",
        "R4": "6.19K",
    }
    while i < len(v4_lines):
        line = v4_lines[i]
        if line.startswith("SHEET "):
            out.append("SHEET 1 6200 3400")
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
            if int(line.split()[1]) >= 350:
                i += 1
                continue
            out.append(line)
            i += 1
            continue
        if line.startswith("SYMBOL "):
            if int(line.split()[2]) >= 350:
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
            if ".model MMBFJ309" in line:
                out.append("TEXT -968 -488 Left 2 !.model MMBFJ309 NJF(Beta=4.682m Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto=-2.075\\n+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u\\n+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)")
            i += 1
            continue
        if line.strip().startswith("SYMATTR InstName "):
            inst = line.strip().split()[-1]
            out.append(line)
            if inst in val_overrides and i + 1 < len(v4_lines) and v4_lines[i + 1].startswith("SYMATTR Value"):
                out.append(f"SYMATTR Value {val_overrides[inst]}")
                i += 2
                continue
            i += 1
            continue
        out.append(line)
        i += 1

    def wire(x1, y1, x2, y2):
        out.append(f"WIRE {x1} {y1} {x2} {y2}")

    def flag(x, y, name):
        out.append(f"FLAG {x} {y} {name}")

    def res_v(x, y, inst, val):
        out.append(f"SYMBOL res {x-16} {y-16} R0")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")

    def res_h(x, y, inst, val):
        out.append(f"SYMBOL res {x+96} {y-16} R90")
        out.append("WINDOW 0 0 56 VBottom 2")
        out.append("WINDOW 3 32 56 VTop 2")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")

    def cap_v(x, y, inst, val, spice=None):
        out.append(f"SYMBOL cap {x-16} {y} R0")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")
        if spice:
            out.append(f"SYMATTR SpiceLine {spice}")

    def cap_h(x, y, inst, val, spice=None):
        out.append(f"SYMBOL cap {x+64} {y-16} R90")
        out.append("WINDOW 0 0 32 VBottom 2")
        out.append("WINDOW 3 32 32 VTop 2")
        out.append(f"SYMATTR InstName {inst}")
        out.append(f"SYMATTR Value {val}")
        if spice:
            out.append(f"SYMATTR SpiceLine {spice}")

    def text(x, y, s, size=2):
        out.append(f"TEXT {x} {y} Left {size} {s}")

    def noninv_stage(inst, sym_name, half_w, op_x, op_y, rf_val, rg_suffix, in_flag=None, out_stub_end=None, out_flag=None):
        out.append(f"SYMBOL {sym_name} {op_x} {op_y} R0")
        out.append(f"SYMATTR InstName {inst}")
        x_in = op_x - half_w
        x_out = op_x + half_w
        y_inp = op_y - 16
        y_inn = op_y + 16
        y_vcc = op_y - 32
        y_vee = op_y
        y_out = op_y + 32

        if in_flag:
            wire(x_in - 160, y_inp, x_in, y_inp)
            flag(x_in - 160, y_inp, in_flag)

        wire(x_out, y_vcc, x_out + 48, y_vcc)
        flag(x_out + 48, y_vcc, "7V")
        wire(x_out, y_vee, x_out + 48, y_vee)
        flag(x_out + 48, y_vee, "-3V")

        x_fb = x_in - 80
        x_out_tap = x_out + 128
        y_rf = op_y - 128
        wire(x_fb, y_inn, x_in, y_inn)
        wire(x_fb, y_rf, x_fb, y_inn)
        wire(x_fb, y_rf, op_x - 48, y_rf)
        res_h(op_x - 48, y_rf, f"Rf_{rg_suffix}", rf_val)
        wire(op_x + 32, y_rf, x_out_tap, y_rf)
        wire(x_out_tap, y_rf, x_out_tap, y_out)
        wire(x_out, y_out, x_out_tap, y_out)

        wire(x_fb, y_inn, x_fb, op_y + 64)
        res_v(x_fb, op_y + 64, f"Rg_{rg_suffix}", "100R")
        wire(x_fb, op_y + 144, x_fb, op_y + 176)
        wire(x_fb - 64, op_y + 176, x_fb + 64, op_y + 176)
        wire(x_fb - 64, op_y + 176, x_fb - 64, op_y + 192)
        cap_v(x_fb - 64, op_y + 192, f"Cg_{rg_suffix}", "470uF", "Rser=0.004 Lser=25nH")
        wire(x_fb - 64, op_y + 256, x_fb - 64, op_y + 288)
        wire(x_fb + 64, op_y + 176, x_fb + 64, op_y + 192)
        cap_v(x_fb + 64, op_y + 192, f"Cg_{rg_suffix}c", "100nF", "Lser=1nH")
        wire(x_fb + 64, op_y + 256, x_fb + 64, op_y + 288)
        wire(x_fb - 64, op_y + 288, x_fb + 64, op_y + 288)
        wire(x_fb, op_y + 288, x_fb, op_y + 304)
        flag(x_fb, op_y + 304, "0")

        if out_stub_end:
            wire(x_out_tap, y_out, out_stub_end, y_out)
            if out_flag:
                flag(out_stub_end, y_out, out_flag)
        return x_out_tap, y_out

    def add_lpf(x_start, y, suffix, r_val, c_val, out_flag):
        wire(x_start, y, x_start + 48, y)
        res_h(x_start + 48, y, f"Rlp_{suffix}", r_val)
        x_lp = x_start + 176
        wire(x_start + 128, y, x_lp, y)
        wire(x_lp, y, x_lp, y + 48)
        cap_v(x_lp, y + 48, f"Clp_{suffix}", c_val)
        wire(x_lp, y + 112, x_lp, y + 144)
        flag(x_lp, y + 144, "0")
        wire(x_lp, y, x_lp + 96, y)
        flag(x_lp + 96, y, out_flag)

    # Directives (top-left of post-stage)
    dx, dy = 496, 16
    text(dx, dy, ";=== Simulation Directives (v6: Rd=1.5K, VG=0.88V) ===", 2)
    text(dx, dy + 40, "!.options solver=alt", 2)
    text(dx, dy + 80, "!.loadbias 3V_VGND_3Branch_bias_named.txt", 2)
    text(dx, dy + 120, "!.ac dec 100 1 20Meg", 2)
    text(dx, dy + 160, ";.noise V(OUT_10M) V2 dec 50 1 20Meg", 2)
    text(dx, dy + 200, "!.meas AC gain_100k FIND mag(V(OUT_100K)) AT=1k", 2)
    text(dx, dy + 240, "!.meas AC gain_1m FIND mag(V(OUT_1M)) AT=1k", 2)
    text(dx, dy + 280, "!.meas AC gain_10m FIND mag(V(OUT_10M)) AT=1k", 2)

    # Summing Bus
    text(496, 432, ";=== Passive Dual-Channel Summing Bus (VSUM = 0.5*(OUT1+OUT2)) ===", 2)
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

    wire(960, 640, 960, 896)
    wire(960, 768, 1056, 768)
    flag(1056, 768, "VSUM")
    wire(960, 896, 960, 944)
    res_v(960, 944, "Rsum_gnd", "10K")
    wire(960, 1024, 960, 1056)
    flag(960, 1056, "0")

    # Branch 1: OPA1612 #1A (80 V/V + 100 kHz LPF)
    text(1280, 16, ";--- Branch 1: OUT_100K (OPA1612 #1A, 80 V/V, 100 kHz LPF) ---", 2)
    xt1, yt1 = noninv_stage("U_B1", "OPA161x", 64, 1520, 240, "7.9K", "B1", in_flag="VSUM")
    add_lpf(xt1, yt1, "B1", "160R", "10nF", "OUT_100K")

    # Branch 2: OPA1612 #2A + #2B Cascade (10x * 8x = 80 V/V + 1 MHz LPF)
    text(1280, 640, ";--- Branch 2: OUT_1M (OPA1612 #2A+#2B Cascade, 10x * 8x = 80 V/V, 1 MHz LPF) ---", 2)
    xt2a, yt2a = noninv_stage("U_B2a", "OPA161x", 64, 1520, 864, "900R", "B2a", in_flag="VSUM")
    # Connect B2a_OUT -> B2b IN+ cleanly (step up 48px to y=848, straight into U_B2b at x=2048)
    b2b_x, b2b_y = 2112, 864
    wire(xt2a, yt2a, 1856, yt2a)
    wire(1856, yt2a, 1856, b2b_y - 16)
    wire(1856, b2b_y - 16, b2b_x - 64, b2b_y - 16)
    xt2b, yt2b = noninv_stage("U_B2b", "OPA161x", 64, b2b_x, b2b_y, "700R", "B2b")
    add_lpf(xt2b, yt2b, "B2", "160R", "1nF", "OUT_1M")

    # Branch 3: OPA1612 #1B Unity-Gain Buffer -> OPA843 (21 V/V Wideband)
    text(1280, 1264, ";--- Branch 3: OUT_10M (OPA1612 #1B Buffer -> OPA843, 21 V/V Wideband) ---", 2)
    buf_x, buf_y = 1520, 1488
    out.append(f"SYMBOL OPA161x {buf_x} {buf_y} R0")
    out.append("SYMATTR InstName U_BUF")
    # IN+ from VSUM
    wire(buf_x - 192, buf_y - 16, buf_x - 64, buf_y - 16)
    flag(buf_x - 192, buf_y - 16, "VSUM")
    # Power rails
    wire(buf_x + 64, buf_y - 32, buf_x + 112, buf_y - 32)
    flag(buf_x + 112, buf_y - 32, "7V")
    wire(buf_x + 64, buf_y, buf_x + 112, buf_y)
    flag(buf_x + 112, buf_y, "-3V")
    # Unity feedback below U_BUF (clean, zero overlap!)
    wire(buf_x + 64, buf_y + 32, buf_x + 144, buf_y + 32)
    wire(buf_x + 144, buf_y + 32, buf_x + 144, buf_y + 96)
    wire(buf_x - 112, buf_y + 96, buf_x + 144, buf_y + 96)
    wire(buf_x - 112, buf_y + 16, buf_x - 112, buf_y + 96)
    wire(buf_x - 112, buf_y + 16, buf_x - 64, buf_y + 16)
    # Connect BUF_OUT -> U_B3 IN+ cleanly (step up 48px to y=1472)
    b3_x, b3_y = 2112, 1488
    wire(buf_x + 144, buf_y + 32, 1856, buf_y + 32)
    wire(1856, buf_y + 32, 1856, b3_y - 16)
    wire(1856, b3_y - 16, b3_x - 48, b3_y - 16)
    noninv_stage("U_B3", "OPA843", 48, b3_x, b3_y, "2K", "B3", out_stub_end=b3_x + 272, out_flag="OUT_10M")

    asc_path = NVG / "New_3Branch_100k_1M_10M.asc"
    asc_text = "\n".join(out).replace("µ", "u") + "\n"
    asc_path.write_bytes(asc_text.encode("utf-16-le"))
    print(f"Wrote {asc_path} ({len(out)} lines, utf-16-le)")

    asc_ren.render_asc(
        asc_path,
        ART_DIR / "v6_asc_preview_poststage.png",
        bbox=(450, -30, 2720, 1860),
        scale=0.68,
        title="v6 New_3Branch_100k_1M_10M.asc — Post-Stage (2x OPA1612 + 1x OPA843)",
    )


if __name__ == "__main__":
    update_cir(NVG / "New_3Branch_100k_1M_10M.cir")
    update_cir(NVG / "New_3Branch_with_7V_RC_Filter.cir")
    update_cir(NVG / "New_3Branch_Noise_Breakdown.cir")
    build_v6_asc()
