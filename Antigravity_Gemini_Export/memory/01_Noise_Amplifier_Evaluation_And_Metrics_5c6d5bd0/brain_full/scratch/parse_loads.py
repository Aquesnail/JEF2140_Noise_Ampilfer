import math
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
import generate_report_charts as grc

stg = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch\v6_loads")


def db(x):
    return 20 * math.log10(max(x, 1e-18))


for tag in ("direct_15p_50R", "coax_115p_50R", "coax_115p_comp820p", "unterm_10m_115p"):
    raw = stg / f"{tag}_ac.raw"
    if not raw.exists():
        print(f"MISSING {raw.name}")
        continue
    d = grc.parse_raw_ascii(raw, is_complex=True)
    f = d["frequency"]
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

print("\n=== DC OFFSET & 50-OHM LOAD CURRENT ===")
for tag in ("DC_coupled_50R", "AC_coupled_100uF_50R"):
    raw = stg / f"{tag}_op.raw"
    if not raw.exists():
        continue
    lines = raw.read_text(encoding="utf-8", errors="replace").splitlines()
    names = []
    i = 0
    nvars = 0
    while i < len(lines):
        if lines[i].startswith("No. Variables:"):
            nvars = int(lines[i].split(":", 1)[1].strip())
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
    vals = {nm: float(lines[i + k].strip().split()[1 if k == 0 else 0]) for k, nm in enumerate(names)}
    v_amp = vals.get("v(out_10m_amp)", float("nan"))
    v_out = vals.get("v(out_10m)", float("nan"))
    i_load = vals.get("i(rload_10m)", float("nan"))
    print(
        f"  {tag:<22}: V(AMP)={v_amp:+.4f}V | V(OUT_10M)={v_out:+.4f}V "
        f"| I_load={i_load*1e3:+.3f}mA | P_50={i_load*i_load*50*1e3:.3f}mW "
        f"| V(100K)={vals.get('v(out_100k)', 0):+.3f}V | V(1M)={vals.get('v(out_1m)', 0):+.3f}V"
    )

print("\n=== NOISE (coax_115p_50R) ===")
for nd in ("OUT_100K", "OUT_1M", "OUT_10M"):
    lp = stg / f"coax_115p_50R_n_{nd}.log"
    if not lp.exists():
        continue
    log = lp.read_text(encoding="utf-8", errors="replace")
    vs = {}
    for k in ("en_1", "en_10", "en_100k", "en_1m", "en_10m", "eo_100k", "eo_1m", "eo_10m"):
        for ln in log.splitlines():
            if ln.startswith(k + ":"):
                vs[k] = float(ln.split("=")[1].split()[0])
    eo = vs["eo_10m"] if nd == "OUT_10M" else (vs["eo_1m"] if nd == "OUT_1M" else vs["eo_100k"])
    extra = f" | out={eo*1e9:.1f} nV/rtHz"
    if nd == "OUT_10M":
        extra += f" ({10*math.log10(((eo**2)/50)*1000):.1f} dBm/Hz)"
    print(
        f"  {nd:<8}: 1Hz={vs['en_1']*1e9:.3f} | 10Hz={vs['en_10']*1e9:.3f} "
        f"| 100k={vs['en_100k']*1e9:.3f} | 1M={vs['en_1m']*1e9:.3f} | 10M={vs['en_10m']*1e9:.3f}{extra}"
    )

print("\n=== STEP RESPONSE LOGS ===")
for tag in ("coax_115p_50R", "unterm_10m_115p"):
    lp = stg / f"{tag}_step.log"
    if lp.exists():
        print(f"--- {tag} ---")
        for ln in lp.read_text(encoding="utf-8", errors="replace").splitlines():
            if any(k in ln for k in ("v10m_", "v1m_", "v100k_", "Elapsed", "Failed", "Error", "elapsed")):
                print(" ", ln)
