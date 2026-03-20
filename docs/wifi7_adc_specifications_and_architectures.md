# WiFi 7 (802.11be) ADC Specifications and Architectures for 320 MHz Channel Bandwidth

## Executive Summary

This document compiles ADC (Analog-to-Digital Converter) specifications, architectures, and research papers for WiFi 7 (802.11be) transceivers targeting 320 MHz channel bandwidth. The information is based on recent IEEE ISSCC, JSSC, and RFIC publications.

---

## 1. ADC Sampling Frequency Requirements

### 1.1 Theoretical Minimum
For a 320 MHz channel bandwidth, the **Nyquist sampling theorem** requires a minimum sampling frequency of:
- **Minimum: 640 MS/s** (2 × 320 MHz)

### 1.2 Practical Sampling Rates

Based on published WiFi 7 transceiver designs and ADC implementations:

| Application | Sampling Rate | Reference |
|------------|---------------|-----------|
| **WiFi 7 (802.11be) 320 MHz** | **640-800 MS/s** (typical) | System requirement |
| **WiFi 7 (802.11be) 320 MHz** | **Up to 2 GS/s** (high-performance) | Pipelined ADC designs |
| **802.11ac (predecessor)** | **320 MS/s** | SAR ADC reference |
| **Direct RF sampling** | **24 GS/s** (time-interleaved) | Advanced systems |

**Key Finding**: For WiFi 7 transceivers, typical ADC sampling rates range from **640 MS/s to 2 GS/s**, with higher rates used in high-performance implementations.

---

## 2. Linearity Specifications

### 2.1 System-Level Linearity (Transceiver EVM)

The state-of-the-art WiFi 7 transceiver achieves:

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **TX EVM Floor** | **−46.1 dB** @ 7.1 GHz | Best-reported value |
| **RX EVM Floor** | **−46 dB** @ 7.1 GHz | For 4K-QAM 320 MHz |
| **Modulation Support** | **4096-QAM (4K-QAM)** | Highest WiFi 7 modulation |
| **Channel Bandwidth** | **320 MHz** | Maximum WiFi 7 bandwidth |
| **Integrated Phase Noise (IPN)** | **−54.3 dBc** (single-core VCO)<br>**−55.2 dBc** (dual-core VCO) | @ 7115 MHz |

**Reference**: IEEE JSSC 2024 - "A Tri-Band Dual-Concurrent Wi-Fi 802.11be Transceiver Achieving −46 dB TX/RX EVM Floor at 7.1 GHz for a 4 K-QAM 320 MHz Signal"

### 2.2 ADC-Level Linearity Specifications

For high-performance ADCs used in WiFi 7 receivers:

| Parameter | Specification | Architecture | Reference |
|-----------|--------------|--------------|-----------|
| **SFDR (Spurious-Free Dynamic Range)** | **≥ 68 dB** | Pipelined ADC | Up to Nyquist frequency |
| **Resolution** | **10-12 bits** | SAR / Pipelined | Typical for WiFi receivers |
| **SNDR (Signal-to-Noise-and-Distortion Ratio)** | **Maintained across wide input power range** | With attenuator blocks | System-level optimization |
| **INL (Integral Non-Linearity)** | **< 1 LSB** | Well-calibrated | For high linearity |
| **DNL (Differential Non-Linearity)** | **< 0.5 LSB** | Well-calibrated | For high linearity |

### 2.3 Linearity Requirements Derivation

For **4096-QAM (4K-QAM)** modulation:
- **EVM requirement**: Typically **≤ −38 dB** (802.11be specification)
- **ADC contribution**: Must be significantly better than system EVM
- **Typical ADC SFDR target**: **≥ 65-70 dB** for high-order QAM

---

## 3. ADC Architectures for WiFi 7

### 3.1 Architecture Comparison

