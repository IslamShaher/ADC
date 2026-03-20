# CDAC Testbench Directory

## Directory Structure

```
CDAC/testbench/
├── netlists/              # Testbench netlist files (.scs)
│   ├── tb_cdac_settling.scs
│   ├── tb_cdac_linearity.scs
│   ├── tb_cdac_noise.scs
│   └── tb_cdac_matching.scs
│
├── results/               # Simulation results
│   ├── tb_cdac_settling/
│   │   ├── tb_cdac_settling.raw/    # Spectre results
│   │   └── tb_cdac_settling.log     # Simulation log
│   ├── tb_cdac_linearity/
│   └── ...
│
└── processing/            # Post-processing scripts and results
    ├── tb_cdac_settling/
    │   ├── measurements.txt
    │   ├── plots/
    │   └── analysis.md
    └── ...
```

## Available Tests

1. **tb_cdac_settling.scs** - Settling time test
   - Measures CDAC output settling after switching
   - Target: < 1 ns settling to 0.1%

2. **tb_cdac_linearity.scs** - INL/DNL test
   - Ramp input from -Vref to +Vref
   - Measures output codes
   - Calculates INL/DNL
   - Target: INL < 1 LSB, DNL < 0.5 LSB

3. **tb_cdac_noise.scs** - Noise test
   - DC input
   - Measures output noise
   - Target: < 0.5 LSB noise

4. **tb_cdac_matching.scs** - Capacitor matching test
   - Known input voltages
   - Measures output codes
   - Extracts capacitor mismatch

## Running Tests

### Run Single Test
```bash
# From project root
./ADC/scripts/run_adc_simulation.sh ADC/CDAC/testbench/netlists/tb_cdac_settling.scs

# Or using Python
python ADC/scripts/automate_ADC_simulation.py ADC/CDAC/testbench/netlists/tb_cdac_settling.scs
```

### Run All CDAC Tests
```bash
./ADC/scripts/run_cdac_tests.sh
```

## Results Location

After running simulations:
- **Results**: `results/[testbench_name]/`
- **Processing**: `processing/[testbench_name]/`
