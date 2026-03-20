# WiFi 7 ADC Research Summary

## Research Completed

This document summarizes the research findings and downloaded papers for WiFi 7 (802.11be) ADC specifications targeting 320 MHz channel bandwidth.

---

## Key Findings

### ADC Sampling Frequency
- **Minimum (Nyquist)**: 640 MS/s (2 × 320 MHz)
- **Typical Range**: 640-800 MS/s
- **High-Performance**: Up to 2 GS/s

### Linearity Specifications
- **System EVM**: −46 dB (best reported, JSSC 2024)
- **ADC SFDR**: ≥ 68 dB
- **Resolution**: 10-12 bits typical
- **Modulation**: 4096-QAM (4K-QAM)

### Recommended Architecture
**Pipelined ADC** is the recommended architecture for WiFi 7:
- Speed: 1-2 GS/s capability
- Linearity: 68+ dB SFDR
- Resolution: 10-12 bits
- Power: 50-100 mW @ 1 GS/s

---

## Papers Downloaded

### ✅ Successfully Downloaded (3 papers)

1. **SAR ADC for 802.11ac**
   - File: `docs/papers/sar_adc_80211ac_320msps.pdf`
   - 10-bit, 320 MS/s, 20 nm CMOS
   - Source: IEEE (via Sci-Hub)

2. **Pipelined ADC - 2 GS/s**
   - File: `docs/papers/pipelined_adc_2gsps.pdf`
   - 12-bit, 2 GS/s, 68.24 dB SFDR, 40 nm CMOS
   - Source: Micromachines Journal (direct download)

3. **RF Sampling ADC - 18 GS/s**
   - File: `docs/papers/rf_sampling_adc_18gsps.pdf`
   - 12-bit, 18 GS/s, RF sampling with background calibration
   - Source: IEEE JSSC (via Sci-Hub)

### ❌ Not Available (3 papers)

1. **WiFi 7 Transceiver (JSSC 2024)**
   - Document: 10.1109/jssc.2024.3441858
   - Reason: Paper too new (December 2024), not yet on Sci-Hub
   - Requires: IEEE Xplore subscription

2. **Time-Interleaved ADC - 24 GS/s**
   - Document: 10067793
   - Reason: Not available on Sci-Hub
   - Requires: IEEE Xplore subscription

3. **Sub-Sampling ADC - 12.8 GS/s**
   - Document: 10904786
   - Reason: Not available on Sci-Hub
   - Requires: IEEE Xplore subscription

---

## Documents Created

1. **`wifi7_adc_specifications_and_architectures.md`**
   - Complete specifications document
   - Architecture comparison
   - Design recommendations
   - Paper references with download status

2. **`wifi7_adc_quick_reference.md`**
   - Quick reference summary
   - Key specifications at a glance

3. **`papers/ADC_PAPERS_DOWNLOADED.md`**
   - Detailed list of downloaded papers
   - Download commands used
   - Status of unavailable papers

---

## Next Steps

1. **For unavailable papers**:
   - Access via IEEE Xplore with institutional subscription
   - Check for author preprints on arXiv or ResearchGate
   - Wait for papers to become available on Sci-Hub (may take months)

2. **Additional research**:
   - Search for ISSCC 2023-2025 papers on high-speed ADCs
   - Look for RFIC papers on WiFi 7 receiver designs
   - Review ADC survey databases (e.g., bmurmann/ADC-survey on GitHub)

3. **Design work**:
   - Use downloaded papers as reference for ADC architecture selection
   - Apply linearity specifications to design budget
   - Consider pipelined ADC architecture for WiFi 7 implementation

---

**Research Date**: Based on script execution  
**Script Used**: `download_pdf.py` (via Sci-Hub.st)  
**Total Papers Downloaded**: 3 out of 6 attempted
