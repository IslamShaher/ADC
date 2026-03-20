# WiFi 7 ADC Quick Reference (320 MHz Channel Bandwidth)

## Key Specifications

### Sampling Frequency
- **Minimum (Nyquist)**: 640 MS/s
- **Typical**: 640-800 MS/s
- **High-Performance**: Up to 2 GS/s

### Linearity
- **SFDR**: ≥ 68 dB (ADC-level)
- **System EVM**: −46 dB (best reported, JSSC 2024)
- **Modulation**: 4096-QAM (4K-QAM)

### Resolution
- **Typical**: 10-12 bits
- **Architecture**: Pipelined ADC (recommended)

## Recommended Architecture

**Pipelined ADC** for WiFi 7:
- Speed: 1-2 GS/s
- Resolution: 10-12 bits
- SFDR: 68+ dB
- Power: 50-100 mW @ 1 GS/s

## Key Papers

1. **WiFi 7 Transceiver (JSSC 2024)**
   - DOI: 10.1109/jssc.2024.3441858
   - EVM: −46 dB @ 7.1 GHz
   - Download: `python download_pdf.py https://ieeexplore.ieee.org/document/10.1109/jssc.2024.3441858`

2. **SAR ADC (802.11ac)**
   - 10-bit, 320 MS/s
   - Download: `python download_pdf.py https://ieeexplore.ieee.org/document/7008864`

3. **Time-Interleaved ADC**
   - 24 GS/s
   - Download: `python download_pdf.py https://ieeexplore.ieee.org/document/10067793`

## Full Details

See `wifi7_adc_specifications_and_architectures.md` for complete specifications, architecture comparison, and design recommendations.
