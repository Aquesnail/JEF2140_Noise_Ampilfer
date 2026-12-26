import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
NVG = REPO / "Simulation" / "No_Virtual_GND"
MODELS = REPO / "Simulation" / "models"
LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
STG = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch\verify_v8")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_report_charts as grc


def stage():
    if STG.exists():
        shutil.rmtree(STG)
    STG.mkdir(parents=True)
    for f in MODELS.iterdir():
        if f.is_file():
            shutil.copy2(f, STG / f.name)
    for nm in ("New_3Branch_100k_1M_10M.asc", "New_3Branch_100k_1M_10M.cir", "3V_VGND_3Branch_bias_named.txt"):
        shutil.copy2(NVG / nm, STG / nm)


def db(x):
    return 20.0 * math.log10(max(x, 1e-18))


def main():
    stage()

    # 1. Verify .asc -> .net export & AC (unterminated + 50R terminated)
    r0 = subprocess.run([LTSPICE, "-b", "-netlist", str(STG / "New_3Branch_100k_1M_10M.asc")], cwd=str(STG), capture_output=True, text=True)
    assert r0.returncode == 0, "ASC netlist export failed!"
    r1 = subprocess.run([LTSPICE, "-b", str(STG / "New_3Branch_100k_1M_10M.net")], cwd=str(STG), capture_output=True, text=True)
    log1 = (STG / "New_3Branch_100k_1M_10M.log").read_text(encoding="utf-8", errors="replace")
    print(f"=== 1a. v8 ASC->NET AC (unterminated) rc={r1.returncode} ===")
    for ln in log1.splitlines():
        if any(k in ln for k in ("gain_", "Total elapsed", "Fatal", "Error", "Failed")):
            print(" ", ln)
    assert r1.returncode == 0, "v8 ASC unterminated AC failed!"

    net_txt = (STG / "New_3Branch_100k_1M_10M.net").read_text(encoding="utf-8", errors="replace")
    # Also print D_prot netlist line to double-check BAV199 pins
    for ln in net_txt.splitlines():
        if any(k in ln for k in ("D_prot", "R_pre", "R_run_sw", "Cin1", "Rbias_ac", "R_relay", "C_relay", "R_bleed")):
            print("  NET:", ln)

    net_load = net_txt.replace(
        ".end",
        "Rscope_100k OUT_100K 0 1Meg\nCscope_100k OUT_100K 0 115pF\n"
        "Rscope_1m OUT_1M 0 1Meg\nCscope_1m OUT_1M 0 115pF\n"
        "Rload_10m OUT_10M 0 50R\n.end",
    )
    net_load = re.sub(r"(?m)^\.ac .*$", ".ac dec 60 0.01 30Meg\n.save V(OUT_100K) V(OUT_1M) V(OUT_10M)", net_load)
    p_load = STG / "v8_asc_loaded.net"
    p_load.write_text(net_load, encoding="utf-8")
    r2 = subprocess.run([LTSPICE, "-b", "-ascii", str(p_load)], cwd=str(STG), capture_output=True, text=True)
    assert r2.returncode == 0, "v8 ASC loaded AC failed!"
    d = grc.parse_raw_ascii(p_load.with_suffix(".raw"), is_complex=True)
    f = d["frequency"]
    print(f"\n=== 1b. v8 ASC->NET AC (REAL LOADS: 1M//115pF, 50R) rc={r2.returncode} ===")
    for nd in ("v(out_100k)", "v(out_1m)", "v(out_10m)"):
        ys = [db(v) for v in d[nd]]
        i10k = min(range(len(f)), key=lambda i: abs(f[i] - 1e4))
        i10m = min(range(len(f)), key=lambda i: abs(f[i] - 1e7))
        gm = ys[i10k]
        flo = next((f[i] for i in range(i10k, -1, -1) if ys[i] <= gm - 3.0), float("nan"))
        fhi = next((f[i] for i in range(i10k, len(f)) if ys[i] <= gm - 3.0), float("nan"))
        pk_hi = max(ys[i] - gm for i in range(len(f)) if 1e5 <= f[i] <= 2e7)
        print(f"  {nd:<12}: 10k={gm:5.2f}dB | BW=[{flo:.2f}Hz, {fhi/1e6:.2f}MHz] | 10M={ys[i10m]-gm:+.2f}dB | pk[100k-20M]={pk_hi:+.2f}dB")

    # 2. Noise verification on v8 .cir (Rs=0 and Rs=50)
    cir_base = (STG / "New_3Branch_100k_1M_10M.cir").read_text(encoding="utf-8")
    cir_base = re.sub(r"(?m)^\.lib \.\.\\models\\", ".lib ", cir_base)
    cir_base = re.sub(r"(?m)^\.meas AC .*$", "", cir_base)
    nfreqs = [1, 10, 100, 1e3, 100e3, 1e6, 10e6]
    nlbls = ["1", "10", "100", "1k", "100k", "1M", "10M"]

    print("\n=== 2. v8 .cir NOISE (nV/rtHz, REAL LOADS) ===")
    for rs in (0, 50):
        for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
            if rs == 50 and nd == "OUT_1M":
                continue
            t = cir_base
            if rs > 0:
                t = t.replace("R_pre VIN VIN_PRE 100R", f"Rs_ext VIN VIN_EXT {rs}\nR_pre VIN_EXT VIN_PRE 100R")
                t = t.replace("R_run_sw VIN VIN_PRE 0.05", "R_run_sw VIN_EXT VIN_PRE 0.05")
            t = re.sub(r"(?m)^\.ac .*$", f".noise V({nd}) V2 dec 20 1 20Meg", t)
            extra = (
                "Rscope_100k OUT_100K 0 1Meg\nCscope_100k OUT_100K 0 115pF\n"
                "Rscope_1m OUT_1M 0 1Meg\nCscope_1m OUT_1M 0 115pF\n"
                "Rload_10m OUT_10M 0 50R\n"
                + "\n".join(f".meas NOISE en_{l} FIND V(inoise) AT={fv}" for l, fv in zip(nlbls, nfreqs))
                + "\n.end"
            )
            t = t.replace(".end", extra)
            pc = STG / f"v8_n_{nd}_rs{rs}.cir"
            pc.write_text(t, encoding="utf-8")
            rn = subprocess.run([LTSPICE, "-b", str(pc)], cwd=str(STG), capture_output=True, text=True)
            assert rn.returncode == 0, f"noise {nd} rs={rs} failed!"
            ltxt = pc.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
            vals = []
            for l in nlbls:
                m = re.search(rf"^en_{l}\s*:\s*[^=]+=\s*([0-9eE+\-\.]+)", ltxt, re.IGNORECASE | re.MULTILINE)
                vals.append(f"{float(m.group(1))*1e9:.3f}" if m else "nan")
            print(f"  {nd:<8} (Rs={rs:2d}R): " + " | ".join(f"{l}={v}" for l, v in zip(nlbls, vals)))

    # 3. +12V Hot-Plug PRECHARGE Surge test (R_run_sw open, R_pre=100R)
    surge_cir = STG / "v8_precharge_surge.cir"
    surge_cir.write_text(
        "\n".join([
            "* v8 +12V Hot-Plug PRECHARGE Surge Verification (R_run_sw open -> R_pre=100R)",
            ".lib BAV199.lib",
            "Vsrc IN_SRC 0 PULSE(0 12 1u 1u 1u 50m 100m)",
            "Rsrc IN_SRC VIN 0.5",
            "R_pre VIN VIN_PRE 100R",
            "Cin1a VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
            "Cin1b VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
            "Cin1c VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
            "Cin1d VIN_PRE VIN_AC 2.2uF Rser=25m Lser=6nH",
            "Cin_hf1 VIN_PRE VIN_AC 100nF Rser=10m Lser=1nH",
            "Cin_hf2 VIN_PRE VIN_AC 10nF Rser=10m Lser=0.8nH",
            "Rbias_ac VIN_AC 0 1Meg",
            "R_relay VIN_AC VIN_INT 0.1",
            "C_relay VIN_INT 0 2pF",
            "R_bleed VIN_INT 0 10Meg",
            "Vprot_sens VIN_INT PROT_N 0",
            "X_Dprot 0 0 PROT_N BAV199",
            "Rgate VIN_INT GATE_EQ 5",
            "Ciss GATE_EQ 0 26pF",
            ".tran 0 10m 0 1u",
            ".save V(VIN_INT) I(Vprot_sens)",
            ".meas TRAN v_pk MAX V(VIN_INT) FROM=0 TO=10m",
            ".meas TRAN i_pk MAX abs(I(Vprot_sens)) FROM=0 TO=10m",
            ".meas TRAN v_1m FIND V(VIN_INT) AT=1m",
            ".meas TRAN v_5m FIND V(VIN_INT) AT=5m",
            ".meas TRAN v_10m FIND V(VIN_INT) AT=10m",
            ".end",
        ]) + "\n",
        encoding="utf-8",
    )
    rs_res = subprocess.run([LTSPICE, "-b", str(surge_cir)], cwd=str(STG), capture_output=True, text=True)
    assert rs_res.returncode == 0, "Precharge surge failed!"
    slog = surge_cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    print("\n=== 3. v8 +12V HOT-PLUG PRECHARGE SURGE (R_pre=100R, R_src=0.5R) ===")
    for k in ("v_pk", "i_pk", "v_1m", "v_5m", "v_10m"):
        m = re.search(rf"^{k}\s*:\s*[^=]+=\s*([0-9eE+\-\.]+)", slog, re.IGNORECASE | re.MULTILINE)
        if m:
            val = float(m.group(1))
            unit = "mA" if k == "i_pk" else "V"
            disp = val * 1e3 if k == "i_pk" else val
            print(f"  {k:<6} = {disp:.3f} {unit}")


if __name__ == "__main__":
    main()
