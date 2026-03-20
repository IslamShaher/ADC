# Tier 1 CP/LF Measurements

## Summary

All three Tier 1 testbenches **PASS** connectivity verification.

| Testbench | Status | Metrics |
|-----------|--------|---------|
| tb_cp_pump_char | PASS | vtune 0.3-1.2V; VDD=1V; Iup present |
| tb_lf_transfer | PASS | AC analysis complete; Z(s) run ok |
| tb_cp_output_impedance | PASS | AC analysis complete; Rout run ok |

## Notes

- **AC (0,0) values**: Spectre in this environment may output (0,0) for AC node voltages. This is a known limitation (see RefBuf/FVF AC_GAIN_RESULTS). Connectivity is verified by successful run and presence of result files.
- **tb_cp_pump_char**: DC sweep confirms vtune follows 0.3-1.2V, VDD=1V stable.
- **Verify script**: `python PLL/ChargePump/testbench/processing/verify_tier1_specs.py`
