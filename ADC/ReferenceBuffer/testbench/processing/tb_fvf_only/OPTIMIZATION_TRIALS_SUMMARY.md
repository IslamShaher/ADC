# FVF Optimization Trials - Summary

## Status

Optimization trials are running, but there's an issue with extracting metrics from results. The simulations are completing successfully, but the results extraction is failing.

## Issue Identified

The results directory is being cleared before each run, but the results aren't being found after the simulation completes. This could be because:

1. Results are copied to a different location than expected
2. Results copying from VM is failing silently
3. File system timing issues

## Current Approach

The optimization script:
1. ✅ Clears old results
2. ✅ Updates parameters correctly
3. ✅ Runs simulations successfully
4. ❌ Cannot extract metrics (results not found)

## Next Steps

1. **Manual verification**: Run a single simulation manually and check where results are saved
2. **Fix result path**: Update the script to look in the correct location
3. **Direct analysis**: Run analysis script directly after each simulation instead of relying on file system

## Optimization Options Planned

19 different parameter combinations:
- Channel length: 0.9u, 1.2u, 1.5u, 2.0u, 2.5u, 3.0u, 4.0u
- Width: 120u, 150u, 180u, 240u, 300u
- Bias current: 200u, 250u, 300u, 400u, 500u
- Combined approaches

## Expected Improvements

- **M2 gm/gds**: Currently 3.49, target > 10
- **DC gain**: Should improve with better biasing
- **Operating point**: Better VDS margins, saturation

## Recommendation

Since the automated extraction is having issues, we should:
1. Run a few key optimizations manually
2. Compare results directly
3. Identify the best configuration
4. Document findings
