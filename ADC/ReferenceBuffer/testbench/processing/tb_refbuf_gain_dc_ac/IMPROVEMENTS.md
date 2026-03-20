# Reference Buffer AC/DC/Settling Testbench Improvements

## Changes Made

### 1. Fixed AC Excitation
**Problem**: AC analysis was showing all zeros because `ac=1` syntax doesn't work in older Spectre version.

**Solution**: 
- Split DC and AC sources:
  ```spectre
  VREF_IN_DC (vref_in_dc 0) vsource dc=vref_in type=dc
  VREF_IN_AC (vref_in_dc vref_in) vsource type=sine dc=0 ampl=1m freq=1Meg
  RREF_IN (vref_in vref_in_dc) resistor r=1
  ```
- This ensures AC signal is properly injected for small-signal analysis

### 2. Improved DC Operating Point
**Problem**: Buffer output was going negative at low input voltages.

**Solution**:
- Increased per-channel bias current: `ibias_ch = 200u → 1m` (5× increase)
- Increased device size: `w_ch = 10u → 20u`, `fing_ch = 10 → 20` (2× increase)
- This provides higher gm and better DC operating point

### 3. Optimized Settling Time
**Problem**: Settling time was 10 ns (target: < 1 ns).

**Solution**:
- Reduced master buffer output resistance: `rout = 1.0 → 0.1 Ω` (10× reduction)
- Increased per-channel bias current: `ibias_ch = 200u → 1m` (5× increase)
- Increased device width: `w_ch = 10u → 20u` (2× increase)
- These changes increase bandwidth and reduce output impedance

## Expected Improvements

### DC Gain
- **Before**: Gain ≈ 0.89, output goes negative at low inputs
- **After**: Should maintain positive output across full range, gain closer to 1.0

### AC Frequency Response
- **Before**: All zeros (AC not working)
- **After**: Should show proper frequency response with:
  - DC gain ≈ 0 dB (unity gain buffer)
  - -3 dB bandwidth > 100 MHz (for < 1 ns settling)
  - Phase margin > 45° (for stability)

### Settling Time
- **Before**: 10 ns (10× too slow)
- **After**: Should be < 1 ns with:
  - Higher bandwidth (from reduced rout and increased bias)
  - Lower output impedance (from larger devices and higher bias)

## Testbench Parameters Updated

### tb_refbuf_gain_dc_ac.scs
- `w_channel = 20u` (was 10u)
- `fing_channel = 20` (was 10)
- `ibias_channel = 1m` (was 200u)
- AC excitation: Split into DC + AC sources

### tb_refbuf_settling.scs
- `w_channel = 20u` (was 10u)
- `fing_channel = 20` (was 10)
- `ibias_channel = 1m` (was 2m, but now matches gain testbench)

### refbuf_master.cir
- `rout = 0.1` (was 1.0)

### refbuf_channel.cir
- `w_ch = 20u` (was 10u)
- `fing_ch = 20` (was 10)
- `ibias_ch = 1m` (was 200u)

## Next Steps

1. **Run testbenches** with updated parameters
2. **Verify AC excitation** is working (non-zero AC results)
3. **Check DC operating point** (all positive voltages)
4. **Measure settling time** (should be < 1 ns)
5. **Extract AC gain/phase** using `analyze_ac_gain.py`
6. **Iterate** if needed to meet all specifications

## Processing Scripts

- `analyze_refbuf_gain.py` - DC gain extraction (existing, works)
- `analyze_ac_gain.py` - AC gain/phase extraction (new, for when AC works)
- `analyze_settling.py` - Settling time (existing, works)
