# FVF Circuit Optimization Report

## Summary

Tested 11 optimization options.

## Top Results

| Option | l_pmos | w_pmos | ibias | M2 gm/gds | M2 margin | Status |
|--------|--------|--------|-------|-----------|-----------|--------|
| Baseline | 0.9u | 180u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt1a_l1.2u | 1.2u | 180u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt1b_l1.5u | 1.5u | 180u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt1c_l2.0u | 2.0u | 180u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt2a_ib300u | 0.9u | 180u | 300u | 3.49 | 0.0237 | ❌ FAIL |
| Opt2b_ib400u | 0.9u | 180u | 400u | 3.49 | 0.0237 | ❌ FAIL |
| Opt3a_w120u | 0.9u | 120u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt3b_w150u | 0.9u | 150u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt3c_w240u | 0.9u | 240u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt5_balanced | 1.2u | 150u | 200u | 3.49 | 0.0237 | ❌ FAIL |
| Opt6_combined | 1.5u | 150u | 250u | 3.49 | 0.0237 | ❌ FAIL |

## Best Option

- **Name**: Baseline
- **Parameters**: l_pmos=0.9u, w_pmos=180u, ibias=200u
- **M2 gm/gds**: 3.49 ❌ (still below 10)
