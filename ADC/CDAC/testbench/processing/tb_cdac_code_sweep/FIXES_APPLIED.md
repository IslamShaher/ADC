# CDAC Code Sweep Testbench - Fixes Applied

## Summary
Fixed multiple issues in the CDAC code sweep testbench, but one critical issue remains.

## Fixes Applied

### 1. ✅ Fixed Control Logic
- Updated `run_full_code_sweep.py` to properly map codes to switch states
- Fixed code-to-switch mapping for split-capacitor CDAC

### 2. ✅ Fixed Switch Sizing
- Increased switch width from 10u to 20u
- Added multiplier m=4 for lower on-resistance

### 3. ✅ Fixed Duplicate Include
- Removed duplicate `tt_25` include that was causing parameter redefinition errors

### 4. ✅ Added Transmission Gates
- Added PMOS switches in parallel with NMOS for high-side switches
- This should allow full rail-to-rail switching (0V to Vdd)

### 5. ✅ Extended Simulation Time
- Increased simulation time from 5ns to 20ns to allow proper settling

## Remaining Issue

### ⚠️ MSB Switch Not Working
**Problem**: When `vmsb_ctrl = 1.0V` (HIGH), `vmsb_p_sw` should be ~1.0V but it's only 0.022V.

**Possible Causes**:
1. Switch resistance still too high despite sizing
2. Capacitor network creating voltage divider
3. Initial conditions preventing proper charging
4. PMOS model issue (pch_25 not working correctly)

**Diagnosis**:
- Control voltage is correct: `vmsb_ctrl = 1.0V`
- Switch node voltage is wrong: `vmsb_p_sw = 0.022V` (should be ~1.0V)
- LSB switch appears to work: `vlsb_p_sw = 0.446V` (close to Vcm = 0.5V)

**Next Steps**:
1. Check if PMOS model (pch_25) is correct
2. Verify switch connections in netlist
3. Check if capacitor network is preventing proper charging
4. Consider using ideal switches for testing, then replace with real switches

## Current Status
- Testbench structure: ✅ Correct
- Control logic: ✅ Fixed
- Switch sizing: ✅ Improved
- Switch operation: ❌ Still not working (MSB switch)

## Test Results
All codes produce similar output (~1.0-1.1 mV), indicating switches are not properly controlling the CDAC output.
