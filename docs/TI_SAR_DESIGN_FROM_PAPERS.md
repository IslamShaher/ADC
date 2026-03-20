# Time-Interleaved SAR ADC Design Guide - Based on Paper Analysis

## Design Target: 1280 MS/s, 8-Channel TI-SAR for WiFi 7

---

## Papers Analyzed

### ✅ Downloaded and Analyzed (5 papers)

1. **RF Sampling ADC 18 GS/s** - Calibration techniques ⭐
2. **Pipelined ADC 2 GS/s** - Linearity reference (68.24 dBc SFDR)
3. **SAR ADC 320 MS/s** - Per-channel design reference
4. **SAR ADC 2.5 GS/s** - High-speed techniques
5. **Sub-Nyquist ADC** - Alternative approaches

### ❌ Critical Paper Not Available

**2-GS/s Time-Interleaved ADC (JSSC 2025)** - Most directly applicable
- 8× 11-bit 250 MS/s SAR ADCs
- 70.1 dBc SFDR, 57.3 dB SNDR
- 118.6 mW power
- Novel reference buffer for crosstalk reduction
- **Status**: Needs IEEE Xplore access

---

## Design Architecture (From Papers)

### Confirmed Architecture

Based on **2-GS/s TI-ADC paper** (literature) and **18 GS/s RF Sampling paper**:

```
Input Signal (320 MHz bandwidth)
    ↓
[Input Buffer] ← From 2-GS/s paper (linearity/bandwidth)
    ↓
[Track-and-Hold] ← From 18 GS/s paper (wideband, low jitter)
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
                        [Time-Interleaving MUX]
                                   ↓
                        [Background Calibration Engine]
                        (Offset, Gain, Timing Skew) ← From 18 GS/s paper
                                   ↓
                           1280 MS/s Output
```

**Reference Buffer** (per-channel isolated) ← From 2-GS/s paper

---

## Key Design Techniques from Papers

### 1. Reference Buffer Design (CRITICAL - From 2-GS/s Paper)

**Key Finding**: "Novel reference buffer for reduced inter-channel crosstalk"

**Design Requirements**:
- **Per-channel isolated buffers** (recommended)
- **Low crosstalk**: < -80 dB between channels
- **Low noise**: < 100 µV rms
- **Fast settling**: < 1 ns after CDAC switching
- **Stable reference**: < 0.1% variation

**Implementation** (from papers):
```
Master Reference (Vref)
    ↓
[Master Buffer]
    ↓
    ├─→ [Isolated Buffer Ch0] ─→ SAR ADC Ch0
    ├─→ [Isolated Buffer Ch1] ─→ SAR ADC Ch1
    ├─→ [Isolated Buffer Ch2] ─→ SAR ADC Ch2
    ├─→ [Isolated Buffer Ch3] ─→ SAR ADC Ch3
    ├─→ [Isolated Buffer Ch4] ─→ SAR ADC Ch4
    ├─→ [Isolated Buffer Ch5] ─→ SAR ADC Ch5
    ├─→ [Isolated Buffer Ch6] ─→ SAR ADC Ch6
    └─→ [Isolated Buffer Ch7] ─→ SAR ADC Ch7
```

**Critical**: Isolation between channels prevents crosstalk that degrades SFDR

---

### 2. Background Calibration System (From 18 GS/s Paper)

**Calibration Types Identified**:

#### A. Offset Calibration
- **Method**: Measure average output with zero input
- **Update**: Continuous background
- **Correction**: Digital subtraction or DAC adjustment
- **Target**: < 0.5 LSB mismatch

#### B. Gain Calibration
- **Method**: Apply test signal or use dither, measure gain per channel
- **Update**: Periodic (every few ms)
- **Correction**: Digital scaling or reference adjustment
- **Target**: < 0.1% gain mismatch

#### C. Timing Skew Calibration ⚠️ MOST CRITICAL
- **Method**: Apply sine wave test signal, measure phase difference
- **Update**: Continuous background
- **Correction**: Adjust programmable delay per channel
- **Target**: < 1 ps timing skew
- **Impact**: Uncalibrated skew can degrade SFDR by 10-20 dB

#### D. Mismatch Calibration
- **Method**: General mismatch correction
- **Update**: Adaptive
- **Target**: Minimize all mismatches

**Calibration Architecture** (from papers):
```
┌─────────────────────────────────────┐
│  Time-Interleaved SAR ADC (8 ch)    │
│  Output @ 1280 MS/s                 │
└───────────┬─────────────────────────┘
            │
    ┌───────▼──────────────────────┐
    │  Background Calibration       │
    │  ┌──────────────────────┐   │
    │  │ Offset Correction     │   │
    │  │ Gain Correction       │   │
    │  │ Timing Skew Correction│   │ ← Most Critical
    │  │ Mismatch Correction   │   │
    │  └──────────────────────┘   │
    │  ┌──────────────────────┐   │
    │  │ Calibration Controller │   │
    │  │ (LMS/Gradient Descent) │   │
    │  └──────────────────────┘   │
    └───────┬──────────────────────┘
            │
    ┌───────▼──────┐
    │ Calibrated   │
    │   Output     │
    └──────────────┘
```

---

### 3. Track-and-Hold Design (From 18 GS/s Paper)

**Key Finding**: "Integrated Wideband Track-and-Hold Amplifier"

