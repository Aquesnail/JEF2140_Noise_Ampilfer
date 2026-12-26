"""Independent review experiments on v13 netlist (does NOT modify repo files).
A) datasheet-edge corners with UNCHANGED BOM (no R39/R40 rework)
B) shared ground impedance between front-end feedback ground and OUT_10M load return
C) step overshoot observed at OUT1 vs OUT_10M
"""
import cmath, math, re, subprocess, sys, json
from pathlib import Path

REPO = Path(r"c:\Projects\JEF2140_Noise_Ampilfer\Simulation")
NVG = REPO / "No_Virtual_GND"
SRC = NVG / "New_3Branch_100k_1M_10M.cir"
BIAS = NVG / "pm6_pm5_bias_named.txt"
MODELS = REPO / "models"
LT = r"C:\Program Files\ADI\LTspice\LTspice.exe"
WD = Path(__file__).resolve().parent / "runs"
WD.mkdir(exist_ok=True)


def base_lines():
    out = []
    for l in SRC.read_text(encoding="utf-8").splitlines():
        if l.startswith(".lib "):
            nm = Path(l.split(None, 1)[1].strip().replace("\\", "/")).name
            out.append(f".lib {MODELS / nm}")
        elif l.startswith(".loadbias"):
            out.append(f".loadbias {BIAS}")
        elif l.startswith((".meas", ".ac")) or l.strip() == ".end":
            continue
        else:
            out.append(l)
    out += ["Rscope_100k OUT_100K 0 1Meg", "Cscope_100k OUT_100K 0 115pF",
            "Rscope_1m OUT_1M 0 1Meg", "Cscope_1m OUT_1M 0 115pF"]
    return out


def jfe_sub(name, beta, vto):
    return [f".SUBCKT {name} D G S VCH VCL",
            f".model D_{name} D Is=1e-12 Cjo=0.1pF Rs=190k BV=10",
            f".model N_{name} NJF (BETA={beta} BETATCE=-0.22 VTO={vto} VTOTC=0.45m LAMBDA=11.9m RD=10 RS=8 N=1 M=0.33 PB=0.705 IS=5.34f CGD=3.5p CGS=9.2p AF=1 KF=0.04e-18 FC=0.5)",
            f"J_J1 D G S N_{name}", f"D_D1 G D D_{name}",
            "X_U1 D VCH VCL ESD_OUT_JFEx140", "X_U2 G VCH VCL ESD_OUT_JFEx140", "X_U3 S VCH VCL ESD_OUT_JFEx140",
            f".ENDS {name}"]


def j309_model(name, beta, vto):
    return [f".model {name} NJF(Beta={beta} Betatce=-0.5 Rd=1 Rs=1 Lambda=14.5m Vto={vto}",
            "+ Vtotc=-2.5m Is=193.9f Isr=1.881p N=1 Nr=2 Xti=3 Alpha=7.533u",
            "+ Vk=74.1 Cgd=6.2p M=0.3622 Pb=0.5 Fc=0.5 Cgs=6.2p Kf=3.19e-18 Af=1)"]


# datasheet boxes: JFE2140 IDSS 12-23mA, VGS(off) -0.9..-1.5V ; MMBFJ309 IDSS 12-30mA, VGS(off) -1..-4V
CORNERS = {
    "NOM": {},
    "J309_LO(-1V,12mA)": {"j309": (12e-3, -1.0)},
    "J309_HI(-4V,30mA)": {"j309": (1.875e-3, -4.0)},
    "JFE_HIP(-1.5V,23mA)": {"jfe": (10.22e-3, -1.5)},
    "JFE_HIGM(-0.9V,23mA)": {"jfe": (28.4e-3, -0.9)},
    "COMBO_HIP+J309LO": {"jfe": (10.22e-3, -1.5), "j309": (12e-3, -1.0)},
    "COMBO_HIGM+J309HI": {"jfe": (28.4e-3, -0.9), "j309": (1.875e-3, -4.0)},
}


def build(corner=None, rs=50.0, v2="V2 VIN 0 AC 1", tian=False, gnd_L=None, extra=None, save=None, analysis=""):
    c = CORNERS.get(corner, {}) if corner else {}
    out = []
    for l in base_lines():
        nl = l
        if nl.startswith("V2 VIN 0"):
            nl = v2
        if rs > 0 and nl.startswith("R_lim_in VIN VIN_LIM"):
            nl = "R_lim_in VIN_SRC VIN_LIM 2.2R"
        if "jfe" in c and re.match(r"^X§U[2367]\s", nl):
            nl = re.sub(r"JFEx140\s*$", "JFE_C", nl)
        if "j309" in c and re.match(r"^JF[1-4]\s", nl):
            nl = nl.replace("MMBFJ309", "J309_C")
        if tian and nl.startswith("X§U5 "):
            t = nl.split(); assert t[-2] == "OUT1"; t[-2] = "U5_DRV"; nl = " ".join(t)
        if gnd_L is not None:
            if nl.startswith("R1 N014 0 "): nl = "R1 N014 GSH 10R"
            elif nl.startswith("R23 N028 0 "): nl = "R23 N028 GSH 10R"
            elif nl.startswith("Rload_10M OUT_10M 0 "): nl = "Rload_10M OUT_10M GSH 50R"
        out.append(nl)
    if rs > 0: out.append(f"Rs_ext VIN VIN_SRC {rs}")
    if "jfe" in c: out += jfe_sub("JFE_C", *c["jfe"])
    if "j309" in c: out += j309_model("J309_C", *c["j309"])
    if gnd_L is not None:
        out += [f"Lgsh GSH GSH1 {gnd_L}", "Rgsh GSH1 0 1m"]
    if extra: out += extra
    if save: out.append(".save " + " ".join(save))
    out += [analysis, ".end"]
    return "\n".join(out) + "\n"


