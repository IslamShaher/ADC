# CDAC Code Sweep Analysis - Summary

## ✅ Created Framework

### Files Created

1. **Testbench**: `tb_cdac_code_sweep.scs`
   - Sweeps different CDAC codes
   - Controls MSB and LSB arrays based on code
   - Measures DC output and settling time

2. **Analysis Scripts**:
   - `analyze_cdac_codes.py` - Calculates expected values and generates comparison table
   - `run_full_code_sweep.py` - Full automation: runs simulations, extracts results

3. **Documentation**:
   - `CDAC_CODE_ANALYSIS.md` - Analysis methodology
   - `README.md` - Usage guide

## Expected Results Table

| Code | MSB | LSB | Binary | Vout_Diff (mV) | Vout_Single (mV) |
|------|-----|-----|--------|----------------|------------------|
| 0    | 0   | 0   | 00000000000 | 0.000 | 500.000 |
| 1    | 0   | 1   | 00000000001 | 0.977 | 500.488 |
| 16   | 0   | 16  | 00000010000 | 15.625 | 507.813 |
| 32   | 0   | 32  | 00000100000 | 31.250 | 515.625 |
| 64   | 1   | 0   | 00001000000 | 62.500 | 531.250 |
| 128  | 2   | 0   | 00010000000 | 125.000 | 562.500 |
| 256  | 4   | 0   | 00100000000 | 250.000 | 625.000 |
| 512  | 8   | 0   | 01000000000 | 500.000 | 750.000 |
| 1024 | 16  | 0   | 10000000000 | 1000.000 | 1000.000 |
| 2047 | 31  | 63  | 11111111111 | 1999.023 | 1499.512 |

## Output Files

- **CSV**: `cdac_code_analysis.csv` - Expected values
- **CSV**: `cdac_code_sweep_full_results.csv` - Complete results (after simulations)
- **Plots**: `cdac_code_analysis.png/pdf` - Visualization
- **Summary**: `cdac_code_summary.txt` - Text summary

## Usage

### Step 1: Generate Expected Values
```bash
python analyze_cdac_codes.py
```

### Step 2: Run Full Code Sweep (Simulations)
```bash
python run_full_code_sweep.py
```

This will:
1. Create netlists for each test code (0, 1, 16, 32, 64, 128, 256, 512, 1024, 2047)
2. Run simulations on VM for each code
3. Extract DC outputs from simulation results
4. Measure settling time for each code
5. Compare with expected values
6. Generate comprehensive comparison table

## Comparison Table Format

After running simulations, the table will include:

| Code | MSB | LSB | Expected(mV) | Simulated(mV) | Error(mV) | Error(LSB) | Settling(ns) |
|------|-----|-----|--------------|---------------|-----------|------------|--------------|
| 0    | 0   | 0   | 0.000        | ...           | ...       | ...        | ...          |
| ...  | ... | ... | ...          | ...           | ...       | ...        | ...          |

## Metrics

1. **DC Output**: Steady-state differential voltage (mV)
2. **Error**: Difference between simulated and expected (mV)
3. **Error in LSB**: Error normalized to LSB size (0.977 mV)
4. **Settling Time**: Time to reach within 0.1% of final value (ns)

## Specifications

- **Target Error**: < 1 LSB (< 0.977 mV)
- **Target Settling**: < 1.0 ns per code
- **Linearity**: INL < 1 LSB, DNL < 0.5 LSB

## Next Steps

1. Run `run_full_code_sweep.py` to execute simulations
2. Review error values in the generated table
3. Check settling times meet specification
4. Calculate INL/DNL from results
5. Optimize design if needed

## Notes

- The testbench uses simplified control (MSB >= 16, LSB >= 32)
- For full bit-by-bit control, the testbench needs to be enhanced
- Current implementation tests key codes to verify functionality
- Full 2048-code sweep can be added later if needed
