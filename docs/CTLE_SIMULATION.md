# CTLE gm-only AC Simulation

AC simulation and verification for `ctle_gm_rcdeg.scs` (Gondi/Razavi topology).

## Run simulation (on VM)

```bash
python run_ctle_simulation.py
```

Results: `ctle_ac_results/tb_ctle_gm_rcdeg_ac.raw/ac.ac`

## Verify and plot

```bash
# Spec check (LF gain, peak gain, peaking freq)
python verify_ctle_specs.py

# Gain at key frequencies
python analyze_ctle_gm_ac.py ctle_ac_results/tb_ctle_gm_rcdeg_ac.raw/ac.ac

# Bode plot
python plot_ctle_ac_response.py
```

Plot output: `ctle_ac_waveforms/ctle_ac_response.png`

## Design workbook

```bash
python build_ctle_65nm_workbook.py
```

Output: `docs/CTLE_65nm_SerDes_Design_Workbook.xlsx`

## VM

- Host: root@192.168.1.16
- Spectre: `spectre -format psfascii`
