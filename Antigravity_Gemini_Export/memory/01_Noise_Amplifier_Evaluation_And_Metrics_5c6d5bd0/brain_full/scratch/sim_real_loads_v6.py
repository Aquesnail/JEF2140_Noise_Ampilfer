import math
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
import generate_report_charts as grc

LTSPICE = r"C:\Program Files\ADI\LTspice\LTspice.exe"
NVG = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND")
SRC = NVG / "New_3Branch_100k_1M_10M.cir"
STG = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch\v6_loads")
STG.mkdir(parents=True, exist_ok=True)
MODELS = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\models")

# Stage shared models & bias once in scratch
import shutil
for nm in ("BCM847.lib", "jfex140.lib", "OPA161x.LIB", "OPA843_LT2410.lib"):
    shutil.copy2(MODELS / nm, STG / nm)
shutil.copy2(NVG / "3V_VGND_3Branch_bias_named.txt", STG / "3V_VGND_3Branch_bias_named.txt")


def base_v6_text():
    t = SRC.read_text(encoding="utf-8")
    t = re.sub(r"(?m)^\.lib \.\.\\models\\", ".lib ", t)
    t = re.sub(r"(?m)^\.meas AC .*$", "", t)
    return t


def add_loads(t, *, c_cable_100k="15pF", c_cable_1m="15pF", r_load_10m="50R", include_rser50=True, ac_coupling_10m=False, clp_b2="1nF", c_unterm_10m=None):
    # Modify Clp_B2 if compensating cable cap
    t = re.sub(r"(?m)^Clp_B2 OUT_1M 0 .*$", f"Clp_B2 OUT_1M 0 {clp_b2}", t)
    # Rename U_B3 output to OUT_10M_AMP if inserting 50R series resistor
    extra = [
        f"Rscope_100k OUT_100K 0 1Meg",
        f"Cscope_100k OUT_100K 0 {c_cable_100k}",
        f"Rscope_1m OUT_1M 0 1Meg",
        f"Cscope_1m OUT_1M 0 {c_cable_1m}",
    ]
    if include_rser50:
        t = t.replace("X§U_B3 BUF_OUT B3_FB 7V -3V OUT_10M OPA843", "X§U_B3 BUF_OUT B3_FB 7V -3V OUT_10M_AMP OPA843")
        t = t.replace("Rf_B3 OUT_10M B3_FB 2K", "Rf_B3 OUT_10M_AMP B3_FB 2K")
        if ac_coupling_10m:
            extra.append("Cac_10m OUT_10M_AMP OUT_10M_AC 100uF Rser=0.05 Lser=2nH")
            extra.append("Rser_10m OUT_10M_AC OUT_10M 50R")
        else:
            extra.append("Rser_10m OUT_10M_AMP OUT_10M 50R")
    if r_load_10m:
        extra.append(f"Rload_10m OUT_10M 0 {r_load_10m}")
    if c_unterm_10m:
        extra.append(f"Ccable_10m OUT_10M 0 {c_unterm_10m}")
    t = t.replace(".end", "\n".join(extra) + "\n.end")
    return t


def run_ac_stats(tag, load_kw):
    t = add_loads(base_v6_text(), **load_kw)
    t = re.sub(r"(?m)^\.ac .*$", ".ac dec 60 1 40Meg\n.save V(OUT_100K) V(OUT_1M) V(OUT_10M)", t)
    cir = STG / f"{tag}_ac.cir"
    cir.write_text(t, encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(STG), capture_output=True, text=True)
    assert r.returncode == 0, f"{tag} AC failed rc={r.returncode}"
    d = grc.parse_raw_ascii(cir.with_suffix(".raw"), is_complex=True)
    f = d["frequency"]
    def db(x): return 20 * math.log10(max(x, 1e-18))
    print(f"\n=== AC: {tag} ===")
    for nd in ("v(out_100k)", "v(out_1m)", "v(out_10m)"):
        ys = [db(v) for v in d[nd]]
        i1k = min(range(len(f)), key=lambda i: abs(f[i] - 1e3))
        i10M = min(range(len(f)), key=lambda i: abs(f[i] - 10e6))
        g1k = ys[i1k]
        pk = max(ys[i] for i in range(len(f)) if f[i] >= 1e3) - g1k
        flo = next((f[i] for i in range(i1k, -1, -1) if ys[i] <= g1k - 3.0), float("nan"))
        fhi = next((f[i] for i in range(i1k, len(f)) if ys[i] <= g1k - 3.0), float("nan"))
        print(f"  {nd:<12}: 1k={g1k:5.2f}dB | BW=[{flo:.1f}Hz, {fhi/1e6:.2f}MHz] | 10M={ys[i10M]:5.2f}dB ({ys[i10M]-g1k:+.2f}) | peak={pk:+.2f}dB")