def parse_raw(p, mode):
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    nv = npt = 0; names = []; i = 0
    while i < len(lines):
        s = lines[i]
        if s.startswith("No. Variables:"): nv = int(s.split(":")[1])
        elif s.startswith("No. Points:"): npt = int(s.split(":")[1])
        elif s.startswith("Variables:"):
            i += 1
            for _ in range(nv): names.append(lines[i].split()[1].lower()); i += 1
            continue
        elif s.startswith("Values:"): i += 1; break
        i += 1
    d = {n: [] for n in names}
    cplx = mode == "complex"
    for _ in range(npt):
        t0 = lines[i].split()[1]; d[names[0]].append(float(t0.split(",")[0])); i += 1
        for v in range(1, nv):
            tok = lines[i].split()[0]
            if cplx:
                a, b = tok.split(","); d[names[v]].append(complex(float(a), float(b)))
            else:
                d[names[v]].append(float(tok))
            i += 1
    return d


def run(tag, net, mode="complex"):
    cir = WD / f"{tag}.cir"; cir.write_text(net, encoding="utf-8")
    r = subprocess.run([LT, "-b", "-ascii", str(cir)], cwd=str(WD), capture_output=True, text=True, timeout=300)
    raw = cir.with_suffix(".raw"); log = cir.with_suffix(".log")
    lt = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    if not raw.exists():
        raise RuntimeError(f"{tag}: {lt[-400:]}")
    return parse_raw(raw, mode), lt


def interp(xs, ys, x):
    for j in range(len(xs) - 1):
        if xs[j] <= x <= xs[j + 1]:
            t = (math.log(x) - math.log(xs[j])) / (math.log(xs[j + 1]) - math.log(xs[j]))
            return ys[j] + t * (ys[j + 1] - ys[j])
    return ys[-1]


def ac_metrics(f, m):
    m1k = interp(f, m, 1e3); a1k = 20 * math.log10(m1k)
    e10 = 20 * math.log10(interp(f, m, 10e6)) - a1k
    pk = 20 * math.log10(max(v for x, v in zip(f, m) if 100e3 <= x <= 100e6)) - a1k
    fpk = max(((v, x) for x, v in zip(f, m) if 100e3 <= x <= 100e6))[1]
    thr = m1k / math.sqrt(2); fhi = None
    for j in range(len(f) - 1):
        if f[j] >= 1e3 and m[j] >= thr > m[j + 1]:
            t = (thr - m[j]) / (m[j + 1] - m[j]); fhi = math.exp(math.log(f[j]) + t * (math.log(f[j + 1]) - math.log(f[j]))); break
    return {"A1k_dB": round(a1k, 3), "err10M_dB": round(e10, 2), "peak_dB": round(pk, 2), "f_peak_MHz": round(fpk / 1e6, 2),
            "f_hi_MHz": round(fhi / 1e6, 2) if fhi else None}


def tian_u5(tag, corner):
    sv = ["V(OUT1)", "I(Vi)"]
    dv, _ = run(tag + "_tV", build(corner, rs=0, v2="V2 VIN 0 0", tian=True, extra=["Vi U5_DRV OUT1 AC 1", "Ii 0 OUT1 0"], save=sv, analysis=".ac dec 80 100 500Meg"))
    di, _ = run(tag + "_tI", build(corner, rs=0, v2="V2 VIN 0 0", tian=True, extra=["Vi U5_DRV OUT1 0", "Ii 0 OUT1 AC 1"], save=sv, analysis=".ac dec 80 100 500Meg"))
    f = dv["frequency"]; mag = []; ph = []
    for v1, i1, v2, i2 in zip(dv["v(out1)"], dv["i(vi)"], di["v(out1)"], di["i(vi)"]):
        s = 2 * (v1 * i2 - v2 * i1) + v1 + i2; t = -s / (1 + s)
        mag.append(20 * math.log10(abs(t))); ph.append(math.degrees(cmath.phase(t)))
    u = [ph[0]]
    for p in ph[1:]:
        d = p - u[-1]
        while d > 180: d -= 360
        while d < -180: d += 360
        u.append(u[-1] + d)
    k = min(range(len(f)), key=lambda q: abs(f[q] - 1e3))
    while u[k] >= 180: u = [p - 360 for p in u]
    while u[k] < -180: u = [p + 360 for p in u]
    for j in range(len(f) - 1):
        if f[j] >= 1e3 and mag[j] >= 0 > mag[j + 1]:
            t = -mag[j] / (mag[j + 1] - mag[j])
            return {"UGF_MHz": round(math.exp(math.log(f[j]) + t * (math.log(f[j + 1]) - math.log(f[j]))) / 1e6, 2),
                    "PM_deg": round(180 + u[j] + t * (u[j + 1] - u[j]), 2)}
    return {"UGF_MHz": None, "PM_deg": None}


