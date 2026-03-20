# Downloaded ADC Papers for WiFi 7 Research

## Successfully Downloaded Papers

### 1. SAR ADC for 802.11ac (Predecessor to WiFi 7)
**File**: `sar_adc_80211ac_320msps.pdf`
**Source**: IEEE (via Sci-Hub)
**Document**: 7008864
**Key Specifications**:
- 10-bit resolution
- 320 MS/s sampling rate
- 20 nm CMOS
- SAR architecture
- Low-cost design for 802.11ac applications

**Download Command Used**:
```bash
python download_pdf.py https://ieeexplore.ieee.org/document/7008864 docs/papers/sar_adc_80211ac_320msps.pdf
```

### 2. RF Sampling ADC - 18 GS/s
**File**: `rf_sampling_adc_18gsps.pdf`
**Source**: IEEE JSSC (via Sci-Hub)
**Document**: 9210069
**Title**: "A 12-b 18-GS/s RF Sampling ADC With an Integrated Wideband Track-and-Hold Amplifier and Background Calibration"
**Key Specifications**:
- 12-bit resolution
- 18 GS/s sampling rate
- RF sampling architecture
- Wideband track-and-hold amplifier
- Background calibration

**Download Command Used**:
```bash
python download_pdf.py https://ieeexplore.ieee.org/document/9210069 docs/papers/rf_sampling_adc_18gsps.pdf
```

### 3. Pipelined ADC - 2 GS/s
**File**: `pipelined_adc_2gsps.pdf`
**Source**: Micromachines Journal (Direct Download)
**Title**: "A 12-Bit 2 GS/s Single-Channel High Linearity Pipelined ADC in 40 nm CMOS"
**Key Specifications**:
- 12-bit resolution
- 2 GS/s sampling rate
- 68.24 dB SFDR
- 40 nm CMOS
- Pipelined architecture
- High linearity design

**Download Method**: Direct download via PowerShell Invoke-WebRequest

---

## Papers Not Available (Too New or Not on Sci-Hub)

### 1. WiFi 7 Transceiver (JSSC 2024)
**Document**: 10.1109/jssc.2024.3441858
**Status**: Not available on Sci-Hub (paper too new, published December 2024)
**Title**: "A Tri-Band Dual-Concurrent Wi-Fi 802.11be Transceiver Achieving −46 dB TX/RX EVM Floor at 7.1 GHz for a 4 K-QAM 320 MHz Signal"
**Note**: This paper requires IEEE Xplore subscription access. The HTML response from Sci-Hub indicates the article is not yet available.

### 2. Time-Interleaved ADC - 24 GS/s
**Document**: 10067793
**Status**: Not available on Sci-Hub
**Note**: May require alternative access methods or IEEE subscription.

### 3. Sub-Sampling ADC - 12.8 GS/s
**Document**: 10904786
**Status**: Not available on Sci-Hub
**Note**: May require alternative access methods or IEEE subscription.

---

## Summary

**Successfully Downloaded**: 3 papers
- 1 SAR ADC paper (802.11ac, 320 MS/s)
- 1 RF Sampling ADC paper (18 GS/s)
- 1 Pipelined ADC paper (2 GS/s)

**Not Available**: 3 papers (too new or not on Sci-Hub)
- WiFi 7 transceiver (2024)
- Time-interleaved ADC (24 GS/s)
- Sub-sampling ADC (12.8 GS/s)

---

## Recommendations

1. **For WiFi 7 transceiver paper**: Requires IEEE Xplore institutional access or purchase
2. **Alternative**: Look for preprints or author versions on arXiv or ResearchGate
3. **For other papers**: Try alternative Sci-Hub mirrors or IEEE subscription access

---

**Download Date**: Based on script execution
**Script Used**: `download_pdf.py` (via Sci-Hub.st)
