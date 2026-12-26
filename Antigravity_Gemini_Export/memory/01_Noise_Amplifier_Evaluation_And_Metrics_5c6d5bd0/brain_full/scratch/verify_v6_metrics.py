import math
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
import generate_report_charts as grc

stg = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch\verify_v6")
nvg = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND")
lt = r"C:\Program Files\ADI\LTspice\LTspice.exe"


def prep_cir(name, *, ac_mode=None, noise_node=None):
    t = (nvg / name).read_text(encoding="utf-8")
    t = re.sub(r"(?m)^\.lib \.\.\\models\\", ".lib ", t)
    t = re.sub(r"(?m)^\.meas AC .*$", "", t)
    if ac_mode == "vin":
        t = re.sub(r"(?m)^\.ac .*$", ".ac dec 60 1 40Meg\n.save V(OUT_100K) V(OUT_1M) V(OUT_10M)", t)
    elif ac_mode == "p7":
        t = re.sub(r"(?m)^V2 VIN 0 .*$", "V2 VIN 0 DC 0", t)
        t = re.sub(r"(?m)^V3 7V 0 .*$", "V3 7V 0 DC 7 AC 1", t)
        t = re.sub(r"(?m)^\.ac .*$", ".ac dec 40 1 20Meg\n.save V(OUT_10M)", t)
    elif ac_mode == "m3":
        t = re.sub(r"(?m)^V2 VIN 0 .*$", "V2 VIN 0 DC 0", t)
        t = re.sub(r"(?m)^V4 -3V 0 .*$", "V4 -3V 0 DC -3 AC 1", t)
        t = re.sub(r"(?m)^\.ac .*$", ".ac dec 40 1 20Meg\n.save V(OUT_10M)", t)
    elif noise_node:
        t = re.sub(r"(?m)^\.(ac|noise) .*$", f".noise V({noise_node}) V2 dec 20 1 20Meg", t)
        t = t.replace(".end", "\n".join([
            ".meas NOISE n_1 FIND V(inoise) AT=1",
            ".meas NOISE n_10 FIND V(inoise) AT=10",
            ".meas NOISE n_100 FIND V(inoise) AT=100",
            ".meas NOISE n_1k FIND V(inoise) AT=1k",
            ".meas NOISE n_10k FIND V(inoise) AT=10k",
            ".meas NOISE n_100k FIND V(inoise) AT=100k",
            ".meas NOISE n_1m FIND V(inoise) AT=1Meg",
            ".meas NOISE n_3m FIND V(inoise) AT=3Meg",
            ".meas NOISE n_10m FIND V(inoise) AT=10Meg",
            ".end",
        ]))
    return t


def run_ac(tag, text):
    p = stg / f"_v6_{tag}.cir"
    p.write_text(text, encoding="utf-8")
    r = subprocess.run([lt, "-b", "-ascii", str(p)], cwd=str(stg), capture_output=True, text=True)
    assert r.returncode == 0, f"{tag} failed rc={r.returncode}!"
    return grc.parse_raw_ascii(p.with_suffix(".raw"), is_complex=True)


def db(x):
    return 20.0 * math.log10(max(x, 1e-18))


def main():
    d_vin = run_ac("vin", prep_cir("New_3Branch_100k_1M_10M.cir", ac_mode="vin"))
    f = d_vin["frequency"]
    print("=== v6 .cir AC ===")
    for nd in ("v(out_100k)", "v(out_1m)", "v(out_10m)"):
        ys = [db(v) for v in d_vin[nd]]
        i1k = min(range(len(f)), key=lambda i: abs(f[i] - 1e3))
        i10M = min(range(len(f)), key=lambda i: abs(f[i] - 10e6))
        g1k = ys[i1k]
        pk = max(ys[i] for i in range(len(f)) if f[i] >= 1e3) - g1k
        flo = next((f[i] for i in range(i1k, -1, -1) if ys[i] <= g1k - 3.0), float("nan"))
        fhi = next((f[i] for i in range(i1k, len(f)) if ys[i] <= g1k - 3.0), float("nan"))
        print(f"  {nd:<12}: 1k={g1k:.2f}dB | BW=[{flo:.1f}Hz, {fhi/1e6:.2f}MHz] | 10M={ys[i10M]:.2f}dB | peak={pk:+.2f}dB")

    print("\n=== v6 .cir NOISE (nV/rtHz) ===")
    for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
        p = stg / f"_v6_n_{nd}.cir"
        p.write_text(prep_cir("New_3Branch_Noise_Breakdown.cir", noise_node=nd), encoding="utf-8")
        r = subprocess.run([lt, "-b", str(p)], cwd=str(stg), capture_output=True, text=True)
        assert r.returncode == 0, f"noise {nd} failed!"
        log = p.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
        vs = {}
        for k in ("n_1", "n_10", "n_100", "n_1k", "n_10k", "n_100k", "n_1m", "n_3m", "n_10m"):
            for ln in log.splitlines():
                if ln.startswith(k + ":"):
                    vs[k] = float(ln.split("=")[1].split()[0]) * 1e9
        print(
            f"  {nd:<8}: 1Hz={vs['n_1']:.3f} | 10Hz={vs['n_10']:.3f} | 100Hz={vs['n_100']:.3f} "
            f"| 1k={vs['n_1k']:.3f} | 10k={vs['n_10k']:.3f} | 100k={vs['n_100k']:.3f} "
            f"| 1M={vs['n_1m']:.3f} | 3M={vs['n_3m']:.3f} | 10M={vs['n_10m']:.3f}"
        )

    ftgts = [10, 100, 1e3, 1e4, 1e5, 1e6, 3e6, 1e7]
    d_p7 = run_ac("p7", prep_cir("New_3Branch_100k_1M_10M.cir", ac_mode="p7"))
    d_m3 = run_ac("m3", prep_cir("New_3Branch_100k_1M_10M.cir", ac_mode="m3"))
    d_p7rc = run_ac("p7rc", prep_cir("New_3Branch_with_7V_RC_Filter.cir", ac_mode="p7"))

    def psrr_at(dv, dp):
        fv = dv["frequency"]
        fp = dp["frequency"]
        res = []
        for ft in ftgts:
            iv = min(range(len(fv)), key=lambda i: abs(math.log10(fv[i]) - math.log10(ft)))
            ip = min(range(len(fp)), key=lambda i: abs(math.log10(fp[i]) - math.log10(ft)))
            res.append(f"{db(dv['v(out_10m)'][iv]) - db(dp['v(out_10m)'][ip]):.1f}")
        return " / ".join(res)

    print("\n=== v6 .cir PSRR (OUT_10M) [10 / 100 / 1k / 10k / 100k / 1M / 3M / 10M] ===")
    print("  +7V Nom      :", psrr_at(d_vin, d_p7))
    print("  +7V 22R RC   :", psrr_at(d_vin, d_p7rc))
    print("  -3V Nom      :", psrr_at(d_vin, d_m3))


if __name__ == "__main__":
    main()
