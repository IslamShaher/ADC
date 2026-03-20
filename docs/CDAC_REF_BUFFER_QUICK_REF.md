# CDAC and Reference Buffer - Quick Reference

## CDAC Design (11-bit)

### Key Specifications
- **Architecture**: Split-capacitor (5+6 bits)
- **Unit Capacitor**: 8 fF (MOM)
- **Total Capacitance**: ~1.62 pF (differential)
- **Settling Time**: < 1 ns per bit
- **Noise**: ~50 µV rms (KT/C)

### Capacitor Array
```
MSB Array: 32 × 8 fF = 256 fF (5 bits)
LSB Array: 64 × 8 fF = 512 fF (6 bits)
Bridge: 1 × 8 fF = 8 fF
Total: ~1.62 pF differential
```

### Test Points
- **Vcmp_p, Vcmp_n**: CDAC output (monitor settling)
- **Vrefp, Vrefn**: Reference inputs (monitor noise/droop)
- **Switch controls**: Monitor switching activity

---

## Reference Buffer Design

### Architecture: Hybrid
- **Master Buffer**: Folded-cascode op-amp (3-5 mW)
- **Per-Channel Buffers**: Source follower (1-2 mW each × 8)

### Key Specifications
- **Output Voltage**: 0.5-1.0 V (programmable)
- **Output Current**: 10-20 mA per channel
- **Output Impedance**: < 10 Ω
- **Settling Time**: < 1 ns
- **Noise**: < 100 µV rms total
- **Crosstalk**: < -80 dB

### Test Points
- **Vref_master**: Master buffer output
- **Vref_ch0 to Vref_ch7**: Per-channel outputs
- **VDD**: Power supply (PSRR test)

---

## Characterization Tests

### CDAC Tests
1. **Capacitor Matching**: INL/DNL measurement
2. **Settling Time**: Step response (< 1 ns)
3. **Linearity**: Ramp input, measure INL/DNL
4. **Noise**: DC input, measure output noise

### Reference Buffer Tests
1. **Voltage Accuracy**: Output vs input
2. **Noise**: 1-100 MHz bandwidth
3. **PSRR**: Supply ripple rejection (> 60 dB)
4. **Settling**: Load step response (< 1 ns)
5. **Crosstalk**: Channel-to-channel isolation (< -80 dB)
6. **Load Regulation**: Output vs load current (< 0.1%)

### System Tests
1. **Reference Droop**: During CDAC switching
2. **Combined Linearity**: Full ADC conversion
3. **Noise Budget**: Total noise contribution

---

## Power Budget
- **CDAC**: 3-5 mW per channel
- **Master Buffer**: 3-5 mW (shared)
- **Per-Channel Buffers**: 8-16 mW (1-2 mW each)
- **Total**: 14-26 mW (CDAC + Reference)

---

## Design Files
- **Full Design**: `docs/CDAC_REFERENCE_BUFFER_DESIGN.md`
- **Block Specs**: `docs/ADC_TI_SAR_BLOCK_SPECIFICATIONS.md`
