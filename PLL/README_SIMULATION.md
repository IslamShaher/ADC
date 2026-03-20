# PLL Charge Pump and Loop Filter – Simulation

Same flow as VCO, CDAC, and Reference Buffer: run Spectre on VM, copy results back.

---

## Run single testbench

### Bash (from project root)
```bash
# CP pump characterization
./PLL/scripts/run_cplf_simulation.sh PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs

# CP output impedance
./PLL/scripts/run_cplf_simulation.sh PLL/ChargePump/testbench/netlists/tb_cp_output_impedance.scs

# Loop filter transfer
./PLL/scripts/run_cplf_simulation.sh PLL/LoopFilter/testbench/netlists/tb_lf_transfer.scs
```

### Python (reuses ADC automation)
```bash
python PLL/scripts/run_cplf_simulation.py PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs
```

---

## Run tier tests (batch)

| Tier | Script | Testbenches |
|------|--------|-------------|
| 1 | `run_cplf_tier1_tests.sh` | tb_cp_pump_char, tb_lf_transfer, tb_cp_output_impedance |
| 2 | `run_cplf_tier2_tests.sh` | tb_cp_current_match, tb_cp_deadzone |
| 3 | `run_cplf_tier3_tests.sh` | tb_cp_noise, tb_lf_noise |
| 4 | `run_cplf_tier4_tests.sh` | tb_lf_kvco_sensitivity, tb_cplf_integrated |

---

## Verify specs

```bash
# Single tier
python PLL/ChargePump/testbench/processing/verify_tier1_specs.py
python PLL/ChargePump/testbench/processing/verify_tier2_specs.py
python PLL/ChargePump/testbench/processing/verify_tier3_specs.py
python PLL/ChargePump/testbench/processing/verify_tier4_specs.py

# All tiers at once (includes freq slopes & pole/zero)
python PLL/ChargePump/testbench/processing/verify_all_tiers.py

# LF impedance Z(s), poles fz/fp2 vs design
python PLL/ChargePump/testbench/processing/verify_freq_response_slopes.py
```

---

## Resimulate all, plots, handover

```bash
# Resimulate all 9 CP/LF testbenches on VM
python PLL/scripts/resimulate_all_cplf.py

# Plot all CP/LF curves
python PLL/ChargePump/testbench/processing/plot_cplf_curves.py

# Build handover workbooks
python PLL/ChargePump/testbench/processing/build_cplf_testbench_handoff_xlsx.py
python PLL/scripts/build_cplf_system_mos_handover.py
```

---

## VM and paths

- **VM**: root@192.168.1.16
- **Remote dir**: /tmp/PLL
- **Results**: `PLL/[ChargePump|LoopFilter|testbench]/testbench/results/[tb_name]/`
- **Spectre**: `spectre -format psfascii <netlist>`

---

## Testbenches by tier

| Tier | Testbench | Block | Purpose |
|------|-----------|-------|---------|
| 1 | tb_cp_pump_char | ChargePump | DC sweep, I-V, linear range |
| 1 | tb_lf_transfer | LoopFilter | Transient, Z(s) |
| 1 | tb_cp_output_impedance | ChargePump | AC, Rout > 1 MΩ |
| 2 | tb_cp_current_match | ChargePump | \|Iup−Idn\|/Icp < 1% |
| 2 | tb_cp_deadzone | ChargePump | CP charge delivery |
| 3 | tb_cp_noise | ChargePump | AC noise framework |
| 3 | tb_lf_noise | LoopFilter | R1 thermal noise |
| 4 | tb_lf_kvco_sensitivity | LoopFilter | LF AC, KVCO corners |
| 4 | tb_cplf_integrated | PLL | CP+LF chain |