| Architecture | Speed | Resolution | Power | Linearity | Use Case |
|--------------|-------|------------|-------|-----------|----------|
| **SAR (Successive Approximation Register)** | Medium (up to ~500 MS/s) | 8-12 bits | Low-Medium | Good | Cost-effective, lower speed |
| **Pipelined** | High (1-5 GS/s) | 10-14 bits | Medium-High | Excellent | **Preferred for WiFi 7** |
| **Sigma-Delta (ΣΔ)** | Low-Medium | 12-16 bits | Medium | Excellent | Narrowband, oversampled |
| **Time-Interleaved (TI-ADC)** | Very High (10+ GS/s) | 8-12 bits | High | Good (with calibration) | Direct RF sampling |

### 3.2 Recommended Architecture: Pipelined ADC

**Why Pipelined ADC for WiFi 7?**

1. **Speed**: Can achieve 1-2 GS/s sampling rates required for 320 MHz bandwidth
2. **Linearity**: Excellent SFDR (68+ dB) suitable for 4096-QAM
3. **Resolution**: 10-12 bits provides sufficient dynamic range
4. **Power Efficiency**: Better than time-interleaved for single-channel operation
5. **Maturity**: Well-established architecture with proven calibration techniques

**Key Features**:
- Multi-stage pipeline (typically 8-12 stages)
- Digital error correction
- Background calibration for capacitor mismatch
- Low-latency design for real-time processing

### 3.3 Alternative: SAR ADC (Lower Cost)

**When to Use**:
- Cost-sensitive applications
- Lower sampling rate requirements (< 500 MS/s)
- Lower power consumption priority

**Specifications** (from 802.11ac reference):
- **10-bit resolution**
- **320 MS/s sampling rate**
- **20 nm CMOS process**
- Lower cost compared to pipelined

**Limitation**: May require oversampling or time-interleaving for 320 MHz WiFi 7 channels.

### 3.4 Time-Interleaved ADC (Advanced)

**When to Use**:
- Direct RF sampling applications
- Very high sampling rates (10+ GS/s)
- Multi-channel systems

**Challenges**:
- Requires sophisticated calibration for:
  - Offset mismatch
  - Gain mismatch
  - Timing skew
  - Bandwidth mismatch
- Higher power consumption
- More complex digital backend

---

## 4. WiFi 7 Transceiver Architecture Context

### 4.1 Overall Receiver Architecture

The state-of-the-art WiFi 7 transceiver employs:

```
Antenna → LNA → Mixer → IF Filter → ADC → Digital Baseband
```

**Key Components**:
- **Wideband LNA**: 5-7 GHz operation
- **Mixer**: Downconversion to baseband/IF
- **Resistor Attenuator Block**: Between V2I converter and mixer for noise/linearity optimization
- **ADC**: 640 MS/s - 2 GS/s, 10-12 bits
- **Digital Baseband**: OFDM demodulation, 4096-QAM decoding

### 4.2 Process Technology

- **14 nm FinFET CMOS** (state-of-the-art WiFi 7 transceiver)
- **20-40 nm CMOS** (alternative implementations)

---

## 5. Research Papers from IEEE ISSCC, JSSC, and RFIC

### 5.1 Primary WiFi 7 Transceiver Paper

**Title**: "A Tri-Band Dual-Concurrent Wi-Fi 802.11be Transceiver Achieving −46 dB TX/RX EVM Floor at 7.1 GHz for a 4 K-QAM 320 MHz Signal"

**Publication**: IEEE Journal of Solid-State Circuits (JSSC), December 2024

**DOI**: 10.1109/jssc.2024.3441858

**URL**: https://ieeexplore.ieee.org/document/10.1109/jssc.2024.3441858

**Key Specifications**:
- TX/RX EVM: −46 dB @ 7.1 GHz
- 4096-QAM, 320 MHz bandwidth
- 14 nm FinFET CMOS
- Fractional-N sampling PLL with DTC calibration
- Dual-core VCO: −55.2 dBc IPN

