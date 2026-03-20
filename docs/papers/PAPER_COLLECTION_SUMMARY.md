# PLL Paper Collection Summary

This document summarizes all papers collected and analyzed for the Wi-Fi 7 (802.11be) 4096-QAM PLL design project.

## Downloaded Papers (PDFs available in `docs/papers/`)

### 1. JSSC 2018: Analog Fractional-N Sampling PLL (P2)
- **File**: `JSSC_2018_analog_fractionalN_sampling_PLL.pdf`
- **Key Metrics**:
  - Jitter: **75 fs rms** (integrated from **10 kHz to 10 MHz**)
  - FoM: **-249.7 dB**
  - Power: **18.9 mW**
  - Frequency: **5.5-7.3 GHz**
  - Technology: **28 nm CMOS**
  - Fractional spurs: **< -64 dBc**
  - Area: **0.5 mm²**
- **Architecture**: DTC-based analog fractional-N sampling PLL with background gain calibration
- **Relevance**: **Directly relevant** to 5 GHz WLAN LO generation; closest match to our target frequency range
- **Key Features**: Background DTC gain calibration, duty-cycle correction, comparator offset compensation

### 2. IEEE 2022: FoM Benchmarking Paper (P6)
- **File**: `IEEE_2022_FoM_benchmarking_PLL.pdf`
- **Purpose**: Discusses FoM / FoM_T / FoM_J extensions and normalization across architectures
- **Relevance**: Essential for understanding different FoM definitions and fair comparison methodology
- **Key Topics**: Conventional FOM assumptions, alternate FOMs, correlation analysis

### 3. ISSCC 2022: Sub-100 fs 20 GHz BAW PLL (P12)
- **File**: `ISSCC_Sub100fs_20GHz_BAW_PLL.pdf`
- **Key Metrics**:
  - Jitter: **< 100 fs rms**
  - Power: **38 mW**
  - Frequency: **20 GHz**
  - Technology: **65 nm**
- **Architecture**: Fractional-N analog PLL with BAW resonator-based on-chip 2.5 GHz reference
- **Relevance**: Demonstrates high-frequency low-jitter techniques; BAW resonator integration

### 4. Kundert: PLL Phase Noise and Jitter Methodology (P13)
- **File**: `Kundert_PLL_Phase_Noise_Jitter.pdf`
- **Purpose**: Comprehensive methodology for predicting phase noise and jitter using simulation
- **Key Topics**:
  - Phase-domain modeling
  - Noise transfer functions
  - Oscillator characterization
  - Cyclostationary noise in dividers
  - Jitter metrics (synchronous vs. accumulating)
  - Simulation approaches
- **Relevance**: **Foundational reference** for PLL noise modeling and budgeting

## Papers Referenced in Survey (Links Only)

### High-Performance Recent Papers (ISSCC 2025)
- **P4**: PLL-XO co-design, 63.3 fs rms, FoM_J = -255.2 dB @ 4.6 GHz
- **P5**: Digital PLL, 65 fs rms, FoM_jitter = -272 dB @ 10.1 GHz

### State-of-the-Art DTC PLLs
- **P3**: Reverse-concavity variable-slope DTC, 57.3 fs rms, FoM = -252.4 dB @ 8.75 GHz

### WLAN-Class Reference Designs
- **P1**: ISSCC 2015, 170 fs rms, FoM = -245.5 dB, frequency tripler for 802.11abgn/ac
- **P11**: Wi-Fi 7 CP-PLL, 56 fs rms, -65 dBc spur @ 7.5-9.6 GHz (22 nm FD-SOI)

### Methodology References
- **P7, P9**: ESSCIRC 2009 multiphase PLL phase-noise analysis methodology
- **P8**: EURASIP 2006 WLAN synthesizer noise budgeting methodology

## Key Findings from Analysis

### Integration Limits
- **P2 (JSSC 2018)**: Jitter integrated from **10 kHz to 10 MHz** — this is a common range for WLAN-class PLLs
- Our design target uses **1 kHz to 20 MHz** (control/close-in) and **1 kHz to 160 MHz** (wideband/OFDM stress)

### Architecture Trends
1. **DTC-based sampling PLLs** dominate for best FoM at 5-9 GHz (P2, P3)
2. **Background calibration** is essential for DTC gain stability (P2, P3)
3. **CP-PLLs** can still achieve Wi-Fi-7-class performance with advanced nodes and careful spur control (P11)
4. **PLL-XO co-design** shows promise for best FoM_J when including reference power/noise (P4)

### Performance Benchmarks
- **Best FoM (jitter-based)**: -272 dB (P5, digital PLL)
- **Best FoM_J (including XO)**: -255.2 dB (P4, PLL-XO co-design)
- **Best FoM (conventional)**: -252.4 dB (P3, DTC PLL)
- **Best jitter @ 5-7 GHz range**: 75 fs rms (P2, sampling PLL) — **most relevant to our target**

### Spur Performance
- Fractional spurs typically **< -60 dBc** for Wi-Fi-7-class designs
- Best reported: **-63.4 dBc** (P3) and **-64 dBc** (P2)
- Our target: **≤ -60 dBc** worst-case (initial), path to **≤ -63 dBc** (best effort)

## Next Steps

1. **Extract phase-noise plots** from P2 PDF for detailed noise budgeting
2. **Analyze DTC calibration techniques** from P2 and P3 for implementation guidance
3. **Use P6 (FoM paper)** to normalize FoM comparisons across architectures
4. **Reference P13 (Kundert)** for noise transfer function methodology

## Paper Access

- **Downloaded PDFs**: `docs/papers/*.pdf`
- **Extracted metrics**: `docs/papers/*_metrics.txt`
- **Complete survey**: `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
- **IEEE Xplore links**: `docs/papers/IEEE_Xplore_links_for_manual_download.txt`