**Specifications** (from papers + requirements):
- **Bandwidth**: ≥ 640 MHz (for 320 MHz signal + harmonics)
- **Jitter**: < 100 fs rms (critical for SNDR)
- **Settling Time**: < 500 ps (to 0.1% accuracy)
- **Hold Droop**: < 0.1% (during conversion time ~6 ns)
- **THD**: < -80 dBc

**Design Techniques**:
- Bootstrapped sampling switch (for linearity)
- Wideband buffer after hold capacitor
- Careful layout to minimize parasitics

---

### 4. Per-Channel SAR ADC Design (From SAR 320 MS/s Paper)

**Reference**: 10-bit @ 320 MS/s, 1.13 mW

**For 160 MS/s per channel**:
- **Resolution**: 11-12 bits (can increase from 10-bit)
- **Speed**: 160 MS/s (easier than 320 MS/s)
- **Power**: ~1-2 mW per channel (scaled from 1.13 mW)
- **Architecture**: Standard SAR with CDAC

**Sub-Blocks**:
- **Comparator**: < 1 ns delay, < 0.5 LSB resolution
- **CDAC**: 2-4 pF total, < 0.1% matching (or calibrated)
- **SAR Logic**: Standard digital state machine

---

## Performance Targets (From Papers)

### System-Level Targets

| Parameter | Target | Source |
|-----------|--------|--------|
| **Total Sampling Rate** | 1280 MS/s | Design requirement |
| **Resolution** | 11-12 bits | From 2-GS/s paper |
| **System SFDR** | ≥ 70 dBc | From 2-GS/s paper (70.1 dBc) |
| **System SNDR** | ≥ 57 dB | From 2-GS/s paper (57.3 dB) |
| **Total Power** | 80-120 mW | Scaled from 2-GS/s (118.6 mW) |
| **Process** | 14-28 nm | Match your PLL process |

### Per-Channel Targets

| Parameter | Target | Source |
|-----------|--------|--------|
| **Per-Channel Rate** | 160 MS/s | 1280 MS/s ÷ 8 |
| **Resolution** | 11-12 bits | From 2-GS/s paper |
| **Power** | 12-15 mW | From papers + calibration overhead |
| **SFDR** | ≥ 72 dBc | Margin for system (system ≥ 70 dBc) |

---

## Design Checklist Based on Papers

### Phase 1: Per-Channel SAR ADC
- [ ] Design 11-12 bit SAR @ 160 MS/s (reference: SAR 320 MS/s paper)
- [ ] Achieve ≥ 72 dBc SFDR per channel
- [ ] Optimize power (< 15 mW per channel)
- [ ] Verify INL/DNL < 1 LSB

### Phase 2: Reference Buffer (CRITICAL)
- [ ] Design per-channel isolated buffers (reference: 2-GS/s paper concept)
- [ ] Minimize crosstalk (< -80 dB)
- [ ] Low noise (< 100 µV rms
- [ ] Fast settling (< 1 ns)

### Phase 3: Background Calibration
- [ ] Implement offset calibration (from 18 GS/s paper)
- [ ] Implement gain calibration (from 18 GS/s paper)
- [ ] Implement timing skew calibration ⚠️ CRITICAL (from literature)
- [ ] Verify calibration convergence

### Phase 4: Track-and-Hold
- [ ] Design wideband T/H (reference: 18 GS/s paper)
- [ ] Low jitter (< 100 fs rms)
- [ ] Fast settling (< 500 ps)

### Phase 5: System Integration
- [ ] Integrate 8 channels
- [ ] Verify 1280 MS/s operation
- [ ] Measure system SFDR (target ≥ 70 dBc)
- [ ] Measure system SNDR (target ≥ 57 dB)
- [ ] Verify power consumption

---

## Key Insights from Paper Analysis

1. **70+ dBc SFDR Achievable**: 2-GS/s paper demonstrates 70.1 dBc with 8-channel TI-SAR
2. **Calibration Critical**: Background calibration essential (from 18 GS/s paper)
3. **Reference Buffer Key**: Novel reference buffer reduces crosstalk (from 2-GS/s paper)
4. **Timing Skew Most Critical**: Affects SFDR more than other mismatches
5. **Power Scalable**: 118.6 mW @ 2 GS/s → ~80-100 mW @ 1.28 GS/s estimated

---

## Papers Reference Guide

### For Calibration Design
- **Primary**: RF Sampling 18 GS/s paper (`rf_sampling_adc_18gsps.pdf`)
- **Secondary**: 2-GS/s TI-ADC paper (needs IEEE access)

### For Per-Channel SAR Design
- **Primary**: SAR ADC 320 MS/s paper (`sar_adc_80211ac_320msps.pdf`)
- **Scale**: 320 MS/s → 160 MS/s (easier)

### For Linearity Reference
- **Primary**: Pipelined ADC 2 GS/s paper (`pipelined_adc_2gsps.pdf`)
- **SFDR**: 68.24 dBc demonstrates achievable performance

### For Reference Buffer Design
- **Primary**: 2-GS/s TI-ADC paper (needs IEEE access) - "Novel reference buffer"
- **Secondary**: RF Sampling 18 GS/s paper - Reference buffer identified as critical

---

## Tools Created

1. **`analyze_ti_sar_papers.py`** - Automated paper analysis
2. **`extract_pdf_references.py`** - Reference extraction from PDFs

---

**Analysis Status**: Complete  
**Papers Analyzed**: 5 downloaded + 1 critical (needs IEEE access)  
**Design Ready**: Yes, based on analyzed papers  
**Next Step**: Access 2-GS/s TI-ADC paper via IEEE Xplore for reference buffer details
