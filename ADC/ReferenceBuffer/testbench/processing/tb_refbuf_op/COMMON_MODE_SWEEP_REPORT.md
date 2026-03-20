# Reference Buffer Biasing Analysis - Common Mode Sweep (0V to 1V)

## Analysis Summary

**Sweep Range:** vref_in from 0V to 1V in 100mV steps (11 points)

---

## Device Status Across Common Mode Range

### ✅ MN_CH (Source Follower) - EXCELLENT
**Status:** ✅ All common modes pass (gm/gds > 10)

| Common Mode | VDS (V) | VDSAT (V) | Margin (V) | gm/gds | Status |
|-------------|---------|-----------|------------|--------|--------|
| 0.0 V | 0.9999 | 0.0414 | +0.9585 | **131.05** | ✅ OK |
| 0.5 V | 0.8831 | 0.0951 | +0.7879 | **95.07** | ✅ OK |
| 0.75 V | ~0.72 | ~0.11 | +0.61 | **~78** | ✅ OK |
| 1.0 V | 0.4519 | 0.1137 | +0.3382 | **58.89** | ✅ OK |

**Key Observations:**
- Excellent biasing across entire range
- gm/gds decreases with common mode (131 → 59) but stays well above 10
- VDS margin is always positive and large
- **No biasing issues**

---

### ❌ MN_BIAS (Bottom of Cascode) - CRITICAL FAILURE
**Status:** ❌ FAILS at ALL common modes (gm/gds < 10)

| Common Mode | VDS (V) | VDSAT (V) | Margin (V) | gm/gds | Status |
|-------------|---------|-----------|------------|--------|--------|
| 0.0 V | 0.0001 | 0.5521 | **-0.5520** | **0.00** | ❌ FAIL |
| 0.5 V | 0.0199 | 0.5518 | **-0.5318** | **0.02** | ❌ FAIL |
| 0.75 V | ~0.025 | ~0.552 | **-0.527** | **~0.03** | ❌ FAIL |
| 1.0 V | 0.0263 | 0.5517 | **-0.5254** | **0.03** | ❌ FAIL |

**Key Observations:**
- **VDS < VDSAT at ALL common modes** → Device in triode region
- VDS is extremely low (0.0001-0.0263 V)
- VDSAT is high (~0.55 V) due to small device size and high gate voltage
- gm/gds is essentially zero (0.00-0.03)
- **Critical biasing issue across entire range**

**Root Cause:**
- Cascode node voltage (vref_ch_cascode) is too low
- Bottom device cannot achieve VDS > VDSAT with such low voltage
- This is a fundamental limitation of the cascode structure with low output voltage

---

### ⚠️ MN_CASCODE (Top of Cascode) - CONDITIONAL
**Status:** ❌ FAILS at low common modes (0-0.6V), ✅ OK at high common modes (0.7-1.0V)

| Common Mode | VDS (V) | VDSAT (V) | Margin (V) | gm/gds | Status |
|-------------|---------|-----------|------------|--------|--------|
| 0.0 V | 0.0000 | 0.1776 | **-0.1776** | **0.00** | ❌ FAIL |
| 0.5 V | 0.0970 | 0.1620 | **-0.0650** | **1.29** | ❌ FAIL |
| 0.6 V | 0.1712 | 0.1589 | **+0.0123** | **8.18** | ❌ FAIL (just below 10) |
| 0.7 V | 0.2570 | 0.1581 | +0.0989 | **28.26** | ✅ OK |
| 0.75 V | ~0.30 | ~0.158 | +0.14 | **~35** | ✅ OK |
| 1.0 V | 0.5218 | 0.1571 | +0.3647 | **52.12** | ✅ OK |

**Key Observations:**
- **Transition point:** CM ≈ 0.6-0.7V
- At CM < 0.6V: Device in triode (VDS < VDSAT)
- At CM ≥ 0.7V: Device in saturation (VDS > VDSAT)
- gm/gds improves dramatically at higher common modes (0.00 → 52.12)
- **Works well at high common modes, fails at low common modes**

---

### ✅ MN_BIAS_REF (Bias Reference) - EXCELLENT
**Status:** ✅ All common modes pass (gm/gds > 10)

| Common Mode | VDS (V) | VDSAT (V) | Margin (V) | gm/gds | Status |
|-------------|---------|-----------|------------|--------|--------|
| All (0-1V) | 0.9560 | 0.5467 | +0.4094 | **24.27** | ✅ OK |

**Key Observations:**
- Constant across entire common mode range (diode-connected)
- Excellent biasing (gm/gds = 24.27)
- **No issues**

---

## Critical Findings

### 1. Common Mode Dependency
- **Low CM (0-0.6V):** Both cascode devices fail (MN_BIAS and MN_CASCODE)
- **High CM (0.7-1.0V):** Cascode device (MN_CASCODE) works, but bottom device (MN_BIAS) still fails
- **Source follower (MN_CH):** Works excellently across entire range

### 2. Worst Case Operating Points
- **MN_BIAS:** Worst at all common modes (gm/gds = 0.00-0.03)
- **MN_CASCODE:** Worst at CM = 0.0V (gm/gds = 0.00)
- **MN_CH:** Best at CM = 0.0V (gm/gds = 131.05)

### 3. Operating Range
- **Functional range for cascode:** CM ≥ 0.7V (MN_CASCODE in saturation)
- **Non-functional range:** CM < 0.6V (both cascode devices in triode)
- **Target common mode:** 0.75V (nominal) → MN_CASCODE works, MN_BIAS fails

---

## Recommendations

### Option 1: Accept Limited Common Mode Range
**If ADC only uses CM = 0.5-1.0V:**
- MN_CASCODE works at CM ≥ 0.7V
- MN_CH works excellently across entire range
- Accept that MN_BIAS is in triode (may still function)

### Option 2: Switch to PMOS Current Source
**Replace NMOS cascode sink with PMOS current source:**
- PMOS: VDS = VDD - vref_channel (higher, easier to satisfy VDS > VDSAT)
- Should work better at low common modes
- Better biasing across entire range

### Option 3: Optimize Cascode Further
- Adjust cascode bias voltage based on common mode
- Use adaptive biasing
- Optimize device sizing

### Option 4: Use Simple Current Sink (No Cascode)
- Accept triode operation
- Focus on source follower biasing (already excellent)
- Simpler design

---

## Impact on Buffer Performance

### DC Gain
- **Current:** ~0.69 V/V (at CM = 0.75V)
- **Target:** ~0.90-0.95 V/V
- **Issue:** Low gain due to poor current sink biasing

### Operating Range
- **Functional:** CM = 0.7-1.0V (cascode device works)
- **Marginal:** CM = 0.5-0.7V (cascode device near threshold)
- **Non-functional:** CM < 0.5V (both cascode devices in triode)

---

## Conclusion

**Current Status:**
- ✅ Source follower: Excellent biasing across entire range
- ⚠️ Cascode device: Works at high CM (≥0.7V), fails at low CM (<0.6V)
- ❌ Bottom device: Fails at all common modes

**Recommendation:**
- **For CM = 0.5-1.0V operation:** Current design may be acceptable if gain (0.69) is sufficient
- **For full 0-1V range:** Switch to PMOS current source or optimize cascode further
- **For best performance:** Implement PMOS current source for better biasing across entire range

---

## Files Generated

1. `op_sweep_analysis.txt` - Detailed tabular results
2. `COMMON_MODE_SWEEP_REPORT.md` - This summary report
