# How Load Current is Applied and Measured

## Load Current Application

**The load current is NOT measured - it's APPLIED as a known current source.**

### In Testbench (`tb_fvf_settling.scs`):

```spectre
// Load current (step from 0 to 20 mA, simulating CDAC switching)
ILOAD (vout 0) isource type=pulse val0=iload_min val1=iload_max \
    period=20n width=10n rise=10p fall=10p

// Parameters
parameters iload_min=0 iload_max=20m  // 0 to 20 mA
```

**This creates a current source that:**
- Starts at 0 mA (val0=iload_min)
- Steps to 20 mA (val1=iload_max) 
- Rise time: 10 ps (very fast step)
- This simulates the CDAC switching current spike

### What We Save:

```spectre
save ILOAD:ids XFVF.M2:ids XFVF.M3:ids
```

- **ILOAD:ids**: The current through the load source (should be 20mA after step)
- **XFVF.M2:ids**: Current through M2 device
- **XFVF.M3:ids**: Current through M3 device

---

## What We Actually Measure

### Primary Measurement: Output Voltage Settling

We measure **vout** (output voltage) and calculate:
1. **Initial voltage**: Before load step (vout at t=0)
2. **Final voltage**: After settling (vout at steady state)
3. **Settling time**: Time to reach final value within 0.1% accuracy

### Secondary Measurements: Current Verification

We also extract device currents to verify:
- **M2 current**: How much current M2 is sourcing
- **M3 current**: How much current M3 is sourcing
- **Total sourced**: M2 + M3 current (should match load current)
- **ILOAD:ids**: Verify load current is actually 20mA

---

## Current Analysis

From the simulation results:
- **M2 current**: ~0 mA (M2 is not sourcing current - issue!)
- **M3 current**: ~12.96 mA (M3 is sourcing some current)
- **Total sourced**: ~12.96 mA (less than 20mA load!)
- **Load current**: 20 mA (applied)

**Problem**: Circuit is only sourcing 12.96 mA but load needs 20 mA
- **Result**: Output voltage drops because circuit cannot supply enough current
- **This is why settling time cannot be measured** - circuit is not in steady state

---

## Key Insight

**The load is a KNOWN INPUT (20mA pulse), not a measurement.**

**We measure:**
1. Output voltage response (primary)
2. Device currents (verification)
3. Load current (verification that it's actually 20mA)

**The settling time is calculated from the output voltage response to the known 20mA load step.**

---

## Why Settling Time Cannot Be Measured

**Current issue**: Circuit cannot source 20mA
- Load requires: 20 mA
- Circuit can source: ~13 mA (M3 only, M2 not contributing)
- **Mismatch**: 7 mA shortfall
- **Result**: Output voltage continuously drops (not settling)

**Solution**: Need to increase device sizes and bias current so circuit can source full 20mA load.
