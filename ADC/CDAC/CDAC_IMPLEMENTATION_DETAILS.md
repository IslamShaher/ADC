# CDAC Implementation Details

## Current Implementation Status

### 1. Supply Voltage
- **VDD**: 1.0 V
- **VSS**: 0.0 V (ground)
- **Reference Voltages**: 
  - Vrefp = 1.0 V
  - Vrefn = 0.0 V
  - Vcm = 0.5 V (common mode)

**Note**: This is a 1.0V supply system, appropriate for TSMC 65nm process.

### 2. Device Types

#### Currently Used:
- **Capacitors**: ❌ **IDEAL** (`capacitor` model) - NOT from PDK
- **Resistors**: Ideal (`resistor` model) for switch modeling
- **Voltage Sources**: Ideal (`vsource`)

#### Should Use (from PDK):
- **Capacitors**: MOM (Metal-Oxide-Metal) or MIM (Metal-Insulator-Metal) from PDK
- **Switches**: NMOS/PMOS transistors (`nch_25`/`pch_25`) for actual switching
- **Reference Buffer**: Op-amp or source follower using `nch_25`/`pch_25`

### 3. Capacitor Implementation

#### ❌ Current (WRONG - Ideal):
```spectre
C_MSB_P (vref_msb_p voutp) capacitor c=c_msb
```
- **Problem**: Ideal capacitor, no parasitics, no matching model
- **No process variation**
- **No realistic behavior**

#### ✅ Should Use (PDK MOM Capacitor):
```spectre
C_MSB_P (vref_msb_p voutp 0) crtmom nv=32 nh=32 w=0.14u s=0.14u mf=1
```
- **Model**: `crtmom` (CRT MOM capacitor from PDK)
- **Parameters**:
  - `nv`: Vertical fingers (like transistor fingers)
  - `nh`: Horizontal fingers
  - `w`: Width (can change freely)
  - `s`: Spacing (can change freely)
  - `mf`: Multiplier
  - 3rd terminal: Substrate node (connect to ground)

#### Alternative: MIM Capacitor
```spectre
C_MSB_P (vref_msb_p voutp 0) mimcap w=10u l=10u mf=1
```
- **Model**: `mimcap` (MIM capacitor from PDK)
- **Higher density** but may have different matching characteristics

## Available PDK Capacitor Models

### MOM Capacitors (Recommended for CDAC)
- **`crtmom`**: Base CRT MOM capacitor
- **`crtmom_rf`**: RF variant (better matching)
- **`crtmom_mx`**: Multi-layer variant
- **`crtmom_6m_T1u`, `crtmom_6m_T1z`**: 6 metal layer variants
- **`crtmom_7m_T1u`, `crtmom_7m_T1z`**: 7 metal layer variants
- **`crtmom_8m_T1u`, `crtmom_8m_T1z`**: 8 metal layer variants

**Advantages for CDAC**:
- Good matching (0.05-0.1% typical)
- Low parasitic capacitance
- Process variation modeling included
- Automatic capacitance calculation from geometry

### MIM Capacitors
- **`mimcap`**: Base MIM capacitor
- **`mimcap_6m_1p0`, `mimcap_6m_1p5`, `mimcap_6m_2p0`**: Different thicknesses
- **`mimcap_3t`**: 3-terminal variant

**Advantages**:
- Higher density (smaller area)
- Good linearity

## Recommended Implementation

### For CDAC Capacitors:
```spectre
// Unit capacitor: 6 fF
// Using crtmom with geometry to achieve desired capacitance
C_UNIT (node1 node2 0) crtmom nv=4 nh=4 w=0.14u s=0.14u mf=1

// MSB array: 32 × unit = 192 fF
C_MSB_P (vref_msb_p voutp 0) crtmom nv=32 nh=32 w=0.14u s=0.14u mf=1

// LSB array: 64 × unit = 384 fF  
C_LSB_P (vcmp_p_lsb vcm 0) crtmom nv=64 nh=64 w=0.14u s=0.14u mf=1
```

**Note**: Actual `nv` and `nh` values need to be calculated/simulated to achieve the desired capacitance (6 fF per unit).

## Supply Voltage Considerations

### Current: 1.0V
- **Pros**: Low power, standard for 65nm
- **Reference range**: 0V to 1V (1Vpp differential)

### Alternative: 1.2V
- **Pros**: More headroom, better linearity
- **Cons**: Higher power consumption

### For WiFi 7 ADC:
- **Typical**: 1.0V to 1.2V supply
- **Reference**: 0.5V to 1.0V (programmable)
- **Current choice (1.0V) is appropriate**

## Next Steps

1. **Replace ideal capacitors with PDK MOM capacitors**
2. **Calculate geometry (nv, nh, w, s) to achieve desired capacitance**
3. **Add Monte Carlo analysis for matching**
4. **Replace ideal switches with actual NMOS/PMOS switches**
5. **Implement proper reference buffer using transistors**

## Files to Update

- `ADC/CDAC/testbench/netlists/tb_cdac_settling.scs`
- `ADC/CDAC/testbench/netlists/tb_cdac_linearity.scs`
- `ADC/CDAC/testbench/netlists/tb_cdac_noise.scs`
- `ADC/CDAC/testbench/netlists/tb_cdac_matching.scs`
