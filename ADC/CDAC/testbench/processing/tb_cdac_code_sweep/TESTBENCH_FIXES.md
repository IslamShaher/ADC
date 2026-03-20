# CDAC Code Sweep Testbench - Issues and Fixes

## Issues Found

### Issue 1: **Switch Control Logic is Too Simplified**

**Problem**: The control only checks `code_msb >= 16`, which means:
- Codes 0-1023: Always connects MSB to Vrefn
- Codes 1024-2047: Always connects MSB to Vrefp

This doesn't properly represent the code value. For a split-capacitor CDAC, the output should be proportional to the actual code, not just binary on/off.

**Current Logic**:
```python
msb_ctrl = 1.0 if code_msb >= 16 else 0.0  # Only tests one threshold
lsb_ctrl = 1.0 if code_lsb >= 32 else 0.0  # Only tests one threshold
```

**What's Wrong**: 
- Code 0: msb_ctrl=0, lsb_ctrl=0 → Output ≈ 0 ✓ (by accident)
- Code 1: msb_ctrl=0, lsb_ctrl=0 → Output ≈ 0 ✗ (should be ~0.977 mV)
- Code 1024: msb_ctrl=1, lsb_ctrl=0 → Should give high output, but doesn't

### Issue 2: **CDAC Structure - Capacitors Not Properly Connected**

**Current Structure**:
```
Vrefp/Vrefn ──[SW]── vmsb_p_sw ──[C_MSB]── voutp ──[C_BRIDGE]── vcmp_p_lsb ──[C_LSB]── vlsb_p_sw ──[SW]── Vrefp/Vcm
```

**Problem**: The LSB capacitor `C_LSB_P` is connected between `vlsb_p_sw` and `vcmp_p_lsb`, but `vlsb_p_sw` is a switch node that should connect to either Vrefp or Vcm. However, the capacitor is on the wrong side - it should be between the switch and the output, not between two nodes.

**Correct Structure for Split-Capacitor CDAC**:
```
Vrefp/Vrefn ──[SW]── vmsb_sw ──[C_MSB]── vout ──[C_BRIDGE]── vcmp ──[C_LSB]── vlsb_sw ──[SW]── Vrefp/Vcm
```

The issue is that `C_LSB_P` connects `vlsb_p_sw` to `vcmp_p_lsb`, but `vlsb_p_sw` should be the node that switches between Vrefp and Vcm. The capacitor should be between this switch node and the output.

### Issue 3: **Switch Node Names Don't Match Capacitor Connections**

Looking at the netlist:
- `C_MSB_P (vmsb_p_sw voutp 0)` - MSB cap: switch node to voutp ✓
- `C_LSB_P (vlsb_p_sw vcmp_p_lsb 0)` - LSB cap: switch node to vcmp_p_lsb ✓

This looks correct actually. The issue might be elsewhere.

### Issue 4: **Initial Conditions May Be Wrong**

```spectre
ic vcmp_p_lsb=vcm vcmp_n_lsb=vcm voutp=vcm voutn=vcm
```

For code = 0 (all switches to Vrefn/Vcm), the initial conditions should match the final state, but for other codes, they might be wrong.

### Issue 5: **Control Voltage Values**

For code = 1024 (MSB=16, LSB=0):
- `vmsb_ctrl = 1.0` → Should connect MSB to Vrefp
- `vlsb_ctrl = 0.0` → Should connect LSB to Vcm

But the output is still ~0.015 mV, which suggests the switches aren't working.

## Root Cause Analysis

The most likely issue is that **the simplified control logic doesn't properly represent the code**. The testbench treats the entire MSB array and LSB array as single units, but they should be controlled based on the actual code value, not just a threshold check.

For a proper CDAC:
- Each bit should control its own capacitor
- The output is a weighted sum: Vout = Σ(bits × weights)
- For split-capacitor: Vout = (MSB_code/32) × Vref_step + (LSB_code/64) × Vref_step/32

## Fixes Needed

1. **Fix Control Logic**: Map code value to proper switch states
2. **Verify Capacitor Connections**: Ensure capacitors are correctly connected
3. **Check Switch Operation**: Verify switches actually connect/disconnect
4. **Fix Initial Conditions**: Set based on code value
