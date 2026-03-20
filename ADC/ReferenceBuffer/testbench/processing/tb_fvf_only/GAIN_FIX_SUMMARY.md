# DC/AC Gain Fix Summary

## Current Status

### Problem
- **DC/AC Gain**: ~0.19 V/V (target: ~1.0 V/V)
- **Root Cause**: M3 is in triode (high gds, poor feedback)

### M3 Biasing Issue
- **M3 |VDS|**: 0.1172 V (too small)
- **M3 |VDSAT|**: 0.4764 V
- **Status**: M3 in triode (|VDS| < |VDSAT|)
- **Impact**: High gds (4433 μS), poor feedback, low gain

## Fix Strategy

### For M3 (PMOS): Source=VDD, Drain=VOUT
- **Saturation condition**: |VDS| = VDD - VOUT > |VDSAT|
- **Current**: VOUT too high (close to VDD), so |VDS| too small
- **Solution**: Lower VOUT to increase |VDS|

### Approaches to Lower VOUT:
1. **Reduce bias current** (Ibias): Lower current → lower VOUT
2. **Reduce device width** (W): Less current drive → lower VOUT  
3. **Increase channel length** (L): Higher resistance → lower VOUT

### Recommended Fix:
- **Reduce Ibias**: 600u → 400u (lowers VOUT)
- **Keep W=150u, L=1.5u** (maintain M2 performance)

## Next Steps

1. Apply fix: w_pmos=150u, l_pmos=1.5u, ibias=400u
2. Verify M3 gets into saturation
3. Check if gain improves
4. If not, try further reducing Ibias or adjusting device sizes
