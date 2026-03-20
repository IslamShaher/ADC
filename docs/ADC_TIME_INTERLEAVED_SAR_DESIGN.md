# Time-Interleaved SAR ADC Design for WiFi 7 (1280 MS/s)

## Design Decision

**Architecture**: Time-Interleaved SAR ADC  
**Target Sampling Rate**: **1280 MS/s**  
**Application**: WiFi 7 (802.11be) with 320 MHz channel bandwidth  
**Modulation**: 4096-QAM (4K-QAM)

---

## System Requirements

### WiFi 7 Specifications
- **Channel Bandwidth**: 320 MHz
- **Minimum Nyquist Rate**: 640 MS/s (2 × 320 MHz)
- **Target Sampling Rate**: 1280 MS/s (2× oversampling for margin)
- **Modulation**: 4096-QAM
- **EVM Requirement**: ≤ −38 dB
- **ADC SFDR Target**: ≥ 68 dB (to support 4096-QAM)

---

## Time-Interleaved SAR ADC Architecture

### Channel Configuration

For **1280 MS/s** total sampling rate, typical configurations:

| Configuration | Channels | Per-Channel Rate | Notes |
|--------------|----------|------------------|-------|
| **Option 1** | 4 channels | 320 MS/s | Simple, proven |
| **Option 2** | 8 channels | 160 MS/s | Lower per-channel speed, easier design |
| **Option 3** | 16 channels | 80 MS/s | Very low per-channel speed, more complex routing |

**Recommended**: **8 channels @ 160 MS/s each** (good balance)

### Architecture Block Diagram

```
Input Signal
    ↓
[Track-and-Hold / Sample-and-Hold]
    ↓
    ├─→ [SAR ADC Ch0] @ 160 MS/s ─┐
    ├─→ [SAR ADC Ch1] @ 160 MS/s ─┤
    ├─→ [SAR ADC Ch2] @ 160 MS/s ─┤
    ├─→ [SAR ADC Ch3] @ 160 MS/s ─┤
    ├─→ [SAR ADC Ch4] @ 160 MS/s ─┤
    ├─→ [SAR ADC Ch5] @ 160 MS/s ─┤
    ├─→ [SAR ADC Ch6] @ 160 MS/s ─┤
    └─→ [SAR ADC Ch7] @ 160 MS/s ─┤
                                   ↓
                        [Time-Interleaving Logic]
                                   ↓
                        [Background Calibration]
                                   ↓
                           1280 MS/s Output
```

---

## Per-Channel SAR ADC Specifications

### Recommended Per-Channel Specs (8-channel design)

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Resolution** | **11-12 bits** | Typical for WiFi receivers |
| **Sampling Rate** | **160 MS/s** | Per channel (8× = 1280 MS/s) |
| **SFDR** | **≥ 70 dB** | Per channel (system target ≥ 68 dB) |
| **SNDR** | **≥ 60 dB** | At Nyquist |
| **Power** | **~15-20 mW** | Per channel (total ~120-160 mW) |
| **INL** | **< 1 LSB** | For 11-12 bit |
| **DNL** | **< 0.5 LSB** | For 11-12 bit |

### Reference from Literature

From JSSC 2025 paper (2 GS/s TI-SAR, not downloaded but referenced):
- **8× 11-bit 250 MS/s SAR ADCs** → 2 GS/s total
- **70.1 dBc SFDR** (system level)
- **57.3 dB SNDR**
- **118.6 mW total power**
- **28 nm CMOS**

**For 1280 MS/s**: Scale down proportionally
- **8× 11-bit 160 MS/s SAR ADCs** → 1280 MS/s total
- **Expected power**: ~80-100 mW (lower speed = lower power)
- **Expected SFDR**: ≥ 70 dBc (similar architecture)

---

## Critical Design Challenges

### 1. Timing Skew Calibration ⚠️ CRITICAL

**Problem**: Phase misalignment between channels causes spurious tones

**Solution**:
- **Background timing skew calibration**
- Measure and correct phase offset between channels
- Typical target: < 1 ps timing skew
- Use digital delay-locked loop (DLL) or programmable delay lines

**Impact**: Uncalibrated timing skew can degrade SFDR by 10-20 dB

### 2. Offset Mismatch Calibration

**Problem**: DC offset differences between channels

**Solution**:
- **Background offset calibration**
- Measure average output of each channel
- Subtract offset digitally or adjust DAC reference
- Target: < 0.5 LSB offset mismatch

### 3. Gain Mismatch Calibration

**Problem**: Gain differences between channels

**Solution**:
- **Background gain calibration**
- Measure gain of each channel
- Scale outputs digitally or adjust reference voltage
- Target: < 0.1% gain mismatch

### 4. Bandwidth Mismatch

**Problem**: Different bandwidths between channels (from routing, layout)

**Solution**:
- **Careful layout**: Match routing lengths
- **Equalization**: Digital equalization if needed
- **Reference buffer design**: Critical for matching

### 5. Reference Buffer Design ⚠️ CRITICAL

**Problem**: Reference voltage noise and droop affect all channels

