# CDAC Code Sweep Analysis

## Overview
This directory contains scripts and results for analyzing CDAC performance across different binary codes.

## Files

### Scripts
1. **`analyze_cdac_codes.py`** - Calculate expected outputs and generate comparison framework
2. **`run_code_sweep.py`** - Placeholder for running simulations
3. **`run_full_code_sweep.py`** - Full automation: runs simulations, extracts results, generates table

### Testbench
- **`../../netlists/tb_cdac_code_sweep.scs`** - Netlist template for code sweep

### Results
- **`cdac_code_analysis.csv`** - Expected values table
- **`cdac_code_sweep_results.csv`** - Simulation results (when available)
- **`cdac_code_sweep_full_results.csv`** - Complete results with comparisons
- **`cdac_code_analysis.png/pdf`** - Plots

## Usage

### 1. Generate Expected Values
```bash
python analyze_cdac_codes.py
```
Generates expected output table based on CDAC theory.

### 2. Run Full Code Sweep (Simulations + Analysis)
```bash
python run_full_code_sweep.py
```
This will:
- Create netlists for each test code
- Run simulations on VM
- Extract DC outputs and settling times
- Compare with expected values
- Generate comprehensive table

## Test Codes

Testing 10 key codes for 11-bit CDAC:
- **0**: All zeros (minimum)
- **1**: LSB only
- **16, 32, 64, 128, 256, 512**: Power-of-2 codes
- **1024**: MSB only
- **2047**: All ones (maximum)

## Expected Output Formula

For split-capacitor CDAC (5+6 bits):
```
Vout_diff = (Code / 2048) × (Vrefp - Vrefn) × 2
Vout_single = Vcm + (Code / 2048) × (Vrefp - Vrefn)
```

Where:
- Code: 0 to 2047 (11-bit)
- Vrefp = 1.0 V, Vrefn = 0.0 V, Vcm = 0.5 V
- LSB = 2000 mV / 2048 = 0.977 mV

## Output Table Format

| Code | MSB | LSB | Expected(mV) | Simulated(mV) | Error(mV) | Error(LSB) | Settling(ns) |
|------|-----|-----|--------------|---------------|-----------|------------|--------------|
| 0    | 0   | 0   | 0.000        | ...           | ...       | ...        | ...          |
| ...  | ... | ... | ...          | ...           | ...       | ...        | ...          |

## Metrics

1. **DC Output**: Steady-state differential voltage
2. **Error**: Difference between simulated and expected
3. **Error in LSB**: Error normalized to LSB size
4. **Settling Time**: Time to reach within 0.1% of final value

## Next Steps

After running simulations:
1. Review error values (should be < 1 LSB for good linearity)
2. Check settling times (should be < 1 ns per spec)
3. Calculate INL/DNL from full code sweep
4. Optimize design if errors are too large
