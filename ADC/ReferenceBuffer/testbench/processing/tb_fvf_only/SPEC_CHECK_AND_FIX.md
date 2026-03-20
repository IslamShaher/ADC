# FVF Block Specification Check and Fix Plan

## Reference Buffer Specifications (from design doc)

### Per-Channel Buffer (FVF) Key Specs:
| Parameter | Target | Current | Status | Priority |
|-----------|--------|---------|--------|----------|
| **DC Gain** | ~1.0 V/V | TBD | ❓ | High |
| **AC Gain (low freq)** | ~1.0 V/V | 0.19 V/V | ❌ FAIL | High |
| **Bandwidth (-3dB)** | > 500 MHz | 4.41 MHz | ❌ FAIL | High |
| **M2 gm/gds** | > 10 | TBD | ❓ | Medium |
| **M2 Saturation** | Margin > 0 | TBD | ❓ | **HIGHEST** |
| **M3 gm/gds** | > 10 | TBD | ❓ | Medium |
| **M3 Saturation** | Margin > 0 | TBD | ❓ | Medium |
| **Output Impedance** | < 10 Ω | TBD | ❓ | Medium |
| **Settling Time** | < 1 ns | TBD | ❓ | High |

## Fix Priority Order (Easiest First)

### 1. **M2 Operating Point (Saturation)** - EASIEST ⭐
**Problem**: M2 is in triode (margin < 0)
**Impact**: Low gm/gds, poor performance
**Fix**: Adjust biasing to ensure M2 in saturation
**Why Easiest**: Just parameter adjustment, no topology change

### 2. **DC Gain** - EASY
**Problem**: DC gain < 1.0 V/V
**Impact**: Signal loss
**Fix**: Improve biasing, ensure proper operation
**Why Easy**: Related to operating point fix

### 3. **AC Gain** - MEDIUM
**Problem**: AC gain = 0.19 V/V (should be ~1.0)
**Impact**: Severe signal loss
**Fix**: Fix operating point first, then optimize
**Why Medium**: Depends on operating point

### 4. **Bandwidth** - HARDER
**Problem**: 4.41 MHz (target > 500 MHz)
**Impact**: Slow settling
**Fix**: Increase bias current, optimize device sizes
**Why Harder**: Requires careful optimization

### 5. **M2 gm/gds** - MEDIUM
**Problem**: Currently low (target > 10)
**Impact**: Poor output impedance
**Fix**: Improve VDS, optimize device sizes
**Why Medium**: Related to operating point

## Action Plan: Fix M2 Saturation First

This is the easiest and most fundamental issue to fix.
