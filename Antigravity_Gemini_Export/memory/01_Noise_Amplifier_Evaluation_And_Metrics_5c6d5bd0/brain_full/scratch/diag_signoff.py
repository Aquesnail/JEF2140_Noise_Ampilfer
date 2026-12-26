import sys
from pathlib import Path

sys.path.insert(0, r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests\signoff_v8")
import run_signoff_v8 as so

def diag_step():
    print("=== DIAG: OUT_10M STEP WAVEFORM ===")
    for name, llines in [
        ("50R", so.default_real_loads()),
        ("115pF", [
            "Rscope_100k OUT_100K 0 1Meg", "Cscope_100k OUT_100K 0 115pF",
            "Rscope_1m OUT_1M 0 1Meg", "Cscope_1m OUT_1M 0 115pF",
            "Rload_10m OUT_10M 0 1Meg", "Cload_10m OUT_10M 0 115pF",
        ]),
    ]:
        net = so.build_netlist(
            analysis_lines=".tran 0 2.5u 0 1n",
            options_line=".options solver=alt method=gear trtol=7",
            v2_line="V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)",
            load_lines=llines,
            save_nodes=["V(OUT_10M)", "V(OUT_10M_AMP)"],
        )
        data, err, dt = so.run_ltspice(f"diag_step_{name}", net, is_complex=False, timeout_s=60)
        if data is None:
            print(f"  {name} FAIL: {err}")
            continue
        t = data["time"]
        v = data["v(out_10m)"]
        vb = so.interp_log_or_lin(t, v, 0.45e-6, log_x=False)
        vf = so.interp_log_or_lin(t, v, 2.4e-6, log_x=False)
        dv = vf - vb
        print(f"  {name} ({dt:.2f}s, {len(t)} pts): vb={vb*1e3:.3f}mV vf={vf*1e3:.3f}mV dv={dv*1e3:.3f}mV")
        # Print samples from 0.49us to 0.90us every 20ns, plus 1.0u, 1.5u, 2.0u, 2.4u
        ts = [0.49e-6 + k*20e-9 for k in range(21)] + [1.0e-6, 1.2e-6, 1.5e-6, 2.0e-6, 2.4e-6]
        row = []
        for tk in ts:
            yk = (so.interp_log_or_lin(t, v, tk, log_x=False) - vb) / dv * 100.0
            row.append(f"{tk*1e6:.2f}u:{yk:.1f}%")
        print("    " + "  ".join(row[:11]))
        print("    " + "  ".join(row[11:]))
        # Check residual ripple in 1.5us..2.4us
        tail = [(so.interp_log_or_lin(t, v, 1.5e-6 + k*5e-9, log_x=False) - vb) * 1e3 for k in range(181)]
        print(f"    Tail [1.5..2.4us] p2p = {max(tail)-min(tail):.3f} mV ({(max(tail)-min(tail))/(dv*1e3)*100:.2f}%)")
        # Also check 0.5..1.5us extrema
        # Find local extrema
        ext = []
        w = [(ti, (vi - vb)/dv*100.0) for ti, vi in zip(t, v) if 0.50e-6 <= ti <= 2.4e-6]
        for k in range(1, len(w)-1):
            if (w[k][1] > w[k-1][1] and w[k][1] >= w[k+1][1]) or (w[k][1] < w[k-1][1] and w[k][1] <= w[k+1][1]):
                if not ext or abs(w[k][1] - ext[-1][1]) > 0.3:
                    ext.append(w[k])
        print("    Extrema (>0.3%): " + ", ".join(f"{ti*1e9:.0f}ns:{yi:.1f}%" for ti, yi in ext[:12]))

def diag_ol_long():
    print("\n=== DIAG: 1V OVERLOAD LONG RECOVERY (0..50s) ===")
    for name, amp in [("pos", "1"), ("neg", "-1")]:
        net = so.build_netlist(
            analysis_lines=".tran 0 50s 0 50m",
            options_line=".options solver=alt method=gear trtol=7",
            v2_line=f"V2 VIN 0 PULSE(0 {amp} 2ms 10u 10u 2ms 100)",
            save_nodes=["V(VIN_INT)", "V(OUT1)", "V(VSUM)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)"],
        )
        data, err, dt = so.run_ltspice(f"diag_ol_{name}", net, is_complex=False, timeout_s=60)
        if data is None:
            print(f"  {name} FAIL: {err}")
            continue
        t = data["time"]
        print(f"  {name} ({dt:.2f}s, {len(t)} pts):")
        for nd in ["vin_int", "out1", "vsum", "out_100k", "out_1m", "out_10m"]:
            v = data[f"v({nd})"]
            r = so.analyze_recovery(t, v)
            vals = [f"{tk:.0f}s:{so.interp_log_or_lin(t, v, tk, log_x=False):+.3f}V" for tk in [1, 5, 10, 15, 20, 30, 40, 50]]
            print(f"    {nd.upper():8s}: desat={r['t_desat_ms']}ms 100mV={r['t_100mv_ms']} 10mV={r['t_10mv_ms']} rev={r['tail_sign_changes']} reb={r['tail_max_rebound_mv']:.2f}mV")
            print(f"              {' '.join(vals)}")

if __name__ == "__main__":
    diag_step()
    diag_ol_long()
    so.cleanup_tmp()
