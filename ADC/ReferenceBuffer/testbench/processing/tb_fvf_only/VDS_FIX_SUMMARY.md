# FVF VDS Biasing Fix Summary

## Initial Problem

**M2 (PMOS Source Follower) had insufficient VDS:**
- VDS = -0.0242 V (too small!)
- VDSAT = -0.1279 V
- Margin = 0.1037 V (barely in saturation)
- **gm/gds = 0.25** ❌ (should be > 10)
- gds = 741.60 μS (very high!)
- **AC Gain = 0.19 V/V** (very low, should be ~1.0)

## Fixes Applied

### Fix 1: Increased Bias Current
- **Changed**: `ibias: 20u → 100u` (5× increase)
- **Result**: 
  - VDS increased to -0.1648 V
  - But M2 went into triode (margin = -0.0083 V)
  - gm/gds = 8.35 (still < 10)

### Fix 2: Increased Device Width
- **Changed**: `w_pmos: 45u → 90u` (2× increase)
- **Result**:
  - M2 back in saturation (margin = 0.0512 V) ✅
  - VDS = -0.0779 V
  - VDSAT = -0.1290 V
  - **gm/gds = 1.45** (still < 10, but improved)
  - gds = 747.87 μS (still high)

## Current Status

### M2 (PMOS Source Follower)
- ✅ **In saturation** (margin = 0.0512 V)
- ❌ **gm/gds = 1.45** (needs to be > 10)
- **VDS = -0.0779 V** (still relatively small)
- **gds = 747.87 μS** (still high, needs reduction)

### M3 (PMOS Device)
- ✅ In saturation (margin = 0.1952 V)
- ✅ **gm/gds = 55.55** (excellent!)
- M3 is properly biased

## Remaining Issue

M2 still has high gds (747.87 μS) despite being in saturation. This is because:
1. VDS is still relatively small (0.0779 V)
2. For PMOS, gds ∝ 1/VDS (channel length modulation)
3. Need larger VDS to reduce gds further

## Next Steps to Improve gm/gds

### Option 1: Further Increase Bias Current
- Try: `ibias = 200u` (2× current increase)
- Expected: Larger VDS, lower gds, higher gm/gds

### Option 2: Increase Channel Length
- Try: `l_pmos = 1.2u` (2× length)
- Expected: Lower gds (less channel length modulation), but may reduce gm

### Option 3: Combined Approach
- `ibias = 200u`
- `l_pmos = 0.9u` (1.5×)
- Expected: Best balance of VDS and gds reduction

## Parameters Summary

| Parameter | Initial | After Fix 1 | After Fix 2 | Target |
|-----------|---------|-------------|-------------|--------|
| ibias     | 20u     | 100u        | 100u        | 200u?  |
| w_pmos    | 45u     | 45u         | 90u         | 90u    |
| l_pmos    | 0.6u    | 0.6u        | 0.6u        | 0.9u?  |
| M2 VDS    | -0.0242 | -0.1648     | -0.0779     | > -0.15 |
| M2 gm/gds | 0.25    | 8.35        | 1.45        | > 10   |

## Files Modified

1. `ADC/ReferenceBuffer/fvf_only.cir`
   - `ibias=20u → 100u`
   - `w_pmos=45u → 90u`

2. `ADC/ReferenceBuffer/testbench/netlists/tb_fvf_only.scs`
   - `ibias=20u → 100u`
   - `w_pmos=45u → 90u`
