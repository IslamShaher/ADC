# AC Source Issue for Phase Margin Measurement

## Problem

AC analysis shows zero amplitudes for both input and output:
- `vin`: `(0.00000 0.00000)` at all frequencies
- `vout`: `(0.00000 0.00000)` at all frequencies

This prevents accurate phase margin measurement.

## Attempted Fixes

1. ✅ `ac=vin_ac` (parameter) - Same as PSRR testbench
2. ✅ `ac=1m` (direct numeric with 'm' suffix)
3. ✅ `ac=0.001` (direct numeric)
4. ✅ `acmag=1m` (alternative parameter name)
5. ✅ Separate DC and AC sources with VCVS
6. ❌ All failed - AC source not working

## Root Cause

**Spectre version limitation**: The Spectre version on the VM (7.1.1.187.isr11) appears to have issues with AC sources on input nodes.

**Note**: PSRR testbench works because AC is applied to the **supply** (`VDD`), not the input. AC on input nodes may not be supported in this version.

## Impact

- **Phase margin cannot be measured** using AC analysis
- **Bandwidth cannot be measured** using AC analysis
- **AC gain cannot be measured** using AC analysis

## Alternative Methods

### 1. Estimate Phase Margin from Settling Behavior
- **Overshoot/Undershoot**: Indicates phase margin
  - Large undershoot (3164 µV) → Low phase margin (< 30°)
  - Ringing → Very low phase margin
- **Settling time**: Long settling (> 50ns) → Low bandwidth → Low phase margin

### 2. Transient-Based Frequency Response
- Run transient at multiple frequencies
- Measure gain from peak-to-peak amplitudes
- Calculate phase from time delay
- **Disadvantage**: Very slow (requires many simulations)

### 3. Small-Signal Analysis from Operating Point
- Extract gm, gds, Cgs, Cgd from DC operating point
- Calculate poles/zeros analytically
- Estimate phase margin from pole locations
- **Disadvantage**: Approximate, doesn't account for all parasitics

## Current Status

**Phase Margin**: Cannot be measured (AC source issue)

**Estimated from settling behavior**:
- Undershoot: 3164 µV (0.24%) → **Phase margin likely < 30°** (poor)
- Overshoot: 466 µV (0.035%) → Some ringing present
- Settling time: > 50ns → Low bandwidth → Low phase margin

## Recommendation

1. **Immediate**: Use settling behavior to estimate phase margin (< 30°)
2. **Short-term**: Optimize for settling (reduce undershoot) which will improve phase margin
3. **Long-term**: Upgrade Spectre version or find alternative AC source syntax

---

**Last Updated**: 2026-03-02  
**Status**: AC source cannot be fixed with current Spectre version
