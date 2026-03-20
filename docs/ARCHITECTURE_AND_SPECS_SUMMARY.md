# PLL Architecture and Specifications Summary

## Required Architecture

### **Baseline A (Recommended): Analog Fractional-N Sampling PLL**

**Architecture Type**: Analog fractional-N sampling PLL / sampling-PD PLL

**Key Components**:
- **Analog loop** (Type-II, 3rd-4th order)
- **Fractional control** assisted by **sampling/DTC** (Digital-to-Time Converter)
- **Background DTC gain calibration** (essential for PVT stability)
- **Sampling phase detector** (instead of traditional PFD/CP)

**Why This Architecture?**
- **Best Figure of Merit (FoM)** for 5-9 GHz WLAN applications
- **Best spur control** at low power
- **Already demonstrated** at WLAN frequencies with sub-100 fs jitter
- **Reference**: JSSC 2018 paper (P2) achieved 75 fs rms @ 5.5-7.3 GHz with -249.7 dB FoM

**Architecture Block Diagram** (conceptual):
```
Reference (40 MHz) → [DTC] → [Sampling PD] → [Loop Filter] → [VCO] → Output (5 GHz)
                              ↑                                    ↓
                              └──────── [Divider + ΣΔ Modulator] ──┘
```

**Key Features**:
- DTC-based fractional-N control
- Background gain calibration for DTC
- Duty-cycle correction
- Comparator offset compensation

---

### **Baseline B (Fallback): Type-II CP Fractional-N PLL**

**Architecture Type**: Traditional charge-pump PLL with fractional-N control

**Key Components**:
- **Phase-Frequency Detector (PFD)**
- **Charge Pump (CP)**
- **Loop Filter** (passive, 3rd-4th order)
- **VCO** (LC-tank recommended)
- **ΣΔ Modulator** for fractional control

**When to Use**: If sampling-PD implementation complexity is undesired

**Trade-offs**: Typically worse FoM and spur control unless extra calibration is added

---

## Specifications

### **System-Level Specifications**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Output Frequency** | 5.0 - 5.9 GHz | WLAN 5 GHz band coverage; extendable to 6 GHz |
| **Channel Bandwidth** | 320 MHz | 802.11be (Wi-Fi 7) |
| **Modulation** | 4096-QAM | EVM limit: -38 dB |
| **LO Jitter (rms)** | **≤ 80 fs @ 5 GHz** (nominal) | Integrated jitter; includes spurs |
| **LO Jitter (worst-case)** | **≤ 95 fs @ 5 GHz** | PVT + coupling + calibration residuals |
| **Integration Band** | 1 kHz - 20 MHz (control)<br>1 kHz - 160 MHz (wideband) | Two ranges for different OFDM effects |

### **Loop-Level Specifications**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Loop Type** | Type-II, 3rd-4th order | Standard for fractional-N PLLs |
| **Reference Frequency** | 40 MHz | Crystal-derived (practical WLAN anchor) |
| **Divider Ratio (N)** | ~125 | For 5 GHz / 40 MHz (fractional-N for fine channels) |
| **Loop Bandwidth** | 0.5 - 3 MHz (programmable) | Start at ~1.5 MHz nominal |
| **Phase Margin** | ≥ 55° (nominal)<br>≥ 45° (worst-case PVT) | Stability requirement |

### **Spur Specifications**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Fractional Spurs** | ≤ -60 dBc (initial target)<br>≤ -63 dBc (best effort) | Worst-case across all channels |
| **Reference Spurs** | Minimize | Duty-cycle distortion control required |

### **Component-Level Specifications**

#### **VCO**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Tuning Range** | ≥ 5.0 - 5.9 GHz | With PVT margin; wider if covering 6 GHz |
| **Kvco** | Moderate | Avoid excessive control-node noise / supply pushing |
| **Phase Noise** | To be defined @ 100 kHz, 1 MHz, 10 MHz | Once loop BW is chosen; must integrate to VCO budget |
| **VCO Jitter Budget** | 60 fs rms (nominal)<br>70 fs rms (worst-case) | Out-of-band contribution |

