import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests\mmbfj309_mismatch")
import run_mmbfj309_mismatch as mm


def set_vg(lines, r_lo, r_hi):
    out = []
    for l in lines:
        if l.startswith(("R39 ", "R3 ")):
            p = l.split(); p[3] = r_lo; l = " ".join(p)
        elif l.startswith(("R40 ", "R4 ")):
            p = l.split(); p[3] = r_hi; l = " ".join(p)
        out.append(l)
    return out


def eval_one(args):
    vname, rlo, rhi, cname, kw = args
    base = set_vg(mm.load_base_lines(), rlo, rhi)
    tag = f"{vname}_{cname}".replace(".", "p").replace("+", "P").replace("-", "M")
    op = mm.run_mode(tag, base, kw, "op")
    if op is None:
        msg = f"  {cname:<14} | OP FAIL"
        print(f"[{vname}]{msg}", flush=True)
        return (vname, cname, msg)
    vin = mm.run_mode(tag, base, kw, "vin")
    m3 = mm.run_mode(tag, base, kw, "m3")
    p7 = mm.run_mode(tag, base, kw, "p7")
    vds_u2 = op["vn011"] - op["vn015"]
    vds_jf1 = op["vvo1m"] - op["vn011"]
    vg = op["vn010"]
    vout1_mv = op["vout1"] * 1e3
    psrr_m = (mm.db20(vin["m_1k"]) - mm.db20(m3["m_1k"])) if (vin and m3) else float("nan")
    psrr_m1M = (mm.db20(vin["m_1M"]) - mm.db20(m3["m_1M"])) if (vin and m3) else float("nan")
    psrr_p10 = (mm.db20(vin["m_10"]) - mm.db20(p7["m_10"])) if (vin and p7) else float("nan")
    peak = (mm.db20(vin["av_max"]) - mm.db20(vin["m_1k"])) if vin else float("nan")
    msg = (
        f"  {cname:<14} | VG={vg:.2f}V | Vds_U2={vds_u2:.3f}V | Vds_JF1={vds_jf1:.3f}V "
        f"| Vout1={vout1_mv:+.1f}mV | peak={peak:+.2f}dB "
        f"| PSRR+@10={psrr_p10:.1f} | PSRR-@1k/1M={psrr_m:.1f}/{psrr_m1M:.1f}"
    )
    print(f"[{vname}]{msg}", flush=True)
    return (vname, cname, msg)


if __name__ == "__main__":
    vg_configs = [
        ("VG_1.05V", "4.02K", "5.90K"),
        ("VG_1.25V", "4.22K", "5.76K"),
        ("VG_1.50V", "4.53K", "5.49K"),
    ]
    test_cases = [
        ("00_Nom", dict()),
        ("01_Vto-1.0V", dict(dvto=-1.0)),
        ("05_Vto+1.0V", dict(dvto=+1.0)),
        ("11_Ext_hiVto", dict(dvto=+1.0, dbeta_pct=-30.0, dlam_pct=+100.0, dcap_pct=+30.0)),
        ("12_Ext_loVto", dict(dvto=-1.0, dbeta_pct=+50.0, dlam_pct=+100.0, dcap_pct=+30.0)),
    ]
    jobs = [(vn, rlo, rhi, cn, kw) for vn, rlo, rhi in vg_configs for cn, kw in test_cases]
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(eval_one, jobs))
    print("\n=== SUMMARY ===")
    for vn, rlo, rhi in vg_configs:
        print(f"\n--- {vn} (R39/R3={rlo}, R40/R4={rhi}) ---")
        for v, c, ln in rows:
            if v == vn:
                print(ln)
