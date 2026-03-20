# Reference Buffer: Common Mode and Gain Analysis

## Input Common Mode

### Current Testbench Settings
- **Input common mode (vref_in)**: **0.75 V** (nominal)
- **DC sweep range**: 0.4 V to 1.0 V
- **Supply**: VDD = 1.0 V, VSS = 0.0 V

### Common Mode Definition
The **common mode** is the DC voltage level at which the input signal is centered. For a single-ended source follower:
- **Common mode = vref_in (DC level)**
- In our case: **0.75 V** (mid-supply for 1.0 V supply)

---

## Does Common Mode Affect Gain?

### ✅ YES - Common Mode Significantly Affects Gain

For an **NMOS source follower**, the gain depends on:

### 1. **Body Effect**
The gain is reduced by body effect:
```
Gain = gm / (gm + gmb)
```
Where:
- `gm` = transconductance of source follower
- `gmb` = body transconductance (body effect)

**Body effect factor:**
```
gmb = γ × gm / (2√(2φF + VSB))
```
Where:
- `γ` = body effect coefficient (~0.3-0.5 for 65nm)
- `VSB` = source-to-bulk voltage = Vout (since bulk = VSS = 0)
- `2φF` = surface potential (~0.6-0.7 V)

### 2. **Threshold Voltage Variation**
As common mode (input voltage) changes:
- **VGS** changes → **gm** changes → **gain** changes
- **VSB** changes → **Vth** changes (body effect) → **gain** changes

### 3. **Gain Formula**
For NMOS source follower:
```
Gain ≈ gm / (gm + gmb + 1/ro_load)
```

**Simplified (if ro_load >> 1/gm):**
```
Gain ≈ gm / (gm + gmb) ≈ 1 / (1 + gmb/gm)
```

**gmb/gm ratio:**
```
gmb/gm = γ / (2√(2φF + VSB))
```

### 4. **Common Mode Dependence**

**Low common mode (e.g., 0.4 V):**
- VSB = Vout ≈ 0.2 V (low)
- Body effect: **Strong** (large gmb/gm)
- **Gain: Lower** (~0.85-0.90)

**Medium common mode (e.g., 0.75 V):**
- VSB = Vout ≈ 0.5 V (medium)
- Body effect: **Moderate**
- **Gain: Medium** (~0.90-0.95)

**High common mode (e.g., 1.0 V):**
- VSB = Vout ≈ 0.8 V (high)
- Body effect: **Weaker** (smaller gmb/gm)
- **Gain: Higher** (~0.92-0.96)

---

## Measured Gain vs Common Mode

### From DC Sweep Results
**Current measurement:**
- Gain = 0.4995 V/V (very low - may indicate bias issue)

**Expected behavior (if properly biased):**
| vref_in (Common Mode) | Expected Vout | Expected Gain | Body Effect |
|----------------------|--------------|---------------|-------------|
| 0.4 V | ~0.2-0.3 V | ~0.85-0.90 | Strong |
| 0.6 V | ~0.4-0.5 V | ~0.90-0.93 | Moderate |
| 0.75 V | ~0.6-0.65 V | ~0.92-0.95 | Moderate |
| 0.9 V | ~0.75-0.80 V | ~0.93-0.96 | Weak |
| 1.0 V | ~0.85-0.90 V | ~0.94-0.97 | Weak |

**Key observation:** Gain **increases** with common mode due to reduced body effect.

---

## Why Current Gain is Low (0.50)

The measured gain of **0.4995 V/V** is much lower than expected (~0.90). Possible causes:

1. **Bias current too low** - NMOS current sink may not be providing enough current
2. **Device sizing** - May need larger W/L for higher gm
3. **Operating point** - Buffer may be operating in weak inversion
4. **Bias circuit issue** - NMOS current mirror may not be working correctly

---

## Common Mode Range for ADC

### Typical ADC Reference Range
- **Minimum**: 0.5 V (half of 1.0 V supply)
- **Maximum**: 1.0 V (near supply)
- **Nominal**: 0.75 V (mid-range)

### Gain Variation Across Range
If gain varies from 0.90 to 0.96 across 0.5-1.0 V range:
- **Gain variation**: 6.7% (0.96/0.90 - 1)
- **Impact**: May cause INL/DNL errors in ADC
- **Solution**: Use FVF for more constant gain, or calibrate

---

## Recommendations

### 1. **Characterize Gain vs Common Mode**
Run DC sweep and plot gain vs vref_in to see variation

### 2. **Optimize for Target Common Mode**
- If using 0.75 V nominal, optimize bias for that point
- Ensure gain > 0.90 at nominal common mode

### 3. **Consider FVF for Constant Gain**
- FVF has more constant gain across common mode range
- Gain variation: ~1% vs ~6% for simple SF

### 4. **Fix Current Low Gain Issue**
- Increase bias current: `ibias_channel = 1m → 2-5m`
- Increase device width: `w_channel = 20u → 40-50u`
- Verify NMOS current sink is working correctly

---

## Summary

| Aspect | Simple Source Follower | FVF |
|--------|------------------------|-----|
| **Gain at 0.75V** | ~0.92-0.95 | ~0.98-0.99 |
| **Gain variation (0.5-1.0V)** | ~6% | ~1% |
| **Common mode sensitivity** | High (body effect) | Low (feedback) |
| **Gain vs common mode** | Increases with CM | More constant |

**Conclusion:** Common mode **significantly affects gain** in simple source followers due to body effect. FVF provides more constant gain across common mode range.
