import sys
sys.path.insert(0, r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests\signoff_v8")
import run_signoff_v8 as so

def check_3mhz():
    print("=== CHECK 3.1 MHz RIPPLE IN STEP_50R ===")
    for label, opt in [
        ("trap_t1", ".options solver=alt method=trap trtol=1"),
        ("gear_t1", ".options solver=alt method=gear trtol=1"),
        ("gear_t7_rel1e4", ".options solver=alt method=gear trtol=7 reltol=1e-4"),
    ]:
        net = so.build_netlist(
            analysis_lines=".tran 0 2.5u 0 1n",
            options_line=opt,
            v2_line="V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)",
            save_nodes=["V(OUT1)", "V(VSUM)", "V(BUF_OUT)", "V(OUT_10M_AMP)", "V(OUT_10M)"],
        )
        data, err, dt = so.run_ltspice(f"chk_{label}", net, is_complex=False, timeout_s=60)
        if data is None:
            print(f"  {label}: FAIL {err[:120]}")
            continue
        t = data["time"]
        print(f"  {label} ({dt:.2f}s, {len(t)} pts):")
        for nd in ["out1", "vsum", "buf_out", "out_10m_amp", "out_10m"]:
            v = data[f"v({nd})"]
            vb = so.interp_log_or_lin(t, v, 0.45e-6, log_x=False)
            vf = so.interp_log_or_lin(t, v, 2.4e-6, log_x=False)
            dv = vf - vb
            tail = [so.interp_log_or_lin(t, v, 1.0e-6 + k*5e-9, log_x=False) for k in range(281)]
            p2p = (max(tail) - min(tail)) * 1e3
            pct = (max(tail) - min(tail)) / dv * 100 if abs(dv) > 1e-6 else 0.0
            print(f"    {nd.upper():11s}: dv={dv*1e3:+.3f}mV  tail[1.0..2.4u] p2p={p2p:.4f}mV ({pct:.2f}%)")

def check_neg_1v_plateau():
    print("\n=== CHECK -1.000V PLATEAU IN OL_1V_POS ===")
    net = so.build_netlist(
        analysis_lines=".tran 0 3s 0 5m",
        options_line=".options solver=alt method=gear trtol=7",
        v2_line="V2 VIN 0 PULSE(0 1 2ms 10u 10u 2ms 100)",
        save_nodes=["V(OUT1)", "V(VSUM)", "V(B1_FB)", "V(B1_AMP)", "V(B1_CG)", "V(OUT_100K)", "V(OUT_1M)", "V(OUT_10M)", "V(OUT_10M_AMP)"],
    )
    data, err, dt = so.run_ltspice("chk_plat", net, is_complex=False, timeout_s=60)
    if data is None:
        print(f"  FAIL: {err}")
        return
    t = data["time"]
    for tk in [0.003, 0.01, 0.1, 0.5, 1.0, 2.0, 3.0]:
        row = " ".join(
            f"{nd}={so.interp_log_or_lin(t, data[f'v({nd.lower()})'], tk, log_x=False):+.3f}"
            for nd in ["OUT1", "VSUM", "B1_FB", "B1_CG", "B1_AMP", "OUT_100K", "OUT_1M", "OUT_10M"]
        )
        print(f"  t={tk:5.3f}s: {row}")

if __name__ == "__main__":
    check_3mhz()
    check_neg_1v_plateau()
    so.cleanup_tmp()
