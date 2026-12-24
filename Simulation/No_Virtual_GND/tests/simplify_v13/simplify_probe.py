"""Test which 'defensive' elements are actually load-bearing. Repo untouched.

Candidates for removal (each tested by deleting it and re-measuring):
  A Cin_hf2 (10nF input HF bypass, parallel to 100nF + 4.4uF film)
  C5/C6/C12/C13 (3pF drain parasitic placeholders -- do they matter?)
  R_bleed 10Meg (VIN_INT to GND -- what does it actually do?)
  C_relay 2pF (relay contact capacitance placeholder)
  Cfilt_*10n (the 10nF leg of each 22u//100n//10n decoupling triple)
  Cfilt_*100n (the 100nF leg)
  R_pre 100R (already shorted by R_run_sw 0.05R in shipped deck -- dead weight?)
  Cin1b (2nd 2.2uF film, parallel to Cin1a)
Metrics: OUT_10M/OUT_100K/OUT_1M AC (passband ref), U5+U_B3 Tian PM, noise@100k/10M,
         |Zin|@10Hz, .op rails.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # sweep_shg lives alongside
import sweep_shg as s
HERE = Path(__file__).resolve().parent
s.HERE = HERE

def build_drop(drop=(), **kw):
    kw.setdefault("shg", False); kw.setdefault("temp_c", 27.0)
    txt = s.build(**kw)
    out = []
    for l in txt.splitlines():
        if any(l.startswith(d + " ") for d in drop):
            continue
        out.append(l)
    return "\n".join(out) + "\n"

def ac(tag, drop=()):
    d,_ = s.run(tag, build_drop(drop, save=["V(OUT_100K)","V(OUT_1M)","V(OUT_10M)","V(VIN)","V(VIN_INT)","I(V2)"],
                                analysis=".ac dec 100 1 300Meg", rs=50.0))
    fs = d["frequency"]; res={}
    for nd, rf in (("OUT_100K",1e3),("OUT_1M",1e3),("OUT_10M",1e6)):
        db=[20*math.log10(max(x,1e-30)) for x in d[f"v({nd.lower()})"]]
        ref=s.interp(fs,db,rf); thr=ref-3
        fhi=fs[-1]
        for j in range(len(fs)-1):
            if fs[j]>=rf and db[j]>=thr and db[j+1]<thr:
                t=(thr-db[j])/(db[j+1]-db[j]); fhi=math.exp(math.log(fs[j])+t*(math.log(fs[j+1])-math.log(fs[j]))); break
        flo=fs[0]
        for j in range(len(fs)-1):
            if db[j]<thr<=db[j+1]:
                t=(thr-db[j])/(db[j+1]-db[j]); flo=math.exp(math.log(fs[j])+t*(math.log(fs[j+1])-math.log(fs[j]))); break
        pk=max(v for f,v in zip(fs,db) if 100e3<=f<=30e6)-ref
        res[nd]={"ref":round(ref,4),"flo":round(flo,3),"fhi_m":round(fhi/1e6,4),"pk":round(pk,4)}
    # |Zin| at 10Hz = V(VIN)/I(V2) ; V2 drives VIN through Rs
    zin = s.interp(fs, d["v(vin)"], 10.0)/max(s.interp(fs,d["i(v2)"],10.0),1e-30)
    res["zin10_k"]=round(abs(zin)/1e3,3)
    return res

def tian_pm(tag, loop, drop=()):
    import cmath
    _,rcv,drv = s.TIAN_LOOPS[loop]; rv,dr = rcv.lower(),drv.lower()
    bk=dict(v2="V2 VIN 0 0", tian_loop=loop, rs=0.0, shg=False, temp_c=27.0)
    dv,_=s.run(tag+"_V", build_drop(drop, tian="V", save=[f"V({rcv})",f"V({drv})","I(Vi)"], analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    di,_=s.run(tag+"_I", build_drop(drop, tian="I", save=[f"V({rcv})","I(Vi)"], analysis=".ac dec 80 100 300Meg", **bk), mode="complex")
    fs=dv["frequency"]; md=[];rp=[]
    for v1,i1,v2,i2 in zip(dv[f"v({rv})"],dv["i(vi)"],di[f"v({rv})"],di["i(vi)"]):
        sp=2*(v1*i2-v2*i1)+v1+i2
        t=-sp/(1+sp) if abs(1+sp)>1e-30 else complex(1e30,0)
        md.append(20*math.log10(max(abs(t),1e-30))); rp.append(math.degrees(cmath.phase(t)))
    ph=s.unwrap(rp); k1=min(range(len(fs)),key=lambda k:abs(fs[k]-1e3))
    while ph[k1]>=180: ph=[p-360 for p in ph]
    while ph[k1]<-180: ph=[p+360 for p in ph]
    for j in range(len(fs)-1):
        if fs[j]>=1e3 and md[j]>=0>md[j+1]:
            t=-md[j]/(md[j+1]-md[j]); return round(180+ph[j]+t*(ph[j+1]-ph[j]),2)
    return None

def noise_at(tag, drop=()):
    d,_=s.run(tag, build_drop(drop, rs=0.0, save=None, analysis=".noise V(OUT_10M) V2 dec 30 1 20Meg"), mode="real")
    fs=d["frequency"]
    return {f: round(s.interp(fs,d["v(inoise)"],f)*1e9,4) for f in (100e3,10e6)}

CASES = [
    ("BASE", ()),
    ("no_Cin_hf2_10n", ("Cin_hf2",)),
    ("no_Cin_hf1_100n", ("Cin_hf1",)),
    ("no_both_Cin_hf", ("Cin_hf1","Cin_hf2")),
    ("no_C5C6C12C13_3p", ("C5","C6","C12","C13")),
    ("no_R_bleed_10M", ("R_bleed",)),
    ("no_C_relay_2p", ("C_relay",)),
    ("no_R_pre_100R", ("R_pre",)),
    ("no_Cin1b_2u2", ("Cin1b",)),
    ("no_all_10n_dec", ("Cfilt_p10n","Cfilt_n10n","Cfilt_p5_10n","Cfilt_n5_10n","Cfilt_10n")),
    ("no_all_100n_dec", ("Cfilt_p100n","Cfilt_n100n","Cfilt_p5_100n","Cfilt_n5_100n","Cfilt_100n")),
    ("no_10n_and_100n_dec", ("Cfilt_p10n","Cfilt_n10n","Cfilt_p5_10n","Cfilt_n5_10n","Cfilt_10n",
                             "Cfilt_p100n","Cfilt_n100n","Cfilt_p5_100n","Cfilt_n5_100n","Cfilt_100n")),
    ("no_Cg_hf_100n", ("Cg_B1c","Cg_B2ac","Cg_B2bc","Cg_B3c")),
    ("no_Csum_hf_100n", ("Csum1c","Csum2c")),
]

def main():
    L=["# Simplification probe — which defensive elements are load-bearing? (repo untouched)","",
       "| case | OUT_10M ref dB | f_hi MHz | pkMid | OUT_100K flo | OUT_1M flo | Zin@10Hz k | U5 PM | U_B3 PM | n@100k | n@10M |",
       "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    base=None
    for lbl,drop in CASES:
        a=ac(f"a_{lbl}",drop)
        p5=tian_pm(f"t5_{lbl}","U5",drop); p3=tian_pm(f"t3_{lbl}","U_B3",drop)
        n=noise_at(f"n_{lbl}",drop)
        row=(lbl,a["OUT_10M"]["ref"],a["OUT_10M"]["fhi_m"],a["OUT_10M"]["pk"],
             a["OUT_100K"]["flo"],a["OUT_1M"]["flo"],a["zin10_k"],p5,p3,n[100e3],n[10e6])
        if base is None: base=row
        print(f"{lbl:22s} ref={row[1]:8.4f} fhi={row[2]:8.4f} pk={row[3]:+7.4f} "
              f"flo100k={row[4]:8.3f} flo1m={row[5]:8.3f} Zin={row[6]:8.3f} "
              f"PM5={row[7]} PM3={row[8]} n100k={row[9]:.4f} n10M={row[10]:.4f}", flush=True)
        L.append("| "+" | ".join(str(x) for x in row)+" |")
    out=HERE/"SIMPLIFY_RESULTS.md"; out.write_text("\n".join(L)+"\n",encoding="utf-8")
    print(f"\nwrote {out}",flush=True)

if __name__=="__main__": main()
