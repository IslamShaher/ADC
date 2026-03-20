# FVF Settling Time Optimization Summary

## Target Specification
**Settling Time: < 1 ns** (from interleaved ADC requirement)

**Context**: After CDAC switching causes 10-20 mA current spike, reference buffer must settle within 1 ns to 0.1% accuracy.

---

## Current Status

### Initial Parameters (Before Optimization)
- `w_pmos = 200u`
- `l_pmos = 2.0u`
- `ibias = 180u`
- **Settling Time**: Not yet measured (needs simulation)

### Optimized Parameters (After First Optimization)
- `w_pmos = 250u` (increased from 200u)
- `l_pmos = 2.0u` (kept same)
- `ibias = 300u` (increased from 180u)
- **Expected Settling**: ~1.75 ns (may need further optimization)

---

## Settling Time Theory

### Formula
```
τ = Rout × Cload
Settling to 0.1% ≈ 7τ = 7 × Rout × Cload
```

### Target Calculation
For **< 1 ns settling**:
```
7τ < 1 ns
τ < 143 ps
Rout × Cload < 143 ps
```

### With Decoupling Capacitor
**Local decoupling (200pF)** provides charge reservoir:
- Initial current spike supplied by decap (fast response)
- Buffer replenishes decap (slower, but sufficient)
- **Effective Cload reduced** for initial settling

**Revised target**:
- Without decap: Rout × 50pF < 143 ps → Rout < 2.86 Ω
- With decap: Rout × 20pF < 143 ps → Rout < 7.15 Ω (more achievable)

---

## Optimization Strategy

### Parameter Effects on Rout

| Parameter | Effect on Rout | Sensitivity | Strategy |
|-----------|----------------|-------------|----------|
| **ibias** | **STRONG** ⬇️ | **HIGH** | Increase ibias → higher gm → lower Rout |
| **w_pmos** | Moderate ⬇️ | Medium | Increase width → higher gm → lower Rout |
| **l_pmos** | Weak ⬆️ | Low | Keep at 2.0u (needed for gm/gds) |

### Optimization Plan

#### Step 1: Increase Bias Current (ibias)
- **Current**: 180u
- **Target**: 300u-400u
- **Effect**: Reduces Rout significantly
- **Trade-off**: Higher power consumption

#### Step 2: Increase Device Width (w_pmos)
- **Current**: 200u
- **Target**: 250u-300u
- **Effect**: Reduces Rout moderately
- **Trade-off**: More area

#### Step 3: Keep Length (l_pmos)
- **Current**: 2.0u
- **Keep**: 2.0u
- **Reason**: Needed for good gm/gds ratio (> 10)
- **Trade-off**: Slightly higher Rout, but acceptable

#### Step 4: Ensure Decoupling
- **Local decoupling**: 200pF (critical!)
- **Effect**: Reduces effective Cload for initial settling
- **Benefit**: Fast initial response from decap charge

---

## Parameter Sweep Plan

### Configuration 1: Moderate Increase
- `w_pmos = 250u`, `l_pmos = 2.0u`, `ibias = 300u`
- **Expected Rout**: ~5 Ω
- **Expected τ**: 5Ω × 50pF = 250 ps
- **Expected Settling**: 7τ = 1.75 ns (may be too slow)

### Configuration 2: Higher Bias
- `w_pmos = 250u`, `l_pmos = 2.0u`, `ibias = 400u`
- **Expected Rout**: ~3-4 Ω
- **Expected τ**: 3.5Ω × 50pF = 175 ps
- **Expected Settling**: 7τ = 1.23 ns (close, may need more)

### Configuration 3: Higher Bias + Wider
- `w_pmos = 300u`, `l_pmos = 2.0u`, `ibias = 400u`
- **Expected Rout**: ~2-3 Ω
- **Expected τ**: 2.5Ω × 50pF = 125 ps
- **Expected Settling**: 7τ = 875 ps (< 1 ns ✅)

### Configuration 4: Maximum (if needed)
- `w_pmos = 350u`, `l_pmos = 2.0u`, `ibias = 500u`
- **Expected Rout**: ~1.5-2 Ω
- **Expected τ**: 1.75Ω × 50pF = 87.5 ps
- **Expected Settling**: 7τ = 612 ps (< 1 ns ✅)

---

## Key Insights

### 1. Decoupling is Critical
- **200pF local decoupling** provides fast initial response
- Decap supplies initial current spike (fast)
- Buffer replenishes decap (slower, but sufficient)
- **Without decap**: Very difficult to achieve < 1 ns
- **With decap**: More achievable with moderate Rout

### 2. Rout Must Be Low
- **Target Rout**: < 3-5 Ω for < 1 ns settling
- **Achieved by**: High ibias + wide devices
- **Trade-off**: Higher power consumption

### 3. Balance with Other Specs
- Higher ibias → Better settling, but more power
- Wider devices → Better settling, but more area
- Keep length at 2.0u → Maintains gm/gds > 10

---

## Next Steps

1. **Run settling simulation** with current parameters (w=250u, l=2.0u, ib=300u)
2. **Measure actual settling time**
3. **If > 1 ns**: Increase ibias to 400u
4. **If still > 1 ns**: Increase width to 300u
5. **If still > 1 ns**: Increase ibias to 500u
6. **Verify**: All other specs still pass (saturation, gm/gds)

---

## Files Created

1. **tb_fvf_settling.scs**: Settling time testbench
   - Load step: 0 → 20 mA (simulating CDAC switching)
   - Local decoupling: 200pF
   - High resolution: 1 ps step

2. **analyze_fvf_settling.py**: Settling time analysis script
   - Extracts settling time from transient
   - Checks against < 1 ns target

3. **optimize_settling.py**: Optimization strategy script
   - Documents optimization approach

4. **fix_settling_simple.py**: Simple parameter update script
   - Updates parameters for settling optimization

---

**Last Updated**: 2026-03-01  
**Status**: Parameters updated, simulation needed to verify
