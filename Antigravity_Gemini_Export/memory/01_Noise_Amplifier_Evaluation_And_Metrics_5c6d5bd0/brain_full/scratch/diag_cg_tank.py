import sys, re
sys.path.insert(0, r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\tests\signoff_v8")
import run_signoff_v8 as so

for label, r_elec, r_mlcc in [
    ("orig_4m_0m", "0.004", "0"),
    ("real_50m_20m", "0.05", "0.02"),
    ("damped_100m_100m", "0.1", "0.1"),
]:
    net = so.build_netlist(
        analysis_lines=".tran 0 2.5u 0 1n",
        options_line=".options solver=alt method=gear trtol=1",
        v2_line="V2 VIN 0 PULSE(0 100u 0.5u 1n 1n 2u 10u)",
        save_nodes=["V(B3_CG)", "V(OUT_10M_AMP)", "V(OUT_10M)"],
    )
    net = net.replace("Cg_B3 B3_CG 0 470uF Rser=0.004 Lser=25nH", f"Cg_B3 B3_CG 0 470uF Rser={r_elec} Lser=25nH")
    net = net.replace("Cg_B3c B3_CG 0 100nF Lser=1nH", f"Cg_B3c B3_CG 0 100nF Rser={r_mlcc} Lser=1nH")
    data, err, dt = so.run_ltspice(f"cg_{label}", net, is_complex=False, timeout_s=60)
    t = data["time"]
    v = data["v(out_10m)"]
    vb = so.interp_log_or_lin(t, v, 0.45e-6, log_x=False)
    vf = so.interp_log_or_lin(t, v, 2.4e-6, log_x=False)
    dv = vf - vb
    tail = [so.interp_log_or_lin(t, v, 1.0e-6 + k*5e-9, log_x=False) for k in range(281)]
    tail2 = [so.interp_log_or_lin(t, v, 1.8e-6 + k*5e-9, log_x=False) for k in range(121)]
    vcg = data["v(b3_cg)"]
    cg_tail = [so.interp_log_or_lin(t, vcg, 1.0e-6 + k*5e-9, log_x=False) for k in range(281)]
    print(f"{label:18s}: OUT_10M tail[1.0..2.4u] p2p={(max(tail)-min(tail))*1e3:.4f}mV ({(max(tail)-min(tail))/dv*100:.3f}%) | "
          f"tail[1.8..2.4u] p2p={(max(tail2)-min(tail2))*1e3:.4f}mV | B3_CG p2p={(max(cg_tail)-min(cg_tail))*1e3:.4f}mV")
so.cleanup_tmp()
