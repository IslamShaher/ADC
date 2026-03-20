# Reference Buffer AC/DC/Settling Testbench Results

## Summary

Focus on **AC/DC/settling testbench** improvements and results.

---

## Current Status

### ✅ Completed Improvements

1. **DC Operating Point** - Partially improved
   - Increased bias: `ibias_channel = 200u → 1m` (5×)
   - Increased device size: `w_channel = 20u`, `fing_channel = 20` (2×)
   - Output now positive at nominal input (0.75 V): **0.054 V**

2. **Settling Time** - Measured
   - Current settling time: **10 ns** (still needs improvement)
   - Target: < 1 ns
   - Reduced `rout = 1.0 → 0.1 Ω` (10× reduction)

3. **Testbench Structure** - Fixed
   - AC source syntax corrected (though still not working in older Spectre)
   - DC sweep working correctly
   - Transient analysis working correctly

### ⚠️ Issues Remaining

1. **AC Excitation** - Not working
   - AC analysis returns all zeros
   - Tried multiple syntaxes: `ac=1m`, `acmag=1`, separate AC source
   - Older Spectre version may not support AC parameter on vsource
   - **Workaround**: Use transient analysis for frequency response instead

2. **DC Gain** - Still low
   - Current gain: **0.8812** (target: ~1.0)
   - Large offset: **-0.6064 V**
   - Output goes negative at low inputs (0.4 V → -0.253 V)
   - Need to further increase bias or adjust topology

3. **Settling Time** - Still too slow
   - Current: **10 ns** (target: < 1 ns)
   - Need to further optimize bandwidth

---

## Current Measurements

### DC Transfer Characteristic
```
Gain (m):  0.8812
Offset (b): -0.6064 V
Transfer: vref_channel ≈ 0.8812 × vref_in - 0.6064

At vref_in = 0.400 V → vref_channel = -0.253 V  (negative!)
At vref_in = 0.750 V → vref_channel = 0.054 V   (positive ✓)
At vref_in = 1.000 V → vref_channel = 0.275 V   (positive ✓)
```

**Issues:**
- Output negative at low inputs (0.4 V)
- Gain < 1.0 (lossy)
- Large negative offset

### Settling Time
```
Initial value: 0.054216 V
Final value: -0.112973 V
Step size: 0.167189 V
Settling time (0.1%): 10.000 ns
```

**Issues:**
- Settling time 10× too slow (target: < 1 ns)
- Output goes negative after load step
- Need higher bandwidth

### AC Frequency Response
```
Status: AC excitation not working
All AC amplitudes are zero
```

**Issue:**
- Older Spectre version doesn't recognize `ac=` parameter
- Need alternative approach for frequency response

---

## Parameter Changes Made

### refbuf_master.cir
```spectre
parameters rout=0.1 c_master=2n gain=1.0
// rout: 1.0 → 0.1 Ω (10× reduction for faster settling)
```

### refbuf_channel.cir
```spectre
parameters w_ch=20u l_ch=600n fing_ch=20 ibias_ch=1m
// w_ch: 10u → 20u (2× increase)
// fing_ch: 10 → 20 (2× increase)
// ibias_ch: 200u → 1m (5× increase)
```

### tb_refbuf_gain_dc_ac.scs
```spectre
parameters w_channel=20u fing_channel=20 ibias_channel=1m
VREF_IN (vref_in 0) vsource dc=vref_in type=dc ac=1m
```

### tb_refbuf_settling.scs
```spectre
parameters w_channel=20u fing_channel=20 ibias_channel=1m
```

---

## Next Steps to Improve

### 1. Fix DC Operating Point
**Problem**: Output negative at low inputs, large offset

**Solutions to try:**
- Further increase bias: `ibias_channel = 1m → 2m` or higher
- Adjust source follower topology (maybe PMOS instead of NMOS?)
- Add level shifting or different biasing scheme
- Check if gate voltage is too low for proper operation

### 2. Improve Settling Time
**Problem**: 10 ns settling (target: < 1 ns)

**Solutions to try:**
- Further reduce `rout` in master buffer: `0.1 → 0.01 Ω`
- Increase bias further: `ibias_channel = 1m → 2m` or `5m`
- Increase device width: `w_channel = 20u → 40u` or `50u`
- Reduce load capacitance if possible
- Optimize master buffer bandwidth

### 3. AC Frequency Response
**Problem**: AC analysis not working

**Alternative approaches:**
- Use transient analysis with sine wave input
- Measure settling time to estimate bandwidth
- Use step response to extract frequency response
- Try different AC source syntax (may need VCVS approach)

---

## Performance Targets vs. Current

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| DC Gain | ~1.0 | 0.8812 | ❌ Too low |
| DC Offset | < 0.1 V | -0.6064 V | ❌ Too large |
| Output Range | 0.4-1.0 V positive | Negative at 0.4 V | ❌ Fails at low end |
| Settling Time | < 1 ns | 10 ns | ❌ 10× too slow |
| AC Bandwidth | > 100 MHz | N/A (AC not working) | ⚠️ Cannot measure |
| Phase Margin | > 45° | N/A | ⚠️ Cannot measure |

---

## Files Modified

1. `refbuf_master.cir` - Reduced `rout` to 0.1 Ω
2. `refbuf_channel.cir` - Increased bias and device sizes
3. `tb_refbuf_gain_dc_ac.scs` - Fixed AC source syntax, updated parameters
4. `tb_refbuf_settling.scs` - Updated parameters

## Processing Scripts

1. `analyze_refbuf_gain.py` - DC gain extraction ✅ Working
2. `analyze_ac_gain.py` - AC gain extraction ⚠️ Ready but AC not working
3. `analyze_settling.py` - Settling time extraction ✅ Working

---

## Recommendations

1. **Immediate**: Further increase bias current to improve DC operating point
2. **Immediate**: Further optimize settling by reducing `rout` and increasing bias
3. **Short-term**: Use transient analysis for frequency response instead of AC
4. **Long-term**: Consider transistor-level master buffer design for better control
