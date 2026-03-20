# CDAC Code Sweep Diagnostic

## Problem Identified

All codes are producing essentially the same output (~0.015 mV), indicating switches are not working.

## Root Cause Analysis

### Issue 1: Switch Control Logic
The control voltages are being set correctly (vmsb_ctrl, vlsb_ctrl), but the switches may not be connecting properly.

### Issue 2: Testbench Structure Limitation
The testbench uses **single capacitors** for MSB and LSB arrays, not individual bit capacitors. This means:
- We can't properly represent all 2048 codes
- We can only test a few switch states (MSB on/off, LSB on/off)
- The output won't scale linearly with code

### Issue 3: Switch Operation
For NMOS switches:
- Gate = 0V → OFF (high resistance)
- Gate = Vdd → ON (low resistance)

When `vmsb_ctrl = 1.0` (Vdd):
- `SW_MSB_P_HI` gate = Vdd → Should be ON → Should connect Vrefp to vmsb_p_sw
- `SW_MSB_P_LO` gate = 0V → Should be OFF

But the output is still ~0, suggesting switches aren't working.

## Possible Causes

1. **Switch sizing**: Switches might be too small (w=10u, l=60n)
2. **DC path**: Floating nodes might prevent proper operation
3. **Initial conditions**: Wrong initial conditions might prevent settling
4. **Control voltage**: Control voltages might not be reaching switches properly

## Next Steps to Fix

1. Verify switch node voltages in simulation
2. Check if switches are actually ON/OFF
3. Verify capacitor connections
4. Fix control logic if needed
5. Add proper DC biasing if needed
