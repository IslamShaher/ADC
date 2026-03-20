# CDAC Device Definition Fixes (Based on Old Runs)

## ✅ Fixed Based on VCO PDK Testbench Analysis

### 1. Include Sections - Fixed
**Before**:
```spectre
include ".../crn65gplus_2d5_lk_v1d0.scs" section=tt_rfrtmom  // ❌ Wrong
```

**After (matching VCO PDK)**:
```spectre
include ".../crn65gplus_2d5_lk_v1d0.scs" section=tt_rtmom    // ✅ Correct
include ".../crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmos_25  // ✅ Added
```

**Reference**: `VCO_CMOS_cross_coupled_tb_PDK.scs` lines 15-21

### 2. Transistor Stress Parameters - Added
**Before**:
```spectre
SW_MSB_P_HI (vrefp vmsb_p_sw vclk 0) nch_lvt l=l_switch w=w_switch m=1
```

**After (matching VCO PDK)**:
```spectre
SW_MSB_P_HI (vrefp vmsb_p_sw vclk 0) nch_lvt l=l_switch w=w_switch m=1 \
    sa=230.0n sb=230.0n sca=0 scb=0 scc=0
```

**Reference**: `VCO_CMOS_cross_coupled_tb_PDK.scs` lines 46-58
- **sa, sb**: Stress parameters for layout effects
- **sca, scb, scc**: Additional stress parameters
- These are standard in PDK netlists for accurate modeling

### 3. MOM Capacitor Syntax - Verified
**Current (Correct)**:
```spectre
C_MSB_P (vmsb_p_sw voutp 0) crtmom nv=nv_msb nh=nh_msb w=w_mom s=s_mom mf=1
```

**Reference**: `VCO_CMOS_cross_coupled_tb_PDK.scs` lines 71-73
- ✅ 3-terminal format: `(node1 node2 substrate)`
- ✅ Parameters: `nv`, `nh`, `w`, `s`, `mf`
- ✅ Substrate connected to ground (0)

### 4. Transistor Syntax - Verified
**Current (Correct)**:
```spectre
SW_MSB_P_HI (drain gate source bulk) nch_lvt l=60n w=10u m=1 \
    sa=230.0n sb=230.0n sca=0 scb=0 scc=0
```

**Reference**: `VCO_CMOS_cross_coupled_tb_PDK.scs` lines 54-58
- ✅ 4-terminal format: `(drain gate source bulk)`
- ✅ Parameters: `l`, `w`, `m`
- ✅ Stress parameters included

## Key Learnings from Old Runs

### From VCO PDK Testbench:
1. **Include Section**: Use `tt_rtmom` (not `tt_rfrtmom`) for MOM capacitors
2. **Stress Parameters**: Always include `sa=230.0n sb=230.0n sca=0 scb=0 scc=0` on transistors
3. **Device Format**: Follow exact pin order from PDK documentation
4. **Substrate Connection**: MOM capacitors need substrate terminal

### From PA Netlist:
1. **Transistor Format**: Complex layout parameters (ad, as, pd, ps, nrd, nrs) are auto-calculated
2. **Simple Format**: Can use just `l`, `w`, `m`, `nf` for basic simulations
3. **Stress Parameters**: Important for accurate modeling

## Current Status

✅ **All Device Definitions Match Old Runs**
- Include sections: Fixed to match VCO PDK format
- Transistor stress parameters: Added
- MOM capacitor syntax: Verified correct
- Simulation: Completing successfully (0 errors)

## Files Updated

- ✅ `ADC/CDAC/testbench/netlists/tb_cdac_settling.scs`
  - Fixed include sections
  - Added stress parameters to all nch_lvt switches
  - Verified MOM capacitor syntax

## Next Steps

1. ✅ Device definitions verified against old runs
2. ⏳ Verify actual capacitance values from MOM geometry
3. ⏳ Optimize switch sizing for settling time
4. ⏳ Update other testbenches with same fixes
