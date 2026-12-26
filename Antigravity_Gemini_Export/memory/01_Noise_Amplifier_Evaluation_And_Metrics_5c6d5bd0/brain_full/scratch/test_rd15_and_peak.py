import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests\mmbfj309_mismatch")
import run_mmbfj309_mismatch as mm

LTSPICE = mm.LTSPICE


def set_rd_vg(lines, rd_val, r_lo, r_hi):
    out = []
    for l in lines:
        if l.startswith(("R6 ", "R7 ", "R14 ", "R17 ")):
            p = l.split(); p[3] = rd_val; l = " ".join(p)
        elif l.startswith(("R39 ", "R3 ")):
            p = l.split(); p[3] = r_lo; l = " ".join(p)
        elif l.startswith(("R40 ", "R4 ")):
            p = l.split(); p[3] = r_hi; l = " ".join(p)
        out.append(l)
    return out


def eval_one(args):
    label, rd, rlo, rhi, cname, kw = args
    base = set_rd_vg(mm.load_base_lines(), rd, rlo, rhi)
    tag = f"{label}_{cname}".replace(".", "p").replace("+", "P").replace("-", "M")
    op = mm.run_mode(tag, base, kw, "op")
    if op is None:
        msg = f"  {cname:<14} | OP FAIL"
        print(f"[{label}]{msg}", flush=True)
        return (label, cname, msg)
    vin = mm.run_mode(tag, base, kw, "vin")
    m3 = mm.run_mode(tag, base, kw, "m3")
    p7 = mm.run_mode(tag, base, kw, "p7")
    ns = mm.run_mode(tag, base, kw, "noise") if cname == "00_Nom" else None
    vds_u2 = op["vn011"] - op["vn015"]
    vds_jf1 = op["vvo1m"] - op["vn011"]
    vg = op["vn010"]
    vvo1m = op["vvo1m"]
    vout1_mv = op["vout1"] * 1e3
    psrr_m = (mm.db20(vin["m_1k"]) - mm.db20(m3["m_1k"])) if (vin and m3) else float("nan")
    psrr_m1M = (mm.db20(vin["m_1M"]) - mm.db20(m3["m_1M"])) if (vin and m3) else float("nan")
    psrr_p10 = (mm.db20(vin["m_10"]) - mm.db20(p7["m_10"])) if (vin and p7) else float("nan")
    peak = (mm.db20(vin["av_max"]) - mm.db20(vin["m_1k"])) if vin else float("nan")
    ns_str = f" | en@100k={ns['en_100k']*1e9:.4f}" if ns else ""
    msg = (
        f"  {cname:<14} | VG={vg:.2f}V | VO1-={vvo1m:.2f}V | Vds_U2={vds_u2:.3f}V | Vds_JF1={vds_jf1:.3f}V "
        f"| Vout1={vout1_mv:+.1f}mV | peak={peak:+.2f}dB "
        f"| PSRR+@10={psrr_p10:.1f} | PSRR-@1k/1M={psrr_m:.1f}/{psrr_m1M:.1f}{ns_str}"
    )
    print(f"[{label}]{msg}", flush=True)
    return (label, cname, msg)


def diagnose_peaking():
    print("\n=== PEAKING DIAGNOSIS (VG=1.05V, Rd=1.8K, 01_Vto-1.0V vs 00_Nom) ===", flush=True)
    for cname, kw in [("00_Nom", dict()), ("01_Vto-1.0V", dict(dvto=-1.0))]:
        base = set_rd_vg(mm.load_base_lines(), "1.8K", "4.02K", "5.90K")
        lines = mm.make_netlist(base, mode="vin", **kw)
        # Replace end block with detailed peaking frequency & VO1+/VO1-/N011 measurements
        out = []
        for l in lines:
            if l.startswith(".meas AC "):
                continue
            if l.startswith(".end"):
                out.extend([
                    ".meas AC m_1k FIND mag(V(OUT_10M)) AT=1k",
                    ".meas AC pk_val MAX mag(V(OUT_10M)) FROM=100k TO=30Meg",
                    ".meas AC pk_f FIND freq WHEN mag(V(OUT_10M))=pk_val",
                    ".meas AC out1_pk MAX mag(V(OUT1)) FROM=100k TO=30Meg",
                    ".meas AC out1_1k FIND mag(V(OUT1)) AT=1k",
                    ".meas AC out1_pkf FIND freq WHEN mag(V(OUT1))=out1_pk",
                    ".meas AC vo1m_1k FIND mag(V(VO1-)) AT=1k",
                    ".meas AC vo1p_1k FIND mag(V(VO1+)) AT=1k",
                    ".meas AC vo1m_10m FIND mag(V(VO1-)) AT=10Meg",
                    ".meas AC vo1p_10m FIND mag(V(VO1+)) AT=10Meg",
                    ".meas AC vo1m_ph10m FIND ph(V(VO1-)) AT=10Meg",
                    ".meas AC vo1p_ph10m FIND ph(V(VO1+)) AT=10Meg",
                    ".meas AC n011_1k FIND mag(V(N011)) AT=1k",
                    ".meas AC n011_10m FIND mag(V(N011)) AT=10Meg",
                    ".meas AC n012_1k FIND mag(V(N012)) AT=1k",
                    ".meas AC n012_10m FIND mag(V(N012)) AT=10Meg",
                    ".end",
                ])
            else:
                out.append(l)
        cir = mm.THIS_DIR / f"_tmp_diag_{cname}.cir"
        cir.write_text("\n".join(out) + "\n", encoding="utf-8")
        subprocess.run([LTSPICE, "-b", str(cir)], cwd=str(mm.THIS_DIR), capture_output=True, text=True)
        ltxt = cir.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
        print(f"--- {cname} ---")
        for ln in ltxt.splitlines():
            if any(ln.startswith(k) for k in ("m_1k", "pk_", "out1_", "vo1", "n01")):
                print(" ", ln)
        mm.cleanup(cir)


if __name__ == "__main__":
    configs = [
        ("Rd1k5_VG0p88V", "1.5K", "3.92K", "6.19K"),
        ("Rd1k5_VG1p05V", "1.5K", "4.02K", "5.90K"),
    ]
    test_cases = [
        ("00_Nom", dict()),
        ("01_Vto-1.0V", dict(dvto=-1.0)),
        ("05_Vto+1.0V", dict(dvto=+1.0)),
        ("11_Ext_hiVto", dict(dvto=+1.0, dbeta_pct=-30.0, dlam_pct=+100.0, dcap_pct=+30.0)),
        ("12_Ext_loVto", dict(dvto=-1.0, dbeta_pct=+50.0, dlam_pct=+100.0, dcap_pct=+30.0)),
    ]
    jobs = [(lb, rd, rlo, rhi, cn, kw) for lb, rd, rlo, rhi in configs for cn, kw in test_cases]
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(eval_one, jobs))

    diagnose_peaking()

    print("\n=== SUMMARY ===")
    for lb, rd, rlo, rhi in configs:
        print(f"\n--- {lb} (Rd={rd}, R39/R3={rlo}, R40/R4={rhi}) ---")
        for l, c, ln in rows:
            if l == lb:
                print(ln)
