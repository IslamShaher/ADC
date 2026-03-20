# ADC Project Structure

## Complete Directory Tree

```
ADC/
├── README.md                    # Main project README
├── STRUCTURE.md                 # This file - project structure
├── PROJECT_SETUP_COMPLETE.md   # Setup summary
├── SIMULATION_SETUP.md         # Simulation setup guide
│
├── docs/                        # Design documentation
├── scripts/                     # Simulation and design scripts
│   ├── run_adc_simulation.sh   # Run single simulation
│   ├── automate_ADC_simulation.py  # Automated simulation
│   ├── run_cdac_tests.sh       # Run all CDAC tests
│   ├── run_refbuf_tests.sh     # Run all Reference Buffer tests
│   └── run_all_tests.tcl       # TCL script for Cadence
├── models/                      # Behavioral models and libraries
├── layout/                      # Layout files
│
├── CDAC/                        # Capacitor DAC
│   ├── README.md               # CDAC specifications
│   ├── testbench/              # CDAC testbenches
│   │   ├── netlists/           # Testbench netlists (.scs files)
│   │   │   ├── tb_cdac_settling.scs
│   │   │   ├── tb_cdac_linearity.scs
│   │   │   ├── tb_cdac_noise.scs
│   │   │   └── tb_cdac_matching.scs
│   │   ├── results/            # Simulation results
│   │   │   ├── tb_cdac_settling/
│   │   │   │   ├── tb_cdac_settling.raw/
│   │   │   │   └── tb_cdac_settling.log
│   │   │   ├── tb_cdac_linearity/
│   │   │   └── ...
│   │   └── processing/         # Post-processing scripts and results
│   │       ├── tb_cdac_settling/
│   │       │   ├── measurements.txt
│   │       │   └── plots/
│   │       └── ...
│   └── [schematic files]
│
├── ReferenceBuffer/             # Reference Buffer
│   ├── README.md               # Reference Buffer specs
│   ├── testbench/              # Reference Buffer testbenches
│   │   ├── netlists/           # Testbench netlists
│   │   │   ├── tb_refbuf_noise.scs
│   │   │   ├── tb_refbuf_psrr.scs
│   │   │   ├── tb_refbuf_settling.scs
│   │   │   ├── tb_refbuf_crosstalk.scs
│   │   │   └── tb_refbuf_load_reg.scs
│   │   ├── results/            # Simulation results
│   │   │   ├── tb_refbuf_noise/
│   │   │   ├── tb_refbuf_psrr/
│   │   │   └── ...
│   │   └── processing/         # Post-processing
│   │       ├── tb_refbuf_noise/
│   │       └── ...
│   └── [schematic files]
│
├── Comparator/                  # Comparator
│   ├── README.md               # Comparator specs
│   ├── testbench/
│   │   ├── netlists/
│   │   ├── results/
│   │   └── processing/
│   └── [schematic files]
│
├── SARLogic/                    # SAR Control Logic
│   ├── README.md               # SAR Logic specs
│   ├── testbench/
│   │   ├── netlists/
│   │   ├── results/
│   │   └── processing/
│   └── [schematic/verilog files]
│
├── TrackHold/                   # Track-and-Hold
│   ├── README.md               # T/H specs
│   ├── testbench/
│   │   ├── netlists/
│   │   ├── results/
│   │   └── processing/
│   └── [schematic files]
│
├── ClockGen/                    # Clock Generation & Distribution
│   ├── README.md               # Clock Gen specs
│   ├── testbench/
│   │   ├── netlists/
│   │   ├── results/
│   │   └── processing/
│   └── [schematic files]
│
├── Calibration/                 # Background Calibration Engine
│   ├── README.md               # Calibration specs
│   ├── testbench/
│   │   ├── netlists/
│   │   ├── results/
│   │   └── processing/
│   └── [verilog/systemverilog files]
│
├── TimeInterleaveMUX/          # Time-Interleaving MUX
│   ├── README.md               # MUX specs
│   ├── testbench/
│   │   ├── netlists/
│   │   ├── results/
│   │   └── processing/
│   └── [verilog files]
│
└── System/                      # System-level integration
    ├── README.md               # System specs
    ├── testbench/
    │   ├── netlists/
    │   ├── results/
    │   └── processing/
    └── [schematic files]
```

## Directory Organization

### For Each Block's Testbench:

1. **`netlists/`** - Contains all testbench netlist files (.scs)
   - Original testbench files
   - Modified versions for different test conditions
   - Template files

2. **`results/`** - Contains simulation results
   - One subdirectory per testbench
   - Each contains:
     - `.raw/` directory (Spectre results)
     - `.log` file (simulation log)

3. **`processing/`** - Contains post-processing scripts and results
   - One subdirectory per testbench
   - Contains:
     - Measurement extraction scripts
     - Processed data files
     - Plots and figures
     - Analysis reports

## File Naming Convention

### Netlist Files
- `tb_[block]_[test_name].scs` (e.g., `tb_cdac_settling.scs`)

### Results
- `results/[testbench_name]/[testbench_name].raw/` (simulation results)
- `results/[testbench_name]/[testbench_name].log` (simulation log)

### Processing
- `processing/[testbench_name]/measurements.txt`
- `processing/[testbench_name]/plots/`
- `processing/[testbench_name]/analysis.md`

## Design Flow

1. **Create Netlist**: Place testbench netlist in `[Block]/testbench/netlists/`
2. **Run Simulation**: Use scripts to run simulation
3. **Results**: Automatically saved to `[Block]/testbench/results/[testbench_name]/`
4. **Processing**: Post-process results in `[Block]/testbench/processing/[testbench_name]/`

## Benefits of This Structure

- ✅ Clear separation of netlists, results, and processing
- ✅ Easy to find specific testbench results
- ✅ Organized processing scripts and outputs
- ✅ Can run multiple testbenches without overwriting
- ✅ Easy to archive or clean up old results
