# ADC Simulation Setup - Ready! ✓

## Simulation Scripts Created

All simulation scripts have been created following the same pattern as your existing PA simulation scripts.

### Scripts Available

1. **`scripts/run_adc_simulation.sh`** - Run single netlist simulation
2. **`scripts/automate_ADC_simulation.py`** - Automated simulation with measurement extraction
3. **`scripts/run_cdac_tests.sh`** - Run all CDAC testbenches
4. **`scripts/run_refbuf_tests.sh`** - Run all Reference Buffer testbenches
5. **`scripts/run_all_tests.tcl`** - TCL script for Cadence environment

## VM Configuration

All scripts use the same VM configuration as your PA simulations:
- **Host**: root@192.168.1.5
- **Password**: elc411
- **Host Key**: f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b
- **Tools**: plink, pscp (PuTTY tools for Windows)

## Usage Examples

### Run Single Testbench
```bash
# Using bash script
./ADC/scripts/run_adc_simulation.sh ADC/CDAC/testbench/tb_cdac_settling.scs

# Using Python script
python ADC/scripts/automate_ADC_simulation.py ADC/CDAC/testbench/tb_cdac_settling.scs
```

### Run All CDAC Tests
```bash
./ADC/scripts/run_cdac_tests.sh
```

### Run All Reference Buffer Tests
```bash
./ADC/scripts/run_refbuf_tests.sh
```

## Next Steps

1. **Create Netlist Files**: Create the actual testbench netlists (.scs files) in:
   - `ADC/CDAC/testbench/`
   - `ADC/ReferenceBuffer/testbench/`

2. **Run Simulations**: Use the scripts to run simulations on VM

3. **Extract Results**: Results will be copied back automatically

## Script Features

- ✅ Automatic file transfer to/from VM
- ✅ Spectre simulation execution
- ✅ Results copying back to local machine
- ✅ Log file generation
- ✅ Error handling and status reporting
- ✅ Compatible with existing PA simulation workflow

## File Structure After Simulation

```
ADC/
├── CDAC/
│   └── testbench/
│       ├── tb_cdac_settling.scs          # Netlist
│       ├── tb_cdac_settling.raw/         # Results (after simulation)
│       ├── tb_cdac_settling.log          # Log file
│       └── ...
└── ReferenceBuffer/
    └── testbench/
        ├── tb_refbuf_noise.scs
        ├── tb_refbuf_noise.raw/
        ├── tb_refbuf_noise.log
        └── ...
```

## Ready to Design!

The simulation infrastructure is ready. You can now:
1. Create schematic designs
2. Create testbench netlists
3. Run simulations using the provided scripts
4. Analyze results

All scripts follow the same pattern as your existing PA simulation scripts for consistency! 🚀
