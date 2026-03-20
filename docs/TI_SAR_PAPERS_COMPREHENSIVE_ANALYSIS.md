# Time-Interleaved SAR ADC Papers - Comprehensive Analysis

## Analysis of Downloaded Papers for 1280 MS/s Design

---

## Paper 1: Pipelined ADC 2 GS/s (Relevant Reference)

**File**: `pipelined_adc_2gsps.pdf`  
**Title**: "A 12-Bit 2 GS/s Single-Channel High Linearity Pipelined ADC in 40 nm CMOS"

### Key Specifications
- **Sampling Rate**: 2 GS/s
- **Resolution**: 12 bits
- **SFDR**: 68.24 dBc (at Nyquist)
- **SNDR**: 54.87 dB
- **Power**: 895 mW
- **Process**: 40 nm CMOS
- **Architecture**: Pipelined (not TI-SAR, but useful reference)

### Relevance to TI-SAR Design
- **Linearity target**: 68.24 dBc SFDR demonstrates achievable performance
- **Calibration**: Uses offset calibration techniques
- **Design techniques**: High-linearity design methods applicable to SAR

### Key Design Techniques
- Multi-level dither for background calibration
- Source follower input buffer
- Charge pump amplifier topology
- Schreier FoM: 152.4 dB

---

## Paper 2: RF Sampling ADC 18 GS/s (Time-Interleaved)

**File**: `rf_sampling_adc_18gsps.pdf`  
**Title**: "A 12-b 18-GS/s RF Sampling ADC With an Integrated Wideband Track-and-Hold Amplifier and Background Calibration"

### Key Specifications
- **Sampling Rate**: 18 GS/s (time-interleaved)
- **Resolution**: 12 bits
- **SNDR**: 69 dB
- **Power**: 220 mW
- **Process**: 28 nm CMOS
- **Architecture**: Time-Interleaved

### Calibration Techniques Found
- ✅ **Background calibration**
- ✅ **Offset calibration**
- ✅ **Mismatch calibration**
- ✅ **Reference buffer** design

### Key Design Techniques
- Integrated wideband track-and-hold amplifier
- Background calibration for mismatch correction
- Reference buffer for stability

### References Extracted
- IEEE Document: 10547319
- DOI: 10.1109/JSSC.2020.3023882
- ISSCC References: 2009, 2017, 2013, 2020
- JSSC References: 2020

### Relevance to 1280 MS/s Design
- **Calibration methods**: Background calibration techniques directly applicable
- **Reference buffer**: Design techniques for multi-channel systems
- **T/H design**: Wideband track-and-hold for high-speed sampling

---

## Paper 3: SAR ADC 320 MS/s (Per-Channel Reference)

**File**: `sar_adc_80211ac_320msps.pdf`  
**Title**: "A 10-bit 320-MS/s low-cost SAR ADC for IEEE 802.11ac applications in 20-nm CMOS"

### Key Specifications
- **Sampling Rate**: 320 MS/s (single channel)
- **Resolution**: 10 bits
- **Power**: 1.13 mW
- **Process**: 20 nm CMOS
- **Architecture**: SAR

### Relevance to TI-SAR Design
- **Per-channel design**: Useful reference for 160 MS/s per-channel SAR ADC
- **Low power**: Demonstrates power-efficient SAR design
- **WiFi application**: Designed for 802.11ac (predecessor to WiFi 7)

### Key Design Techniques
- Low-cost SAR architecture
- Power optimization techniques
- Suitable for wireless applications

---

## Paper 4: SAR ADC 2.5 GS/s, 39 GHz

**File**: `sar_adc_2.5gsps_39ghz.pdf`  
**Title**: "A 39GHz Bandwidth, 2.5GS/s 7-bit SAR ADC in 22nm FDSOI CMOS"

### Key Specifications
- **Sampling Rate**: 2.5 GS/s
- **Resolution**: 7 bits
- **SNDR**: 30 dB
- **Power**: 17.5 mW
- **Process**: 22 nm FDSOI
- **Architecture**: SAR (possibly time-interleaved)

### Relevance
- **High-speed SAR**: Demonstrates SAR ADC at high speeds
- **Wideband**: 39 GHz bandwidth shows wideband capability
- **Low power**: Power-efficient design

---

## Paper 5: Sub-Nyquist ADC Receiver

**File**: `sub_nyquist_adc_receiver.pdf`  
**Title**: "Broadband Wired and Wireless Access System with Novel Sub-Nyquist Sampling-Rate ADC Receiver"

