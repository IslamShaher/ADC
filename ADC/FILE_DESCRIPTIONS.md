# File Descriptions — ADC Working Version

This version achieves **ENOBfs 11.78–12.05 bits** with bootstrap sampling and optional PDK MOS CDAC. Ideal vs PDK parts are noted per file.

---

## System (WLAN SAR)

### Netlists

| File | Description |
|------|-------------|
| `System/netlists/tb_sar_diff_ideal_wlan_sampling_switch.scs` | Main testbench. 80 MS/s, 318.75 MHz input, 64 FFT cycles. Uses either vcres or MOS CDAC; NMOS or bootstrap sampler. **Ideal:** Vref, sine sources, clocks. **PDK:** nch for default NMOS sampler (when not bootstrap). |
| `System/netlists/tb_sar_diff_ideal.scs` | Alternate ideal-SAR testbench. |
| `System/netlists/tb_cdac_diff_transistor_inl_dnl.scs` | CDAC code-step testbench for INL/DNL. |
| `System/netlists/tb_cdac_diff_vcres_inl_dnl.scs` | CDAC vcres-based INL/DNL testbench. |

### Subcircuits (Spectre)

| File | Description |
|------|-------------|
| `System/bootstrap_follow_switch.scs` | **PDK only.** Bootstrapped NMOS sampling switch. Main pass device Msw (nch_lvt); precharge/track switches MP_PRE_TOP, MN_PRE_BOT, MN_GATE_RST, MP_TRACK_TOP, MN_TRACK_BOT (nch_lvt/pch_lvt). CBOOT is ideal capacitor. Achieves ENOBfs ~12 bits with proper sizing. |
| `System/cdac_12bit_diff_mos.cir` | **PDK only.** 12-bit differential CDAC with MOS reference switches. nch/pch, L=60n, w=1u, m=2^i per bit (width scales with cap, finger ≤1u). Replaces vcres; achieves ENOBfs ~11.78. |
| `System/cdac_12bit_diff_vcres.cir` | **Ideal switches.** Same CDAC with vccs type=vcr (Ron/Roff). Used as baseline. Capacitors are ideal. |
| `System/cdac_12bit_diff.cir` | Alternate transistor CDAC (fixed width per bit). |

### Verilog-A

| File | Description |
|------|-------------|
| `System/veriloga/sar_diff_phase_event_tg.va` | **Ideal.** Differential SAR controller. Generates sample_sw, dac_b*, dac_b_bar*, code_out. Vsample_hi parameter for gate boost. Compiled to .v by Spectre. |

---

## Processing Scripts

| File | Description |
|------|-------------|
| `System/processing/run_sar_diff_ideal_wlan_sampling_opt.py` | Main runner. Copies netlists/VA/CDAC/bootstrap to VM, runs Spectre, parses PSF, computes ENOB/ENOBfs. Supports sampler_kind (nmos/vcres/bootstrap_follow) and cdac_kind (vcres/mos). |
| `System/processing/analyze_sar_fft_enob.py` | FFT-based SINAD/ENOB from sampled codes. Used by run_sar_diff_ideal_wlan_sampling_opt. |
| `System/processing/analyze_sar_waveforms.py` | PSF ASCII parser, signal alignment, period inference. |
| `System/processing/debug_sar_one_cycle.py` | Debug one SAR conversion cycle (sample phase, DAC steps, decisions). |
| `System/processing/plot_sar_transient_waveforms.py` | Plot vinp, vinn, v_top, sample_sw, code_out. |
| `System/processing/compute_bootstrap_stress.py` | Computes Vgs, Vgd, Vg for bootstrap switch stress check. |
| `System/processing/run_cdac_transistor_inl_dnl.py` | CDAC transistor INL/DNL sweep. |
| `System/processing/run_cdac_vcres_inl_dnl.py` | CDAC vcres INL/DNL sweep. |
| `System/processing/run_sar_diff_sim.py` | Alternate SAR simulation runner. |
| `System/processing/verify_sar_diff_ideal.py` | Behavioral ENOBfs verification. |
| `scripts/automate_ADC_simulation.py` | run_command helper for VM execution. |

---

## Documentation

| File | Description |
|------|-------------|
| `README.md` | Project overview, performance, ideal vs PDK, quick run. |
| `FILE_DESCRIPTIONS.md` | This file. Per-file descriptions and ideal/PDK notes. |
| `System/README_AGENT_HANDOFF_LAST_POINT.md` | Agent handoff notes (CDAC INL/DNL, SAR ENOB checkpoints). |
| `System/ADC_SAR_HANDOVER.md` | SAR handover documentation. |
| `System/NETLIST_REVIEW_*.md` | Netlist review notes. |
