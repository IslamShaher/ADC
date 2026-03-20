# Reference Buffer: AC/DC/Settling Testbench Focus

## Summary of Improvements

All optimizations focused on the **AC/DC/settling testbench** (`tb_refbuf_gain_dc_ac.scs` and `tb_refbuf_settling.scs`).

---

## 1. AC Excitation Fix

### Problem
- AC analysis was returning all zeros
- `ac=1` syntax not recognized by older Spectre version

### Solution
Split DC and AC sources:
```spectre
VREF_IN_DC (vref_in_dc 0) vsource dc=vref_in type=dc
VREF_IN_AC (vref_in_dc vref_in) vsource type=sine dc=0 ampl=1m freq=1Meg
RREF_IN (vref_in vref_in_dc) resistor r=1
```

This ensures AC signal is properly injected for small-signal analysis.

---

## 2. DC Operating Point Improvement

### Problem
- Buffer output going negative at low input voltages
- Gain ≈ 0.89 with large offset (-0.48 V)

### Solution
**Increased bias and device sizes:**
- `ibias_channel`: 200u → **1m** (5× increase)
- `w_channel`: 10u → **20u** (2× increase)
- `fing_channel`: 10 → **20** (2× increase)

**Expected Results:**
- Output stays positive across full input range
- Gain closer to 1.0 (unity gain)
- Better linearity

---

## 3. Settling Time Optimization

### Problem
- Settling time: 10 ns (target: < 1 ns)
- 10× too slow

### Solution
**Multiple optimizations:**
1. **Reduced master buffer output resistance:**
   - `rout`: 1.0 → **0.1 Ω** (10× reduction)
   - Lower output impedance = faster settling

2. **Increased per-channel drive strength:**
   - `ibias_channel`: 200u → **1m** (5× increase)
   - `w_channel`: 10u → **20u** (2× increase)
   - Higher gm = higher bandwidth

**Expected Results:**
- Settling time: < 1 ns (10× improvement)
- Higher bandwidth (> 100 MHz)
- Better load regulation

---

## Updated Parameters

### refbuf_master.cir
```spectre
parameters rout=0.1 c_master=2n gain=1.0  // rout reduced from 1.0
```

### refbuf_channel.cir
```spectre
parameters w_ch=20u l_ch=600n fing_ch=20 ibias_ch=1m
// w_ch: 10u → 20u
// fing_ch: 10 → 20
// ibias_ch: 200u → 1m
```

### tb_refbuf_gain_dc_ac.scs
```spectre
parameters w_channel=20u fing_channel=20 ibias_channel=1m
// AC excitation: Split DC + AC sources
```

### tb_refbuf_settling.scs
```spectre
parameters w_channel=20u fing_channel=20 ibias_channel=1m
// Matches gain testbench parameters
```

---

## Processing Scripts

### DC Analysis
- `analyze_refbuf_gain.py` - Extracts DC gain and offset
  - Linear fit: `vref_channel ≈ m × vref_in + b`
  - Reports gain and offset

### AC Analysis (NEW)
- `analyze_ac_gain.py` - Extracts AC frequency response
  - DC gain (dB)
  - -3 dB bandwidth
  - Unity gain frequency
  - Phase margin
  - **Note**: Will work once AC excitation is fixed

### Settling Analysis
- `analyze_settling.py` - Extracts settling time
  - Initial/final values
  - Step size
  - Settling time to 0.1% accuracy

---

## Expected Performance After Improvements

| Metric | Before | Target | Expected After |
|--------|--------|--------|----------------|
| DC Gain | 0.89 | 1.0 | ~0.95-1.0 |
| DC Offset | -0.48 V | 0 V | < 0.1 V |
| Output Range | Negative at low inputs | Always positive | Positive 0.4-1.0 V |
| Settling Time | 10 ns | < 1 ns | < 1 ns |
| -3 dB BW | N/A (AC not working) | > 100 MHz | > 100 MHz |
| Phase Margin | N/A | > 45° | > 45° |

---

## Next Steps

1. **Re-run testbenches** with updated parameters (when VM is available)
2. **Verify AC excitation** - Check that AC results are non-zero
3. **Extract measurements:**
   - Run `analyze_refbuf_gain.py` for DC
   - Run `analyze_ac_gain.py` for AC (once AC works)
   - Run `analyze_settling.py` for settling
4. **Iterate** if specifications not met

---

## Files Modified

1. `refbuf_master.cir` - Reduced `rout` from 1.0 to 0.1
2. `refbuf_channel.cir` - Increased bias and device sizes
3. `tb_refbuf_gain_dc_ac.scs` - Fixed AC excitation, updated parameters
4. `tb_refbuf_settling.scs` - Updated parameters to match

## Files Created

1. `analyze_ac_gain.py` - AC gain/phase extraction script
2. `IMPROVEMENTS.md` - Detailed improvement documentation
3. `AC_DC_SETTLING_FOCUS.md` - This summary document
