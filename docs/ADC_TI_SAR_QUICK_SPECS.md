# Time-Interleaved SAR ADC - Quick Reference Specifications

## System Level

| Parameter | Value | Unit |
|-----------|-------|------|
| Total Sampling Rate | 1280 | MS/s |
| Resolution | 11-12 | bits |
| Channels | 8 | - |
| Per-Channel Rate | 160 | MS/s |
| System SFDR | ≥ 70 | dBc |
| System SNDR | ≥ 58 | dB |
| Total Power | 80-120 | mW |
| Input Bandwidth | ≥ 640 | MHz |
| Input Range | ±0.5 to ±1.0 | V (diff) |

---

## Block 1: Input T/H

| Parameter | Value | Unit |
|-----------|-------|------|
| Bandwidth | ≥ 640 | MHz |
| Settling Time | < 500 | ps |
| Aperture Jitter | < 100 | fs rms |
| Hold Droop | < 0.1 | % |
| Power | 5-10 | mW |

---

## Block 2: SAR ADC (Per Channel)

| Parameter | Value | Unit |
|-----------|-------|------|
| Resolution | 11-12 | bits |
| Sampling Rate | 160 | MS/s |
| SFDR | ≥ 72 | dBc |
| SNDR | ≥ 60 | dB |
| INL | < 1 | LSB |
| DNL | < 0.5 | LSB |
| Power | 12-15 | mW |

### 2.1 Comparator

| Parameter | Value | Unit |
|-----------|-------|------|
| Resolution | < 0.5 | LSB |
| Delay | < 1 | ns |
| Offset | < 2 | mV |
| Noise | < 0.3 | mV rms |
| Power | 2-3 | mW |

### 2.2 CDAC

| Parameter | Value | Unit |
|-----------|-------|------|
| Total Capacitance | 2-4 | pF |
| Matching | < 0.1 | % |
| Unit Capacitor | 5-10 | fF |
| Settling Time | < 1 | ns |
| Power | 3-5 | mW |

### 2.3 SAR Logic

| Parameter | Value | Unit |
|-----------|-------|------|
| Clock | 160 | MHz |
| Bits | 11-12 | - |
| Power | 2-3 | mW |

---

## Block 3: Clock Generation

| Parameter | Value | Unit |
|-----------|-------|------|
| Master Clock | 1280 | MHz |
| Output Clocks | 8× 160 | MHz |
| Phase Spacing | 45 | ° |
| Phase Accuracy | < 0.5 | ° |
| Clock Skew | < 1 | ps |
| Clock Jitter | < 100 | fs rms |
| Power | 5-10 | mW |

---

## Block 4: Reference Buffer

| Parameter | Value | Unit |
|-----------|-------|------|
| Output Voltage | 0.5-1.0 | V |
| Total Current | 80-160 | mA |
| Noise | < 100 | µV rms |
| PSRR | > 60 | dB |
| Settling Time | < 1 | ns |
| Crosstalk | < -80 | dB |
| Power | 10-15 | mW |

---

## Block 5: Time-Interleaving MUX

| Parameter | Value | Unit |
|-----------|-------|------|
| Inputs | 8× 11-12 bit | @ 160 MS/s |
| Output | 11-12 bit | @ 1280 MS/s |
| Latency | < 1 | cycle |
| Glitch | < 0.5 | LSB |
| Power | 3-5 | mW |

---

## Block 6: Calibration Engine

| Parameter | Value | Unit |
|-----------|-------|------|
| Types | Offset, Gain, Timing | - |
| Method | Background | - |
| Convergence | < 1 | ms |
| Power | 5-10 | mW |

### 6.1 Offset Calibration

| Parameter | Value | Unit |
|-----------|-------|------|
| Target Mismatch | < 0.5 | LSB |
| Range | ±10 | LSB |
| Resolution | 0.1 | LSB |

### 6.2 Gain Calibration

| Parameter | Value | Unit |
|-----------|-------|------|
| Target Mismatch | < 0.1 | % |
| Range | ±5 | % |
| Resolution | 0.01 | % |

### 6.3 Timing Skew Calibration ⚠️

| Parameter | Value | Unit |
|-----------|-------|------|
| Target Skew | < 1 | ps |
| Range | ±50 | ps |
| Resolution | < 0.1 | ps |

---

## Block 7: Digital Processing

| Parameter | Value | Unit |
|-----------|-------|------|
| Input/Output | 11-12 bit @ 1280 MS/s | - |
| Latency | Minimize | - |
| Power | 2-5 | mW |

---

## Power Budget Summary

| Block | Power (mW) |
|-------|-----------|
| Input T/H | 5-10 |
| 8× SAR ADCs | 96-120 |
| Clock Generation | 5-10 |
| Reference Buffer | 10-15 |
| Time-Interleaving MUX | 3-5 |
| Calibration Engine | 5-10 |
| Digital Processing | 2-5 |
| Power Management | 2-5 |
| **Total** | **128-180** |
| **Target** | **80-120** |

---

## Critical Specifications (Must Meet)

1. **Timing Skew**: < 1 ps (after calibration) ⚠️
2. **System SFDR**: ≥ 70 dBc
3. **Clock Phase Accuracy**: < 0.5°
4. **Reference Crosstalk**: < -80 dB
5. **Capacitor Matching**: < 0.1% (or calibrated)

---

## Design Priority Order

1. Per-Channel SAR ADC
2. Clock Generation
3. Reference Buffer
4. Time-Interleaving MUX
5. Timing Skew Calibration ⚠️
6. Offset/Gain Calibration
7. Input T/H
8. Digital Processing

---

**Quick Reference**: Use this table during design  
**Full Details**: See `ADC_TI_SAR_BLOCK_SPECIFICATIONS.md`
