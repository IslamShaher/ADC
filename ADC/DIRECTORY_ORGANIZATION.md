# ADC Directory Organization - Complete ✓

## New Structure Implemented

All blocks now have organized testbench directories with three subdirectories:

### For Each Block's Testbench:

```
[Block]/testbench/
├── netlists/          # Testbench netlist files (.scs)
│   └── tb_*.scs       # All testbench files here
│
├── results/           # Simulation results
│   └── [testbench_name]/
│       ├── [testbench_name].raw/    # Spectre results
│       └── [testbench_name].log     # Simulation log
│
└── processing/        # Post-processing scripts and results
    └── [testbench_name]/
        ├── measurements.txt
        ├── plots/
        └── analysis.md
```

## Example: CDAC Structure

```
ADC/CDAC/testbench/
├── netlists/
│   ├── tb_cdac_settling.scs
│   ├── tb_cdac_linearity.scs
│   ├── tb_cdac_noise.scs
│   └── tb_cdac_matching.scs
│
├── results/
│   ├── tb_cdac_settling/
│   │   ├── tb_cdac_settling.raw/
│   │   └── tb_cdac_settling.log
│   ├── tb_cdac_linearity/
│   ├── tb_cdac_noise/
│   └── tb_cdac_matching/
│
└── processing/
    ├── tb_cdac_settling/
    │   ├── measurements.txt
    │   └── plots/
    ├── tb_cdac_linearity/
    ├── tb_cdac_noise/
    └── tb_cdac_matching/
```

## Updated Scripts

All simulation scripts have been updated to:
1. ✅ Read netlists from `netlists/` directory
2. ✅ Save results to `results/[testbench_name]/`
3. ✅ Create processing directories in `processing/[testbench_name]/`
4. ✅ Organize everything automatically

## Usage

### Place Netlists
Put all testbench netlists in:
```
ADC/[Block]/testbench/netlists/tb_*.scs
```

### Run Simulation
```bash
# Single testbench
./ADC/scripts/run_adc_simulation.sh ADC/CDAC/testbench/netlists/tb_cdac_settling.scs

# All tests for a block
./ADC/scripts/run_cdac_tests.sh
```

### Find Results
Results automatically organized in:
- **Results**: `ADC/[Block]/testbench/results/[testbench_name]/`
- **Processing**: `ADC/[Block]/testbench/processing/[testbench_name]/`

## Benefits

✅ **Clear Organization**: Netlists, results, and processing separated
✅ **No Overwriting**: Each testbench has its own results directory
✅ **Easy Navigation**: Find results quickly by testbench name
✅ **Processing Ready**: Dedicated directory for post-processing scripts
✅ **Scalable**: Easy to add new testbenches without confusion

## All Blocks Updated

The following blocks now have the organized structure:
- ✅ CDAC
- ✅ ReferenceBuffer
- ✅ Comparator
- ✅ SARLogic
- ✅ TrackHold
- ✅ ClockGen
- ✅ Calibration
- ✅ TimeInterleaveMUX
- ✅ System

## Ready to Use!

The directory structure is complete and all scripts are updated. You can now:
1. Place netlist files in `netlists/` directories
2. Run simulations using the updated scripts
3. Find results automatically organized in `results/`
4. Add processing scripts in `processing/`

Everything is ready for design and simulation! 🚀
