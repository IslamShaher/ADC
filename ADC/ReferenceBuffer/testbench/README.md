# Reference Buffer Testbench Directory

## Directory Structure

```
ReferenceBuffer/testbench/
├── netlists/              # Testbench netlist files (.scs)
│   ├── tb_refbuf_noise.scs
│   ├── tb_refbuf_psrr.scs
│   ├── tb_refbuf_settling.scs
│   ├── tb_refbuf_crosstalk.scs
│   └── tb_refbuf_load_reg.scs
│
├── results/               # Simulation results
│   ├── tb_refbuf_noise/
│   │   ├── tb_refbuf_noise.raw/    # Spectre results
│   │   └── tb_refbuf_noise.log     # Simulation log
│   ├── tb_refbuf_psrr/
│   └── ...
│
└── processing/            # Post-processing scripts and results
    ├── tb_refbuf_noise/
    │   ├── measurements.txt
    │   ├── plots/
    │   └── analysis.md
    └── ...
```

## Available Tests

1. **tb_refbuf_noise.scs** - Noise measurement
   - DC input
   - Measures output noise (1-100 MHz)
   - Target: < 100 µV rms total

2. **tb_refbuf_psrr.scs** - PSRR test
   - Supply ripple (100 kHz, 1 MHz, 10 MHz)
   - Measures output variation
   - Target: > 60 dB PSRR

3. **tb_refbuf_settling.scs** - Settling time test
   - Load step (10-20 mA)
   - Measures output settling
   - Target: < 1 ns settling

4. **tb_refbuf_crosstalk.scs** - Crosstalk test
   - Signal on one channel
   - Measures coupling to other channels
   - Target: < -80 dB crosstalk

5. **tb_refbuf_load_reg.scs** - Load regulation test
   - Vary load current (0-20 mA)
   - Measures output voltage change
   - Target: < 0.1% regulation

## Running Tests

### Run Single Test
```bash
# From project root
./ADC/scripts/run_adc_simulation.sh ADC/ReferenceBuffer/testbench/netlists/tb_refbuf_noise.scs

# Or using Python
python ADC/scripts/automate_ADC_simulation.py ADC/ReferenceBuffer/testbench/netlists/tb_refbuf_noise.scs
```

### Run All Reference Buffer Tests
```bash
./ADC/scripts/run_refbuf_tests.sh
```

## Results Location

After running simulations:
- **Results**: `results/[testbench_name]/`
- **Processing**: `processing/[testbench_name]/`
