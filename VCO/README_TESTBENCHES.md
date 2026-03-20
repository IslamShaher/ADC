# VCO Testbenches

## Schematic and Testbench Structure

- **Schematic**: `VCO/schematic/VCO_schematic.scs` – circuit-only netlist (devices, no stimuli, no analysis).
- **Testbenches**: `VCO/testbench/netlists/tb_vco_*.scs` – include the schematic and add stimuli, analysis, and saves.

Each testbench uses:
```
include "../../schematic/VCO_schematic.scs"
```

Run Spectre from `VCO/testbench/netlists/` (or copy schematic and netlists preserving the relative path).

## Testbench List

| Testbench | Purpose | Key Spec |
|-----------|---------|----------|
| tb_vco_transient | Frequency, amplitude, power | f ~10 GHz, power < 8 mW |
| tb_vco_tuning_sweep | f vs Vctrl, Kvco | Kvco 50–150 MHz/V |
| tb_vco_phase_noise | Phase noise | L(100k/1M/10M) per mask |
| tb_vco_supply_pushing | f vs Vdd | Kvdd < 50 MHz/V |

## Documentation

See `docs/ALL_TESTBENCHES_HANDOFF.xlsx` for full testbench documentation. Regenerate with:
```
python scripts/build_all_testbenches_handoff_xlsx.py
```
