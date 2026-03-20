# CDAC Code Sweep Analysis

## Purpose
Analyze DC output and settling time for different CDAC codes to verify linearity and performance.

## Test Codes
Testing key codes for 11-bit CDAC (0-2047):
- **0**: All zeros (minimum)
- **1**: LSB only
- **16, 32, 64, 128, 256, 512**: Power-of-2 codes (individual bit tests)
- **1024**: MSB only
- **2047**: All ones (maximum)

## Expected Output Formula

For split-capacitor CDAC (5+6 bits):
```
Vout_diff = (Code / 2048) × (Vrefp - Vrefn) × 2
Vout_single = Vcm + (Code / 2048) × (Vrefp - Vrefn)

Where:
- Code: 0 to 2047 (11-bit)
- Vrefp = 1.0 V
- Vrefn = 0.0 V
- Vcm = 0.5 V
- Differential output = 2× single-ended (differential)
```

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

## LSB Calculation
- Full scale: 2000 mV (differential)
- LSB = 2000 / 2048 = 0.977 mV

## Measurements to Extract

1. **DC Output**: Steady-state differential output voltage
2. **Settling Time**: Time to reach within 0.1% of final value
3. **Error**: Difference between simulated and expected
4. **Linearity**: INL and DNL calculation

## Files

- **Netlist**: `tb_cdac_code_sweep.scs`
- **Analysis Script**: `analyze_cdac_codes.py`
- **Results CSV**: `cdac_code_analysis.csv`
- **Plots**: `cdac_code_analysis.png/pdf`

## Next Steps

1. Run simulations for each code
2. Extract DC outputs from simulation results
3. Measure settling time for each code
4. Calculate INL/DNL
5. Compare with expected values
6. Generate comprehensive table with all metrics
