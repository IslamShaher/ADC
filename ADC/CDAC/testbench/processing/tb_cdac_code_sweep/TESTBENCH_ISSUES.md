# CDAC Code Sweep Testbench Issues

## Problems Identified

### 1. **Switch Control Logic is Wrong**

**Issue**: NMOS switches need Vdd on gate to turn ON, but control logic is inverted.

**Current Behavior**:
- When `vmsb_ctrl = 0` (low):
  - `SW_MSB_P_HI` gate = 0V → **OFF** (should connect Vrefp)
  - `SW_MSB_P_LO` gate = vdd → **ON** (connects Vrefn)
  - Result: Always connected to Vrefn

- When `vmsb_ctrl = vdd` (high):
  - `SW_MSB_P_HI` gate = vdd → **ON** (connects Vrefp)
  - `SW_MSB_P_LO` gate = 0V → **OFF** (should connect Vrefn)
  - Result: Always connected to Vrefp

**Problem**: The switches are complementary but the control is wrong. Both switches should never be ON at the same time, but the current setup doesn't ensure this.

### 2. **Simplified Control Logic Doesn't Work**

**Issue**: The script uses `msb_ctrl = 1.0 if code_msb >= 16 else 0.0`, which only tests one bit position, not the full code range.

**For code = 0**:
- code_msb = 0, code_lsb = 0
- msb_ctrl = 0 → Always Vrefn
- lsb_ctrl = 0 → Always Vcm
- Result: Output ≈ 0 (correct for code 0, but by accident)

**For code = 1024**:
- code_msb = 16, code_lsb = 0
- msb_ctrl = 1.0 → Should connect to Vrefp
- lsb_ctrl = 0 → Always Vcm
- Result: Should give higher output, but doesn't

### 3. **Missing Proper Bit Control**

**Issue**: The testbench only controls MSB and LSB arrays as single units, not individual bits.

**What's needed**:
- For 5-bit MSB: Need 5 control signals (one per bit)
- For 6-bit LSB: Need 6 control signals (one per bit)
- Each bit should control whether its capacitor connects to Vrefp or Vrefn/Vcm

### 4. **Switch Configuration Issue**

**Current**:
```
SW_MSB_P_HI (vrefp vmsb_p_sw vmsb_ctrl 0) nch_lvt
SW_MSB_P_LO (vrefn vmsb_p_sw vmsb_ctrl_bar 0) nch_lvt
```

**Problem**: When `vmsb_ctrl = 0`:
- `SW_MSB_P_HI` is OFF (gate = 0)
- `SW_MSB_P_LO` is ON (gate = vdd)
- This works, but when `vmsb_ctrl = vdd`:
- `SW_MSB_P_HI` is ON (gate = vdd)
- `SW_MSB_P_LO` is OFF (gate = 0)
- This also works, BUT...

**The real issue**: The control voltage `vmsb_ctrl` is set based on `code_msb >= 16`, which only tests one threshold, not the actual code value.

### 5. **Output Node Issue**

**Issue**: The output is measured at `vcmp_p_lsb` and `vcmp_n_lsb`, but these are on the LSB side of the bridge capacitor. The actual CDAC output should be the differential voltage across the bridge.

**Current structure**:
```
Vrefp/Vrefn ── C_MSB ── voutp ── C_BRIDGE ── vcmp_p_lsb ── C_LSB ── Vcm
```

The measurement at `vcmp_p_lsb` is correct, but the initial conditions might be wrong.

## Solutions

### Fix 1: Correct Switch Control
- Ensure complementary switches work correctly
- Use proper control logic based on actual code bits

### Fix 2: Implement Proper Bit Control
- For each bit in MSB (5 bits), create individual control
- For each bit in LSB (6 bits), create individual control
- Or use a simplified approach that properly maps code to switch states

### Fix 3: Fix Control Voltage Logic
- Map code value to proper switch states
- For split-capacitor CDAC, the output depends on:
  - MSB array: weighted sum of MSB bits
  - LSB array: weighted sum of LSB bits
  - Bridge capacitor: couples the two arrays

### Fix 4: Verify Output Measurement
- Ensure we're measuring the correct nodes
- Check initial conditions are correct
