# CDAC Testbench Updated to Use PDK Components

## ✅ Changes Made

### 1. Capacitors: IDEAL → PDK MOM
**Before (Ideal)**:
```spectre
C_MSB_P (vref_msb_p voutp) capacitor c=c_msb
```

**After (PDK MOM)**:
```spectre
C_MSB_P (vrefp voutp 0) crtmom nv=32 nh=32 w=0.14u s=0.14u mf=1
```

**Benefits**:
- ✅ Realistic parasitics
- ✅ Process variation modeling
- ✅ Matching characteristics
- ✅ Automatic capacitance calculation from geometry

### 2. Switches: Ideal Resistors → nch_lvt Transistors
**Before (Ideal)**:
```spectre
R_SW_MSB_P (vref_msb_p voutp) resistor r=r_switch
```

**After (PDK nch_lvt)**:
```spectre
SW_MSB_P_HI (vrefp voutp vclk 0) nch_lvt l=60n w=10u m=1
```

**Benefits**:
- ✅ Realistic switch behavior
- ✅ Voltage-dependent on-resistance
- ✅ Low Vt for fast switching
- ✅ Proper gate control

### 3. Updated Includes
Added necessary PDK sections:
- `tt_rtmom` - For MOM capacitor models
- `tt_lvt` - For low Vt transistor models

## Current Implementation

### Supply Voltage
- **VDD**: 1.0 V
- **VSS**: 0.0 V
- **References**: Vrefp = 1.0 V, Vrefn = 0.0 V, Vcm = 0.5 V

### Device Types
- **Capacitors**: `crtmom` (PDK MOM) ✅
- **Switches**: `nch_lvt` (PDK Low Vt NMOS) ✅
- **Reference Buffer**: Still ideal (can be updated later)

### Capacitor Geometry
- **MSB Array**: `nv=32 nh=32` (targeting ~192 fF)
- **LSB Array**: `nv=64 nh=64` (targeting ~384 fF)
- **Bridge**: `nv=4 nh=4` (targeting ~6 fF)
- **Width/Spacing**: `w=0.14u s=0.14u`

**Note**: Actual capacitance values need to be verified/calibrated through simulation.

### Switch Sizing
- **Type**: `nch_lvt` (Low Vt for fast switching)
- **Length**: `l=60n` (minimum for speed)
- **Width**: `w=10u` (for low on-resistance)
- **Control**: Gate driven by clock signal

## Simulation Status

✅ **Simulation Completed Successfully**
- 0 errors, 0 warnings
- Using PDK MOM capacitors
- Using PDK nch_lvt switches
- Ready for settling time measurement

## Next Steps

1. **Verify Capacitance Values**: Check if actual MOM capacitance matches targets
2. **Optimize Geometry**: Adjust `nv`, `nh`, `w`, `s` to achieve desired capacitance
3. **Measure Settling Time**: Run extraction script to get settling time
4. **Optimize Switch Sizing**: Adjust `w_switch` for optimal on-resistance vs area
5. **Update Other Testbenches**: Apply same changes to linearity, noise, matching testbenches

## Files Updated

- ✅ `ADC/CDAC/testbench/netlists/tb_cdac_settling.scs` - Updated with PDK components

## Files to Update Next

- ⏳ `tb_cdac_linearity.scs`
- ⏳ `tb_cdac_noise.scs`
- ⏳ `tb_cdac_matching.scs`