**Solution**:
- **Dedicated reference buffer per channel** (or shared with isolation)
- **Low noise**: < 100 µV rms
- **Low droop**: < 0.1% during conversion
- **Low crosstalk**: Isolate channels

**From Literature**: JSSC 2025 paper mentions "novel reference buffer for reduced inter-channel crosstalk"

---

## Calibration Architecture

### Background Calibration System

```
┌─────────────────────────────────────┐
│  Time-Interleaved SAR ADC (8 ch)    │
│  ┌──────┐ ┌──────┐ ... ┌──────┐    │
│  │ SAR0 │ │ SAR1 │     │ SAR7 │    │
│  └──┬───┘ └──┬───┘     └──┬───┘    │
│     │        │            │        │
│  ┌──▼────────▼────────────▼───┐   │
│  │  Time-Interleaving MUX      │   │
│  └───────────┬─────────────────┘   │
└──────────────┼─────────────────────┘
               │
        ┌──────▼──────┐
        │   Output    │
        │   (1280 MS/s)│
        └──────┬──────┘
               │
        ┌──────▼──────────────────────┐
        │  Background Calibration     │
        │  ┌──────────────────────┐   │
        │  │ Offset Correction    │   │
        │  │ Gain Correction      │   │
        │  │ Timing Skew Correction│  │
        │  │ Bandwidth Equalization│  │
        │  └──────────────────────┘   │
        └──────┬───────────────────────┘
               │
        ┌──────▼──────┐
        │ Calibrated  │
        │   Output    │
        └─────────────┘
```

### Calibration Methods

1. **Offset Calibration**:
   - Measure average output with zero input
   - Subtract offset digitally
   - Update continuously (background)

2. **Gain Calibration**:
   - Apply known test signal
   - Measure gain of each channel
   - Scale outputs to match reference channel
   - Update periodically

3. **Timing Skew Calibration**:
   - Use test signal (sine wave) or dither
   - Measure phase difference between channels
   - Adjust sampling clock phase per channel
   - Critical for SFDR performance

4. **Reference Buffer Calibration**:
   - Monitor reference voltage per channel
   - Adjust if mismatch detected
   - Ensure low crosstalk

---

## Design Specifications Summary

### System-Level Specifications

| Parameter | Target | Notes |
|-----------|--------|-------|
| **Total Sampling Rate** | **1280 MS/s** | 2× oversampling for 320 MHz |
| **Number of Channels** | **8** | Recommended |
| **Per-Channel Rate** | **160 MS/s** | Each SAR ADC |
| **Resolution** | **11-12 bits** | Per channel |
| **System SFDR** | **≥ 70 dBc** | After calibration |
| **System SNDR** | **≥ 58 dB** | At Nyquist |
| **Total Power** | **80-120 mW** | Including calibration |
| **Process** | **14-28 nm CMOS** | Match your PLL process |

### Per-Channel SAR ADC Specifications

| Parameter | Target | Notes |
|-----------|--------|-------|
| **Resolution** | **11-12 bits** | |
| **Sampling Rate** | **160 MS/s** | |
| **SFDR** | **≥ 72 dB** | Per channel (margin for system) |
| **SNDR** | **≥ 60 dB** | Per channel |
| **Power** | **~12-15 mW** | Per channel |
| **INL** | **< 1 LSB** | |
| **DNL** | **< 0.5 LSB** | |

---

## Layout Considerations

### Critical Layout Requirements

1. **Symmetry**: All channels must have identical layout
2. **Routing Matching**: Match trace lengths for clock and signal paths
3. **Reference Distribution**: Low-impedance reference distribution
4. **Isolation**: Minimize crosstalk between channels
5. **Clock Distribution**: Low-skew clock tree

### Floorplan

```
┌─────────────────────────────────────────┐
│         Reference Buffer                │
│    (Shared or per-channel)              │
└─────────────────────────────────────────┘
         │  │  │  │  │  │  │  │
    ┌────┘  └──┘  └──┘  └──┘  └──┘
    │
┌───▼────────────────────────────────────┐
│  ┌────┐ ┌────┐ ┌────┐ ┌────┐         │
│  │SAR0│ │SAR1│ │SAR2│ │SAR3│         │
│  └────┘ └────┘ └────┘ └────┘         │
│  ┌────┐ ┌────┐ ┌────┐ ┌────┐         │
│  │SAR4│ │SAR5│ │SAR6│ │SAR7│         │
│  └────┘ └────┘ └────┘ └────┘         │
│                                        │
│  Time-Interleaving Logic               │
│  Calibration Engine                    │
└────────────────────────────────────────┘
```

---

## Clock Generation

### Clock Requirements

- **Master Clock**: 1280 MHz
- **Per-Channel Clock**: 160 MHz (8 phases)
- **Clock Skew**: < 1 ps between channels (critical!)
- **Clock Jitter**: < 100 fs rms (affects SNDR)

### Clock Distribution