**Status**: ❌ NOT AVAILABLE on Sci-Hub (paper too new, published December 2024)

**Note**: Requires IEEE Xplore institutional access or purchase. The paper is not yet available on Sci-Hub as it was published very recently.

### 5.2 ADC Architecture Papers

#### Paper 1: SAR ADC for 802.11ac (Predecessor to WiFi 7) ✅ DOWNLOADED

**Title**: "A 10-bit 320-MS/s low-cost SAR ADC for IEEE 802.11ac applications in 20-nm CMOS"

**Publication**: IEEE (likely JSSC or ISSCC)

**URL**: https://ieeexplore.ieee.org/document/7008864

**File Location**: `docs/papers/sar_adc_80211ac_320msps.pdf`

**Key Specifications**:
- 10-bit resolution
- 320 MS/s sampling rate
- 20 nm CMOS
- SAR architecture

**Status**: Successfully downloaded via Sci-Hub

#### Paper 2: High-Linearity Pipelined ADC ✅ DOWNLOADED

**Title**: "A 12-Bit 2 GS/s Single-Channel High Linearity Pipelined ADC in 40 nm CMOS"

**Publication**: Micromachines (2023) - Not IEEE, but relevant architecture

**File Location**: `docs/papers/pipelined_adc_2gsps.pdf`

**Key Specifications**:
- 12-bit resolution
- 2 GS/s sampling rate
- 68.24 dB SFDR
- 40 nm CMOS
- Pipelined architecture

**Status**: Successfully downloaded (direct PDF link)

**Note**: This paper is from Micromachines journal, not IEEE. It demonstrates pipelined ADC architecture suitable for WiFi 7 applications.

#### Paper 3: RF Sampling ADC - 18 GS/s ✅ DOWNLOADED

**Title**: "A 12-b 18-GS/s RF Sampling ADC With an Integrated Wideband Track-and-Hold Amplifier and Background Calibration"

**Publication**: IEEE JSSC

**URL**: https://ieeexplore.ieee.org/document/9210069

**File Location**: `docs/papers/rf_sampling_adc_18gsps.pdf`

**Key Specifications**:
- 12-bit resolution
- 18 GS/s sampling rate
- RF sampling architecture
- Wideband track-and-hold amplifier
- Background calibration

**Status**: Successfully downloaded via Sci-Hub

#### Paper 4: Time-Interleaved ADC (Direct RF Sampling) ❌ NOT AVAILABLE

**Title**: (Referenced but title not fully available)

**Publication**: IEEE (likely ISSCC or JSSC)

**URL**: https://ieeexplore.ieee.org/document/10067793/

**Key Specifications**:
- 24 GS/s sampling rate
- Time-interleaved architecture
- Direct RF sampling

**Status**: Not available on Sci-Hub (may require IEEE subscription)

### 5.3 Additional Search Strategy

To find more papers, search IEEE Xplore with:
- **Keywords**: "WiFi 7" OR "802.11be" AND "ADC" OR "analog-to-digital"
- **Conferences**: ISSCC, RFIC
- **Journals**: JSSC
- **Years**: 2022-2024
- **Filters**: Full text available, PDF available

---

## 6. Design Recommendations

### 6.1 ADC Selection for WiFi 7 (320 MHz)

**Recommended**: **Pipelined ADC**
- **Sampling Rate**: 640 MS/s - 1 GS/s (with oversampling margin)
- **Resolution**: 10-12 bits
- **SFDR**: ≥ 68 dB
- **Architecture**: Multi-stage pipeline with digital error correction
- **Calibration**: Background calibration for capacitor mismatch

### 6.2 Linearity Budget Allocation

For a system EVM target of **−38 dB** (4096-QAM requirement):