def run_op_dc(tag, load_kw):
    t = add_loads(base_v6_text(), **load_kw)
    t = re.sub(r"(?m)^\.ac .*$", ".op", t)
    cir = STG / f"{tag}_op.cir"
    cir.write_text(t, encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", "-ascii", str(cir)], cwd=str(STG), capture_output=True, text=True)
    assert r.returncode == 0, f"{tag} OP failed"
    lines = cir.with_suffix(".raw").read_text(encoding="utf-8", errors="replace").splitlines()
    names = []
    i = 0; nvars = 0
    while i < len(lines):
        if lines[i].startswith("No. Variables:"): nvars = int(lines[i].split(":", 1)[1].strip())
        elif lines[i].startswith("Variables:"):
            i += 1
            for _ in range(nvars): names.append(lines[i].strip().split()[1].lower()); i += 1
            continue
        elif lines[i].startswith("Values:"): i += 1; break
        i += 1
    vals = {nm: float(lines[i + k].strip().split()[1 if k == 0 else 0]) for k, nm in enumerate(names)}
    v_amp = vals.get("v(out_10m_amp)", float("nan"))
    v_out = vals.get("v(out_10m)", float("nan"))
    i_load = vals.get("i(rload_10m)", vals.get("i(rser_10m)", float("nan")))
    p_mw = abs(v_amp * i_load) * 1e3
    print(f"  DC [{tag}]: V(OUT_10M_AMP)={v_amp:+.4f}V | V(OUT_10M)={v_out:+.4f}V | I_out={i_load*1e3:+.3f}mA | P_load={p_mw:.3f}mW | V(OUT_100K)={vals.get('v(out_100k)',0):+.4f}V | V(OUT_1M)={vals.get('v(out_1m)',0):+.4f}V")


def run_noise(tag, load_kw):
    print(f"\n=== NOISE: {tag} (nV/rtHz RTI & dBm/Hz into 50R) ===")
    for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
        t = add_loads(base_v6_text(), **load_kw)
        t = re.sub(r"(?m)^\.ac .*$", f".noise V({nd}) V2 dec 20 1 20Meg", t)
        t = t.replace(".end", "\n".join([
            ".meas NOISE en_1 FIND V(inoise) AT=1",
            ".meas NOISE en_10 FIND V(inoise) AT=10",
            ".meas NOISE en_100k FIND V(inoise) AT=100k",
            ".meas NOISE en_1m FIND V(inoise) AT=1Meg",
            ".meas NOISE en_10m FIND V(inoise) AT=10Meg",
            ".meas NOISE eo_100k FIND V(onoise) AT=100k",
            ".meas NOISE eo_1m FIND V(onoise) AT=1Meg",
            ".meas NOISE eo_10m FIND V(onoise) AT=10Meg",
            ".end",
        ]))
        cir = STG / f"{tag}_n_{nd}.cir"
        cir.write_text(t, encoding="utf-8")
        r = subprocess.run([LTSPICE, "-b", str(cir)], cwd=str(STG), capture_output=True, text=True)
        assert r.returncode == 0
        log = cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
        vs = {}
        for k in ("en_1", "en_10", "en_100k", "en_1m", "en_10m", "eo_100k", "eo_1m", "eo_10m"):
            for ln in log.splitlines():
                if ln.startswith(k + ":"):
                    vs[k] = float(ln.split("=")[1].split()[0])
        eo_ref = vs["eo_10m"] if nd == "OUT_10M" else (vs["eo_1m"] if nd == "OUT_1M" else vs["eo_100k"])
        extra = ""
        if nd == "OUT_10M":
            dbm_hz = 10 * math.log10(((eo_ref ** 2) / 50.0) * 1000.0)
            extra = f" | out@10M={eo_ref*1e9:.1f} nV/rtHz ({dbm_hz:.1f} dBm/Hz)"
        else:
            extra = f" | out={eo_ref*1e9:.1f} nV/rtHz"
        print(f"  {nd:<8}: 1Hz={vs['en_1']*1e9:.3f} | 10Hz={vs['en_10']*1e9:.3f} | 100k={vs['en_100k']*1e9:.3f} | 1M={vs['en_1m']*1e9:.3f} | 10M={vs['en_10m']*1e9:.3f}{extra}")


def run_step(tag, load_kw):
    # Small-signal 100 uV step at t=1us, inspect overshoot & settling on all 3 outputs
    t = add_loads(base_v6_text(), **load_kw)
    t = re.sub(r"(?m)^V2 VIN 0 .*$", "V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)", t)
    t = re.sub(r"(?m)^\.ac .*$", ".tran 0 2.5u 0 1n\n.save V(OUT_100K) V(OUT_1M) V(OUT_10M)", t)
    t = t.replace(".end", "\n".join([
        ".meas TRAN v10m_fin FIND V(OUT_10M) AT=2.4u",
        ".meas TRAN v10m_pk MAX V(OUT_10M) FROM=0.5u TO=2.4u",
        ".meas TRAN v1m_fin FIND V(OUT_1M) AT=2.4u",
        ".meas TRAN v1m_pk MAX V(OUT_1M) FROM=0.5u TO=2.4u",
        ".meas TRAN v100k_pk MAX V(OUT_100K) FROM=0.5u TO=2.4u",
        ".end",
    ]))
    cir = STG / f"{tag}_step.cir"
    cir.write_text(t, encoding="utf-8")
    r = subprocess.run([LTSPICE, "-b", str(cir)], cwd=str(STG), capture_output=True, text=True)
    assert r.returncode == 0, f"step {tag} failed"
    log = cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    vs = {}
    for k in ("v10m_fin", "v10m_pk", "v1m_fin", "v1m_pk", "v100k_pk"):
        for ln in log.splitlines():
            if ln.startswith(k + ":"):
                vs[k] = float(ln.split("=")[1].split()[0])
    os10 = (vs["v10m_pk"] / vs["v10m_fin"] - 1) * 100 if vs.get("v10m_fin", 0) > 1e-6 else float("nan")
    os1 = (vs["v1m_pk"] / vs["v1m_fin"] - 1) * 100 if vs.get("v1m_fin", 0) > 1e-6 else float("nan")
    print(f"\n=== STEP (100uV input, 1ns rise): {tag} ===")
    print(f"  OUT_10M : final={vs['v10m_fin']*1e3:.2f}mV | peak={vs['v10m_pk']*1e3:.2f}mV | overshoot={os10:+.1f}%")
    print(f"  OUT_1M  : final={vs['v1m_fin']*1e3:.2f}mV | peak={vs['v1m_pk']*1e3:.2f}mV | overshoot={os1:+.1f}%")


if __name__ == "__main__":
    # 1. Direct scope 15pF + 50R series -> 50R SA load (DC-coupled vs AC-coupled)
    run_ac_stats("direct_15p_50R", dict(c_cable_100k="15pF", c_cable_1m="15pF", r_load_10m="50R", include_rser50=True))
    # 2. 1m coax (100pF + 15pF = 115pF) on 100k/1M + 50R->50R on 10M
    run_ac_stats("coax_115p_50R", dict(c_cable_100k="115pF", c_cable_1m="115pF", r_load_10m="50R", include_rser50=True))
    # 3. 1m coax (115pF) compensated Clp_B2=880pF (or 820pF)
    run_ac_stats("coax_115p_comp820p", dict(c_cable_100k="115pF", c_cable_1m="115pF", clp_b2="820pF", r_load_10m="50R", include_rser50=True))
    # 4. Accidentally plugging 10M (50R series) into 1Meg//115pF scope!
    run_ac_stats("unterm_10m_115p", dict(c_cable_100k="15pF", c_cable_1m="15pF", r_load_10m="1Meg", include_rser50=True, c_unterm_10m="115pF"))
    # 5. DC offset & load current into 50R (DC-coupled vs AC-coupled 100uF)
    print("\n=== DC OFFSET & 50-OHM LOAD CURRENT ===")
    run_op_dc("DC_coupled_50R", dict(r_load_10m="50R", include_rser50=True, ac_coupling_10m=False))
    run_op_dc("AC_coupled_100uF_50R", dict(r_load_10m="50R", include_rser50=True, ac_coupling_10m=True))
    # 6. Noise with real loads
    run_noise("coax_115p_50R", dict(c_cable_100k="115pF", c_cable_1m="115pF", r_load_10m="50R", include_rser50=True))
    # 7. Step response with real loads (115pF scope on 100k/1M, 50R+50R on 10M)
    run_step("coax_115p_50R", dict(c_cable_100k="115pF", c_cable_1m="115pF", r_load_10m="50R", include_rser50=True))
    run_step("unterm_10m_115p", dict(c_cable_100k="15pF", c_cable_1m="15pF", r_load_10m="1Meg", include_rser50=True, c_unterm_10m="115pF"))
