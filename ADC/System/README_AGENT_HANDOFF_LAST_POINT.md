# Agent Handoff: Transistor CDAC INL/DNL (Latest Stable Point)

## Last Confirmed Status

- Goal achieved for stepped sweep: peak INL/DNL is below 1 LSB.
- Latest run (after fix) used:
  - `python ADC/System/processing/run_cdac_transistor_inl_dnl.py --codes "0:4095:64"`
- Latest measured summary:
  - Peak `|DNL| = 0.000762 LSB`
  - Peak `|INL| = 0.000383 LSB`
  - Full-scale used `= 1687.813 mV`
  - FS utilization `= 93.77 %` of `1800 mV` differential ideal
- Output artifacts:
  - `ADC/System/results/tb_cdac_transistor_inl_dnl/cdac_transistor_inl_dnl_fullscale.csv`
  - `ADC/System/results/tb_cdac_transistor_inl_dnl/cdac_transistor_inl_dnl_fullscale.png`

## Root Cause Found and Fixed

- Large INL/DNL spikes were concentrated near major carry transitions (`~1024/2048/3072`), indicating switching logic polarity issue rather than random mismatch.
- Fix applied in `ADC/System/cdac_12bit_diff.cir`:
  - P-side PMOS gate mapping corrected from `ctrl_bar*` to `ctrl*`.
  - Updated devices: `MP0p` ... `MP11p`.

## Testbenches and Scripts Used

### Netlists

- `ADC/System/netlists/tb_cdac_diff_transistor_inl_dnl.scs`
  - Transistor CDAC code-step testbench for INL/DNL/full-scale.
  - Includes model sections, sample/reset-to-VCM phase, then code application and measurement.

- `ADC/System/netlists/tb_cdac_diff_vcres_inl_dnl.scs`
  - Equivalent vcres-based INL/DNL/full-scale testbench.

### Processing Scripts

- `ADC/System/processing/run_cdac_transistor_inl_dnl.py`
  - Main transistor sweep runner + INL/DNL/full-scale calculation.
  - Copies files to VM, runs Spectre per code, parses PSF ASCII, writes CSV/PNG summary.
  - Important robustness change: clears previous remote raw before each run.

- `ADC/System/processing/run_cdac_vcres_inl_dnl.py`
  - Main vcres sweep runner + INL/DNL/full-scale calculation.

- `ADC/System/processing/analyze_sar_waveforms.py`
  - Reused parser helpers (`parse_psf_ascii_all_signals`, `align_signals`) for PSF ASCII extraction.

## Recommended Next Actions for New Agent

1. Confirm with denser sweep (better DNL fidelity):
   - `python ADC/System/processing/run_cdac_transistor_inl_dnl.py --codes "0:4095:8"`
2. If still clean, run full code sweep:
   - `python ADC/System/processing/run_cdac_transistor_inl_dnl.py --full`
3. Compare transistor vs vcres behavior:
   - `python ADC/System/processing/run_cdac_vcres_inl_dnl.py --codes "0:4095:64"`
4. Open latest curve:
   - `ADC/System/results/tb_cdac_transistor_inl_dnl/cdac_transistor_inl_dnl_fullscale.png`

## Notes

- A stepped sweep (`step=64`) gives approximate DNL/INL but is fast and useful for regression checks.
- For sign-off-like linearity, use `--full`.

## Additional Checkpoint: WLAN SAR with Bootstrap + MOS CDAC (Current Working Version)

- Repository reference: `ADC` on GitHub
- Provided SHA256 checkpoint tag: `kd8cAnTwhjDl6uyon10A9mCDQ+kyzxMK7Lak/l6qyK0`

### Current Status (tb_sar_diff_ideal_wlan_sampling_switch)

- **Bootstrap sampler** (all PDK nch_lvt/pch_lvt) + **ideal vcres CDAC**: ENOB 11.97, ENOBfs 12.05
- **Bootstrap sampler** + **PDK MOS CDAC** (nch/pch, L=60n, w=1u, m=2^i): ENOB 11.71, ENOBfs 11.78
- 80 MS/s per channel, 318.75 MHz input, 64 FFT points

### Root Cause Found and Fixed

- Differential input stimulus was effectively wrong for the intended `vinp-vinn` drive.
  - Fix in `ADC/System/netlists/tb_sar_diff_ideal.scs`:
    - `VINN` changed from phase-only inversion to true opposite polarity:
    - from `ampl=vin_diff_amp/2 phase=180`
    - to `ampl=-vin_diff_amp/2 phase=0`
- Ideal SAR conversion logic depended on analog timestep-sensitive phase transitions, so bit decisions were not executing deterministically.
  - Fix in `ADC/System/veriloga/sar_diff_ideal.va`:
    - sample `vinp/vinn` directly on `@(cross(V(clk)-0.5*Vdd,+1))`
    - run the 12-bit SAR decision loop deterministically at conversion start

### Latest Commands

- Spectre/extracted ENOB:
  - `python ADC/System/processing/run_sar_diff_sim.py`
- Full-scale behavioral ENOBfs reference:
  - `python ADC/System/processing/verify_sar_diff_ideal.py`

### Artifacts To Reuse

- `ADC/System/results/tb_sar_diff_ideal/sar_128_codes.txt`
- `ADC/System/results/tb_sar_diff_ideal/sar_fft_bin_table.csv`
- `ADC/System/results/tb_sar_diff_ideal/sar_fft_spectrum.png`
- `ADC/System/results/tb_sar_diff_ideal/sar_input_output_waveforms.png`
- `ADC/System/results/tb_sar_diff_ideal/sar_fft_samples_used.png`
- `ADC/System/results/tb_sar_diff_ideal/sar_input_with_fft_samples.png`

### Remaining Follow-Up

- ENOB target is met, but extraction telemetry is still not clean:
  - `anchor_windows = 20`
  - `fallback_windows = 108`
- If building on this later, the next minimal cleanup is in the extractor:
  - simplify ideal-model extraction to sample end-of-window hold code directly instead of depending on sparse anchor capture