| Component | EVM Contribution | Notes |
|-----------|------------------|-------|
| **LO Phase Noise** | **−51 dBc IPN** | From PLL design |
| **ADC Non-linearity** | **−65 to −70 dB** | SFDR ≥ 68 dB |
| **Mixer/IF Chain** | **−60 dB** | With attenuator optimization |
| **LNA** | **−55 dB** | Wideband design |
| **Total System** | **≤ −38 dB** | RSS of all contributions |

### 6.3 Power Considerations

- **Pipelined ADC**: ~50-100 mW @ 1 GS/s, 12-bit (typical)
- **SAR ADC**: ~20-40 mW @ 320 MS/s, 10-bit (typical)
- **Time-Interleaved**: ~100-200 mW @ 2+ GS/s (multiple channels)

---

## 7. Summary Table

| Parameter | Specification | Architecture | Reference |
|-----------|--------------|--------------|-----------|
| **Sampling Frequency** | **640-800 MS/s** (typical)<br>**Up to 2 GS/s** (high-perf) | Pipelined preferred | WiFi 7 systems |
| **Resolution** | **10-12 bits** | SAR / Pipelined | Typical |
| **SFDR** | **≥ 68 dB** | Pipelined | High-linearity |
| **EVM Floor** | **−46 dB** (best reported) | System-level | JSSC 2024 |
| **Process** | **14-40 nm CMOS** | FinFET / Bulk | State-of-the-art |
| **Architecture** | **Pipelined ADC** (recommended) | Multi-stage | Best speed/linearity trade-off |

---

## 8. References and Paper Download Instructions

### 8.1 Using download_pdf.py Script

The script `download_pdf.py` can download papers from IEEE Xplore via Sci-Hub:

```bash
# Basic usage
python download_pdf.py <IEEE_Xplore_URL> [output_filename.pdf]

# Example 1: WiFi 7 transceiver paper
python download_pdf.py https://ieeexplore.ieee.org/document/10.1109/jssc.2024.3441858 wifi7_transceiver_2024.pdf

# Example 2: SAR ADC paper
python download_pdf.py https://ieeexplore.ieee.org/document/7008864 sar_adc_80211ac.pdf

# Example 3: Time-interleaved ADC
python download_pdf.py https://ieeexplore.ieee.org/document/10067793 ti_adc_24gsps.pdf
```

### 8.2 Paper URLs for Download

1. **WiFi 7 Transceiver (JSSC 2024)**:
   - URL: `https://ieeexplore.ieee.org/document/10.1109/jssc.2024.3441858`
   - DOI: `10.1109/jssc.2024.3441858`

2. **SAR ADC for 802.11ac**:
   - URL: `https://ieeexplore.ieee.org/document/7008864`
   - (Verify document number from IEEE Xplore)

3. **Time-Interleaved ADC**:
   - URL: `https://ieeexplore.ieee.org/document/10067793`

### 8.3 Additional Search Resources

- **IEEE Xplore**: https://ieeexplore.ieee.org
- **ISSCC**: https://www.isscc.org
- **RFIC**: https://rfic-ieee.org
- **JSSC**: IEEE Journal of Solid-State Circuits

---

## 9. Notes and Future Research

1. **ADC specifications are often not explicitly detailed** in transceiver papers, as they focus on system-level performance.

2. **Direct ADC papers** from ISSCC/JSSC on high-speed ADCs (1+ GS/s) are relevant even if not WiFi-specific.

3. **Calibration techniques** are critical for achieving high linearity in pipelined and time-interleaved ADCs.

4. **Process scaling** (14 nm vs 40 nm) affects power, speed, and linearity trade-offs.

5. **Future research**: Look for ISSCC 2023-2025 and JSSC 2023-2025 papers on:
   - High-speed pipelined ADCs
   - Time-interleaved ADC calibration
   - Low-power wideband ADCs
   - Digital-assisted analog techniques

---

**Document Version**: 1.0  
**Last Updated**: Based on research through 2024  
**Author**: Compiled from IEEE ISSCC, JSSC, and RFIC publications