#### **Reference / XO Path**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **XO Jitter** | To be specified | Integrated jitter after buffering |
| **Duty-Cycle Distortion** | Minimize | Critical for spur control |
| **Isolation** | High | Prevent buffer switching noise coupling into VCO |
| **Reference Jitter Budget** | 25 fs rms (nominal)<br>35 fs rms (worst-case) | In-band contribution |

#### **Phase Detector / PFD/CP** (if Baseline B)

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Dead Zone** | Small | Avoid excess in-band noise / reference spurs |
| **Current Matching** | Tight | Primarily for spur control |
| **PFD/CP Jitter Budget** | 25 fs rms (nominal)<br>30 fs rms (worst-case) | In-band noise floor |

#### **Divider / Fractional Modulator**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Fractional Spurs** | ≤ -60 dBc (worst-case) | Across all channels, especially near integer boundaries |
| **Quantization Noise** | Shaped out of band | ΣΔ modulator design |
| **Idle Tones** | Avoid strong tones | Background calibration should bound them |
| **Divider Jitter Budget** | 35 fs rms (nominal)<br>40 fs rms (worst-case) | Includes divider + ΣΔ + DTC nonlinearity |

### **Noise Budget Summary**

**Total Jitter Budget (RSS quadrature sum)**:
- **Nominal**: ≤ 80 fs rms (RSS of components ≈ 79.4 fs)
- **Worst-case**: ≤ 95 fs rms (RSS of components ≈ 94.1 fs)

**Component Allocations** (nominal / worst-case):

| Component | Nominal (fs) | Worst-Case (fs) | Dominant Frequency Range |
|-----------|-------------|-----------------|-------------------------|
| **VCO** | 60 | 70 | > Loop BW (out-of-band) |
| **Reference/XO** | 25 | 35 | < Loop BW (in-band) |
| **PFD/CP/Loop Filter** | 25 | 30 | < Loop BW (in-band) |
| **Divider/Fractional** | 35 | 40 | Around loop BW and higher |
| **Spur (equiv. jitter)** | 15 | 15 | Mixed (separate dBc limits) |

### **Power and Area Targets** (from reference designs)

| Parameter | Target | Reference |
|-----------|--------|-----------|
| **Power** | < 20 mW | JSSC 2018 (P2): 18.9 mW |
| **Area** | < 1 mm² | JSSC 2018 (P2): 0.5 mm² |

### **Figure of Merit (FoM) Target**

| Parameter | Target | Reference |
|-----------|--------|-----------|
| **FoM** | > -250 dB | JSSC 2018 (P2): -249.7 dB<br>JSSC 2024 (P3): -252.4 dB |

---

## Critical Design Challenges

1. **Fractional Spurs**: DTC nonlinearity, ΣΔ idle tones → target ≤ -60 dBc
2. **DTC Gain/Linearity Drift**: PVT variations → background calibration required
3. **Reference Duty-Cycle Distortion**: → spurs → careful buffer design
4. **Supply/Substrate Coupling**: → VCO tank/control node noise → isolation critical

---

## Acceptance Tests

1. **SSB Phase Noise**: Measure from 1 kHz to 100 MHz offsets
2. **Integrated Phase Noise / RMS Jitter**: 
   - Integration limits: 1 kHz - 20 MHz (control) and 1 kHz - 160 MHz (wideband)
   - Include spurs in measurement methodology
3. **Spurs**: 
   - Reference spurs
   - Fractional spurs across channels (especially near integer boundaries)
4. **Lock Time**: Representative channel hop (meet WLAN requirements)

---

## Reference Documents

- **Full Report**: `docs/pll_wifi7_5ghz_4096qam_report.md`
- **Design Sheet**: `docs/pll_wifi7_5ghz_4096qam_design_sheet.md`
- **Noise Budget**: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
- **Paper Survey**: `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
