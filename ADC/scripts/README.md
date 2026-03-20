# ADC Simulation Scripts

## Overview

These scripts automate ADC simulation on the VMware CentOS machine, following the same pattern as the existing PA simulation scripts.

## Directory Organization

All simulations follow this structure:
```
ADC/[Block]/testbench/
├── netlists/          # Testbench netlist files (.scs)
├── results/           # Simulation results (one subdir per testbench)
└── processing/        # Post-processing scripts and results
```

## Available Scripts

### 1. `run_adc_simulation.sh`
**Purpose**: Run a single ADC netlist simulation on VM

**Usage**:
```bash
./run_adc_simulation.sh [netlist_file.scs]
```

**Example**:
```bash
./run_adc_simulation.sh ADC/CDAC/testbench/netlists/tb_cdac_settling.scs
```

**Results**:
- Saved to: `ADC/CDAC/testbench/results/tb_cdac_settling/`
- Processing: `ADC/CDAC/testbench/processing/tb_cdac_settling/`

### 2. `automate_ADC_simulation.py`
**Purpose**: Automated ADC simulation with measurement extraction

**Usage**:
```bash
python automate_ADC_simulation.py [netlist_file.scs]
```

**Example**:
```bash
python automate_ADC_simulation.py ADC/CDAC/testbench/netlists/tb_cdac_settling.scs
```

**Features**:
- Copies netlist to VM
- Runs Spectre simulation
- Copies results back to organized directories
- Extracts measurements (if psf_utils available)
- Saves processing results

### 3. `run_cdac_tests.sh`
**Purpose**: Run all CDAC testbenches in sequence

**Usage**:
```bash
./run_cdac_tests.sh
```

**Testbenches** (from `ADC/CDAC/testbench/netlists/`):
- tb_cdac_settling.scs
- tb_cdac_linearity.scs
- tb_cdac_noise.scs
- tb_cdac_matching.scs

**Results**: Each testbench's results saved to `ADC/CDAC/testbench/results/[testbench_name]/`

### 4. `run_refbuf_tests.sh`
**Purpose**: Run all Reference Buffer testbenches in sequence

**Usage**:
```bash
./run_refbuf_tests.sh
```

**Testbenches** (from `ADC/ReferenceBuffer/testbench/netlists/`):
- tb_refbuf_noise.scs
- tb_refbuf_psrr.scs
- tb_refbuf_settling.scs
- tb_refbuf_crosstalk.scs
- tb_refbuf_load_reg.scs

**Results**: Each testbench's results saved to `ADC/ReferenceBuffer/testbench/results/[testbench_name]/`

### 5. `run_all_tests.tcl`
**Purpose**: TCL script for running tests from within Cadence environment

## VM Configuration

The scripts use the same VM configuration as PA simulations:
- **Host**: root@192.168.1.10
- **Password**: elc411
- **Host Key**: f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b
- **Tools**: plink, pscp (PuTTY tools for Windows)

## Prerequisites

1. **plink** (PuTTY command-line tool) - for Windows SSH
2. **pscp** (PuTTY SCP) - for file transfer
3. **Python 3** - for Python scripts
4. **psf_utils** (optional) - for measurement extraction

## File Structure After Simulation

After running a simulation, the structure will be:
```
ADC/
├── CDAC/
│   └── testbench/
│       ├── netlists/
│       │   └── tb_cdac_settling.scs
│       ├── results/
│       │   └── tb_cdac_settling/
│       │       ├── tb_cdac_settling.raw/    # Simulation results
│       │       └── tb_cdac_settling.log     # Simulation log
│       └── processing/
│           └── tb_cdac_settling/
│               ├── measurements.txt
│               └── plots/
```

## Running Simulations

### Quick Start (Single Testbench)
```bash
# Using bash script
./ADC/scripts/run_adc_simulation.sh ADC/CDAC/testbench/netlists/tb_cdac_settling.scs

# Using Python script
python ADC/scripts/automate_ADC_simulation.py ADC/CDAC/testbench/netlists/tb_cdac_settling.scs
```

### Run All Tests for a Block
```bash
# Run all CDAC tests
./ADC/scripts/run_cdac_tests.sh

# Run all Reference Buffer tests
./ADC/scripts/run_refbuf_tests.sh
```

## Notes

- Scripts automatically organize results in `results/[testbench_name]/`
- Processing directory created in `processing/[testbench_name]/`
- Netlists should be placed in `netlists/` directory
- Scripts use `plink` and `pscp` (PuTTY tools) for Windows compatibility
- Simulation results are in PSF ASCII format for easy parsing
- Logs are copied back for debugging
- Scripts follow the same pattern as existing PA simulation scripts

## Troubleshooting

1. **Connection Issues**: Check VM is running and accessible at 192.168.1.10
2. **File Not Found**: Ensure netlist files exist in `netlists/` directory
3. **Simulation Timeout**: Increase timeout in scripts if simulations take longer
4. **Results Not Copied**: Check VM directory permissions and disk space
5. **Wrong Path**: Ensure netlist path follows: `ADC/[Block]/testbench/netlists/[file].scs`