def op_metrics(tag, corner):
    d, lt = run(tag + "_op", build(corner, rs=0, v2="V2 VIN 0 0", analysis=".op"), mode="real")
    g = lambda n: d[f"v({n.lower()})"][0]
    return {"Vds_U2": round(g("N011") - g("N015"), 3), "Vds_U3": round(g("N012") - g("N015"), 3),
            "Vds_JF1": round(g("VO1-") - g("N011"), 3), "Vgs_JF1": round(g("N010") - g("N011"), 3),
            "VO1-": round(g("VO1-"), 3), "OUT1_DC": round(g("OUT1"), 4)}


def main():
    res = {"corners": {}, "ground": {}, "step": {}}
    for cn in CORNERS:
        tag = re.sub(r"[^A-Za-z0-9]", "_", cn)
        r = {}
        try:
            r["op"] = op_metrics(tag, cn)
            d, _ = run(tag + "_ac", build(cn, rs=50, save=["V(OUT_10M)", "V(OUT1)"], analysis=".ac dec 80 10 300Meg"))
            r["ac_OUT10M"] = ac_metrics(d["frequency"], [abs(x) for x in d["v(out_10m)"]])
            r["ac_OUT1"] = ac_metrics(d["frequency"], [abs(x) for x in d["v(out1)"]])
            r["tian_U5"] = tian_u5(tag, cn)
        except Exception as e:
            r["error"] = str(e)[-300:]
        res["corners"][cn] = r
        print(cn, json.dumps(r, ensure_ascii=False), flush=True)
    for L in ("0.2n", "0.5n", "1n", "2n"):
        try:
            d, _ = run(f"gnd_{L}", build("NOM", rs=50, gnd_L=L, save=["V(OUT_10M)"], analysis=".ac dec 80 10 300Meg"))
            res["ground"][L] = ac_metrics(d["frequency"], [abs(x) for x in d["v(out_10m)"]])
        except Exception as e:
            res["ground"][L] = {"error": str(e)[-300:]}
        print("gnd", L, res["ground"][L], flush=True)
    # transient check for the worst ground case: 100uV step, look for growing ringing
    for L in ("1n", "2n"):
        try:
            d, _ = run(f"gstep_{L}", build("NOM", rs=50, gnd_L=L, v2="V2 VIN 0 PULSE(0 100u 100n 1n 1n 3u 6u)", save=["V(OUT_10M)"],
                                            analysis=".tran 0 3u 0 0.5n"), mode="real")
            ts, vs = d["time"], d["v(out_10m)"]
            late = [v for t, v in zip(ts, vs) if 2.5e-6 <= t <= 3e-6]
            early = [v for t, v in zip(ts, vs) if 0.3e-6 <= t <= 0.8e-6]
            res["ground"][L + "_tran"] = {"pp_early_mV": round((max(early) - min(early)) * 1e3, 3), "pp_late_mV": round((max(late) - min(late)) * 1e3, 3)}
        except Exception as e:
            res["ground"][L + "_tran"] = {"error": str(e)[-300:]}
        print("gstep", L, res["ground"][L + "_tran"], flush=True)
    # step overshoot at OUT1 vs OUT_10M (nominal)
    d, _ = run("step", build("NOM", rs=50, v2="V2 VIN 0 PULSE(0 100u 100n 1n 1n 1u 2u)", save=["V(OUT1)", "V(OUT_10M)"], analysis=".tran 0 1.2u 0 0.5n"), mode="real")
    for node in ("v(out1)", "v(out_10m)"):
        ts, vs = d["time"], d[node]
        v0 = sum(v for t, v in zip(ts, vs) if t <= 90e-9) / max(1, sum(1 for t in ts if t <= 90e-9))
        vf = [v for t, v in zip(ts, vs) if 0.9e-6 <= t <= 1.05e-6]; vf = sum(vf) / len(vf)
        dv = vf - v0
        vpk = max((v - v0) * (1 if dv > 0 else -1) for t, v in zip(ts, vs) if 100e-9 <= t <= 900e-9)
        res["step"][node] = {"OS_pct": round((vpk / abs(dv) - 1) * 100, 2)}
    print("step", res["step"], flush=True)
    (Path(__file__).resolve().parent / "review_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
