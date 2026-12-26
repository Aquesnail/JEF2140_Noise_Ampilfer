import math
import subprocess
import sys
from pathlib import Path

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
WORK = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests\mmbfj309_mismatch")
SRC = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.cir")
sys.path.insert(0, r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
import generate_report_charts as grc

lines = SRC.read_text(encoding="utf-8").splitlines()
head = []
for l in lines:
    if l.startswith("* --- Branch 1:"):
        break
    if l.startswith(".lib "):
        nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
        head.append(f".lib ..\\..\\..\\models\\{nm}")
    elif l.startswith(".loadbias "):
        nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
        head.append(f".loadbias ..\\..\\{nm}")
    else:
        head.append(l)

common_b1_b2 = [
    "XU_B1 VSUM B1_FB 7V -3V B1_AMP OPA161x",
    "Rf_B1 B1_AMP B1_FB 7.9K",
    "Rg_B1 B1_FB B1_CG 100R",
    "Cg_B1 B1_CG 0 470uF Rser=0.004 Lser=25nH",
    "Cg_B1c B1_CG 0 100nF Lser=1nH",
    "Rlp_B1 B1_AMP OUT_100K 160R",
    "Clp_B1 OUT_100K 0 10nF",
    "XU_B2a VSUM B2a_FB 7V -3V B2a_OUT OPA161x",
    "Rf_B2a B2a_OUT B2a_FB 900R",
    "Rg_B2a B2a_FB B2a_CG 100R",
    "Cg_B2a B2a_CG 0 470uF Rser=0.004 Lser=25nH",
    "Cg_B2ac B2a_CG 0 100nF Lser=1nH",
    "XU_B2b B2a_OUT B2b_FB 7V -3V B2b_OUT OPA161x",
    "Rf_B2b B2b_OUT B2b_FB 700R",
    "Rg_B2b B2b_FB B2b_CG 100R",
    "Cg_B2b B2b_CG 0 470uF Rser=0.004 Lser=25nH",
    "Cg_B2bc B2b_CG 0 100nF Lser=1nH",
    "Rlp_B2 B2b_OUT OUT_1M 160R",
    "Clp_B2 OUT_1M 0 1nF",
]

scheme_a = common_b1_b2 + [
    "XU_BUF VSUM BUF_OUT 7V -3V BUF_OUT OPA161x",
    "XU_B3 BUF_OUT B3_FB 7V -3V OUT_10M OPA843",
    "Rf_B3 OUT_10M B3_FB 2K",
    "Rg_B3 B3_FB B3_CG 100R",
    "Cg_B3 B3_CG 0 470uF Rser=0.004 Lser=25nH",
    "Cg_B3c B3_CG 0 100nF Lser=1nH",
]

scheme_c = common_b1_b2 + [
    "Csum3a OUT1 OUT1_AC3 220uF Lser=20nH",
    "Csum3ac OUT1 OUT1_AC3 100nF Lser=1nH",
    "Rsum3a OUT1_AC3 VSUM_10M 220R",
    "Csum3b OUT2 OUT2_AC3 220uF Lser=20nH",
    "Csum3bc OUT2 OUT2_AC3 100nF Lser=1nH",
    "Rsum3b OUT2_AC3 VSUM_10M 220R",
    "Rsum3_gnd VSUM_10M 0 10K",
    "XU_B3 VSUM_10M B3_FB 7V -3V OUT_10M OPA843",
    "Rf_B3 OUT_10M B3_FB 2K",
    "Rg_B3 B3_FB B3_CG 100R",
    "Cg_B3 B3_CG 0 470uF Rser=0.004 Lser=25nH",
    "Cg_B3c B3_CG 0 100nF Lser=1nH",
]


def run_scheme(tag, body):
    print(f"=== {tag} ===", flush=True)
    for node in ("OUT_100K", "OUT_1M", "OUT_10M"):
        cir = WORK / f"_tmp_{tag}_{node}.cir"
        cir.write_text("\n".join(head + body + [
            ".options solver=alt",
            ".loadbias ..\\..\\3V_VGND_JFET_FILTER_BJT.txt",
            f".noise V({node}) V2 dec 20 1 20Meg",
            ".meas NOISE n_1 FIND V(inoise) AT=1",
            ".meas NOISE n_10 FIND V(inoise) AT=10",
            ".meas NOISE n_100k FIND V(inoise) AT=100k",
            ".end",
        ]) + "\n", encoding="utf-8")
        subprocess.run([LTSPICE, "-b", str(cir)], cwd=str(WORK), capture_output=True, text=True)
        txt = cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
        vals = {}
        for k in ("n_1", "n_10", "n_100k"):
            for ln in txt.splitlines():
                if ln.startswith(k + ":"):
                    vals[k] = float(ln.split("=")[1].split()[0]) * 1e9
        print(
            f"  NOISE {node:<8}: 1Hz={vals.get('n_1', -1):.3f}  10Hz={vals.get('n_10', -1):.3f}  100kHz={vals.get('n_100k', -1):.3f} nV/rtHz",
            flush=True,
        )
        for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):
            p = cir.with_suffix(ext)
            if p.exists():
                p.unlink()

    cir = WORK / f"_tmp_{tag}_ac.cir"
    cir.write_text("\n".join(head + body + [
        ".options solver=alt",
        ".loadbias ..\\..\\3V_VGND_JFET_FILTER_BJT.txt",
        ".ac dec 60 1 40Meg",
        ".save V(OUT_10M)",
        ".end",
    ]) + "\n", encoding="utf-8")
    subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(WORK), capture_output=True, text=True)
    d = grc.parse_raw_ascii(cir.with_suffix(".raw"), is_complex=True)
    f = d["frequency"]
    ys = [20 * math.log10(max(v, 1e-18)) for v in d["v(out_10m)"]]
    i1k = min(range(len(f)), key=lambda i: abs(f[i] - 1e3))
    i10M = min(range(len(f)), key=lambda i: abs(f[i] - 10e6))
    pk = max(ys[i] for i in range(len(f)) if f[i] >= 1e3) - ys[i1k]
    fhi = next((f[i] for i in range(i1k, len(f)) if ys[i] <= ys[i1k] - 3.0), float("nan"))
    print(
        f"  AC    OUT_10M : 1k={ys[i1k]:.2f}dB  10M={ys[i10M]:.2f}dB ({ys[i10M]-ys[i1k]:+.2f})  peak={pk:+.2f}dB  f_hi={fhi/1e6:.2f}MHz",
        flush=True,
    )
    for ext in (".cir", ".raw", ".op.raw", ".log", ".db"):
        p = cir.with_suffix(ext)
        if p.exists():
            p.unlink()


if __name__ == "__main__":
    run_scheme("SchemeA_OPA1612Buf", scheme_a)
    run_scheme("SchemeC_SplitVSUM", scheme_c)