```
1280 MHz Master Clock
    ↓
[Clock Divider /8]
    ↓
160 MHz Base Clock
    ↓
[Phase Generator]
    ↓
    ├─→ Ch0: 0° phase
    ├─→ Ch1: 45° phase
    ├─→ Ch2: 90° phase
    ├─→ Ch3: 135° phase
    ├─→ Ch4: 180° phase
    ├─→ Ch5: 225° phase
    ├─→ Ch6: 270° phase
    └─→ Ch7: 315° phase
```

**Note**: Clock phase accuracy is critical for timing skew calibration

---

## Power Budget

### Estimated Power Breakdown

| Component | Power | Notes |
|-----------|-------|-------|
| **8× SAR ADCs** | 96-120 mW | 12-15 mW each |
| **Reference Buffer** | 10-15 mW | Shared or per-channel |
| **Clock Generation** | 5-10 mW | Clock tree + phase gen |
| **Time-Interleaving Logic** | 5-10 mW | MUX + digital logic |
| **Calibration Engine** | 5-10 mW | Background calibration |
| **Total** | **121-165 mW** | Target: 80-120 mW (optimize) |

**Optimization**: Can reduce power by:
- Lower per-channel resolution (11-bit vs 12-bit)
- Optimize reference buffer design
- Power-gating unused calibration blocks

---

## Design References

### Downloaded Papers

1. **SAR ADC (320 MS/s)**:
   - File: `docs/papers/sar_adc_80211ac_320msps.pdf`
   - 10-bit, 320 MS/s SAR ADC
   - Useful for per-channel SAR design

2. **RF Sampling ADC (18 GS/s)**:
   - File: `docs/papers/rf_sampling_adc_18gsps.pdf`
   - Background calibration techniques
   - Useful for calibration architecture

### Literature References (Not Downloaded)

1. **JSSC 2025: 2 GS/s Time-Interleaved ADC**
   - 8× 11-bit 250 MS/s SAR ADCs
   - 70.1 dBc SFDR, 57.3 dB SNDR
   - Background calibrations
   - Novel reference buffer for reduced crosstalk
   - Document: Referenced in search results

2. **ISSCC/JSSC Papers on TI-ADC Calibration**:
   - Timing skew calibration methods
   - Gain/offset calibration techniques
   - Background calibration architectures

---

## Design Checklist

### Phase 1: Per-Channel SAR ADC Design
- [ ] Design 11-12 bit SAR ADC @ 160 MS/s
- [ ] Achieve ≥ 72 dB SFDR per channel
- [ ] Optimize power (< 15 mW per channel)
- [ ] Verify INL/DNL < 1 LSB

### Phase 2: Time-Interleaving
- [ ] Design 8-channel time-interleaving logic
- [ ] Implement clock phase generation
- [ ] Design low-skew clock distribution
- [ ] Verify timing alignment

### Phase 3: Reference Buffer
- [ ] Design low-noise reference buffer
- [ ] Minimize crosstalk between channels
- [ ] Verify reference stability
- [ ] Test reference droop

### Phase 4: Calibration System
- [ ] Implement offset calibration
- [ ] Implement gain calibration
- [ ] Implement timing skew calibration ⚠️ CRITICAL
- [ ] Implement bandwidth equalization (if needed)
- [ ] Verify calibration convergence

### Phase 5: System Integration
- [ ] Integrate all channels
- [ ] Verify 1280 MS/s operation
- [ ] Measure system SFDR (target ≥ 70 dBc)
- [ ] Measure system SNDR (target ≥ 58 dB)
- [ ] Verify power consumption
- [ ] Test with WiFi 7 signals (320 MHz, 4096-QAM)

---

## Risk Mitigation

### High-Risk Areas

1. **Timing Skew Calibration** ⚠️
   - **Risk**: Complex, affects SFDR significantly
   - **Mitigation**: Start with simple DLL-based calibration, iterate

2. **Reference Buffer Crosstalk** ⚠️
   - **Risk**: Crosstalk degrades linearity
   - **Mitigation**: Careful layout, dedicated buffers, isolation

3. **Calibration Convergence**
   - **Risk**: Calibration may not converge or be slow
   - **Mitigation**: Use proven algorithms, extensive simulation

### Recommended Approach

1. **Start Simple**: Design single SAR ADC first, verify performance
2. **Add Channels Gradually**: Start with 2 channels, then 4, then 8
3. **Calibration Last**: Add calibration after basic interleaving works
4. **Extensive Simulation**: Simulate calibration algorithms before tapeout

---

## Next Steps

1. **Review SAR ADC Paper**: `docs/papers/sar_adc_80211ac_320msps.pdf`
2. **Design Single SAR ADC**: 11-12 bit @ 160 MS/s
3. **Design Clock Generation**: 8-phase clock generation
4. **Design Time-Interleaving Logic**: MUX and control
5. **Design Calibration System**: Background calibration algorithms
6. **Layout**: Symmetric, matched routing
7. **Verification**: Extensive simulation and testing

---

**Design Target**: 1280 MS/s Time-Interleaved SAR ADC for WiFi 7  
**Architecture**: 8× 11-12 bit 160 MS/s SAR ADCs  
**Key Challenge**: Timing skew calibration  
**Status**: Design specification complete