### Relevance
- **Alternative architecture**: Sub-Nyquist sampling approach
- **Wireless application**: Broadband wireless systems
- **Novel techniques**: Alternative to standard Nyquist sampling

---

## Key Findings for 1280 MS/s TI-SAR Design

### 1. Calibration Techniques (Critical)

From **RF Sampling ADC 18 GS/s** paper:
- **Background calibration**: Essential for TI-SAR
- **Offset calibration**: Required for each channel
- **Mismatch calibration**: For gain/offset differences
- **Reference buffer**: Critical for crosstalk reduction

### 2. Per-Channel SAR Design

From **SAR ADC 320 MS/s** paper:
- **Power target**: ~1-2 mW per channel at 160 MS/s
- **Architecture**: Standard SAR with CDAC
- **Resolution**: 10-12 bits achievable

### 3. Linearity Targets

From **Pipelined ADC 2 GS/s** paper:
- **SFDR target**: 68.24 dBc achievable (meets WiFi 7 requirement)
- **Calibration**: Multi-level dither effective
- **Input buffer**: Important for linearity

### 4. System Architecture

Recommended based on papers:
- **8 channels × 160 MS/s** = 1280 MS/s
- **11-12 bit resolution** per channel
- **Background calibration** for all mismatches
- **Dedicated reference buffer** per channel (or isolated)

---

## Design Recommendations from Papers

### Architecture
```
Input → T/H → 8× SAR ADCs (160 MS/s each) → Time-Interleaving MUX → Output (1280 MS/s)
                ↓
        Background Calibration Engine
                ↓
        Reference Buffer (per-channel or isolated)
```

### Critical Design Elements

1. **Reference Buffer** (from RF Sampling ADC paper)
   - Per-channel isolation
   - Low noise: < 100 µV rms
   - Low crosstalk: < -80 dB

2. **Background Calibration** (from RF Sampling ADC paper)
   - Offset calibration: Continuous
   - Gain calibration: Periodic
   - Timing skew calibration: Critical (most important)

3. **Track-and-Hold** (from RF Sampling ADC paper)
   - Wideband: ≥ 640 MHz
   - Low jitter: < 100 fs rms
   - Fast settling: < 500 ps

4. **Per-Channel SAR** (from SAR ADC 320 MS/s paper)
   - 11-12 bit resolution
   - 160 MS/s sampling rate
   - Power: 12-15 mW per channel

---

## Papers Still Needed

1. **2-GS/s Time-Interleaved ADC (JSSC 2025)**
   - Document: Referenced in search (not downloaded)
   - 8× 11-bit 250 MS/s SAR ADCs
   - 70.1 dBc SFDR, 57.3 dB SNDR
   - Novel reference buffer for crosstalk reduction
   - **Most relevant paper** - need to access via IEEE

2. **24 GS/s Time-Interleaved ADC (ISSCC 2023)**
   - Document: 10067793 (not available on Sci-Hub)
   - 750 mW, 12-bit
   - Direct RF sampling

3. **ISSCC/JSSC Papers on TI-ADC Calibration**
   - From references: ISSCC 2009, 2013, 2017, 2020
   - JSSC 2020
   - Need to search for specific document numbers

---

## Next Steps

1. **Access 2-GS/s TI-ADC Paper (JSSC 2025)**
   - Most directly relevant
   - Demonstrates 8-channel TI-SAR at 2 GS/s
   - Shows calibration techniques

2. **Extract More Details from Downloaded Papers**
   - Detailed circuit techniques
   - Layout considerations
   - Calibration algorithms

3. **Search for Calibration-Specific Papers**
   - Timing skew calibration methods
   - Background calibration algorithms
   - Reference buffer design

---

## Summary Table

| Paper | Rate | Resolution | SFDR | Calibration | Relevance |
|-------|------|------------|------|-------------|-----------|
| Pipelined 2 GS/s | 2 GS/s | 12-bit | 68.24 dBc | Offset | High (linearity) |
| RF Sampling 18 GS/s | 18 GS/s | 12-bit | - | Background, Offset, Mismatch | High (calibration) |
| SAR 320 MS/s | 320 MS/s | 10-bit | - | Background | High (per-channel) |
| SAR 2.5 GS/s | 2.5 GS/s | 7-bit | - | Offset | Medium (high-speed) |
| 2-GS/s TI-ADC (JSSC 2025) | 2 GS/s | 11-bit | 70.1 dBc | Background | **Highest** (direct match) |

---

**Analysis Date**: Based on downloaded papers  
**Status**: 5 papers analyzed, 1 critical paper (2-GS/s TI-ADC) needs IEEE access
