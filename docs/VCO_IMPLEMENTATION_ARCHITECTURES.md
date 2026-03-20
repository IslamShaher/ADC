# VCO Implementation Architectures for 5-10 GHz LC-Tank Oscillators

## Overview

This document covers **circuit-level VCO architectures** for LC-tank oscillators in the 5-10 GHz range, suitable for 5 GHz WLAN PLL applications. Focus is on **differential LC-tank VCOs** as they provide the best phase noise performance.

---

## 1. Cross-Coupled Pair LC-Tank VCO (Most Common)

### **1.1 NMOS Cross-Coupled Pair (Standard Topology)**

**Circuit Topology**:
```
        VDD
         |
    [Inductor L]
         |
    +----+----+
    |    |    |
   M1   M2   |
    |    |    |
    +----+----+
         |
    [Varactor Cv]
         |
    [Tail Current Source]
         |
        VSS
```

**Key Components**:
- **M1, M2**: Cross-coupled NMOS pair (negative resistance)
- **L**: Differential inductor (center-tapped or symmetric)
- **Cv**: Varactor for frequency tuning
- **Tail Current Source**: NMOS current source (Ibias)

**Operation**:
- Cross-coupled pair provides **negative resistance** to compensate tank losses
- Oscillation frequency: $f_0 = \frac{1}{2\pi\sqrt{LC}}$
- **Differential output** (Vout+, Vout-)

**Advantages**:
- **Simple topology** (fewer devices)
- **Good phase noise** (symmetric design)
- **Low power** (NMOS-only active devices)
- **Standard in literature** for 5-10 GHz

**Disadvantages**:
- **Limited output swing** (headroom limited by VDD - VGS - VDS,sat)
- **Supply pushing** (sensitivity to VDD variations)

**Design Parameters** (for 10 GHz VCO):
- **Inductor L**: 0.5-1.5 nH (differential, Q > 12-15)
- **Varactor Cv**: 100-300 fF (tuning range ~20%)
- **Tail current**: 2-5 mA (for good phase noise)
- **NMOS size**: W/L optimized for gm and noise

**Phase Noise Performance**:
- @ 1 MHz offset: -109 to -115 dBc/Hz (typical)
- @ 10 MHz offset: -125 to -130 dBc/Hz

**Reference**: Most common topology in ISSCC/JSSC papers for 5-10 GHz range

---

### **1.2 PMOS Cross-Coupled Pair**

**Circuit Topology**:
```
        VDD
         |
    [Tail Current Source]
         |
    [Varactor Cv]
         |
    +----+----+
    |    |    |
   M1   M2   |
    |    |    |
    +----+----+
         |
    [Inductor L]
         |
        VSS
```

**Key Differences from NMOS**:
- PMOS devices at **top** (near VDD)
- Tail current source at **top** (PMOS or current mirror)
- Inductor at **bottom** (near VSS)

**Advantages**:
- **Better supply rejection** (less sensitive to VDD noise)
- **Higher output swing** (headroom near VSS)

**Disadvantages**:
- **Worse phase noise** (PMOS has higher 1/f noise)
- **Lower gm** (PMOS mobility < NMOS)

**When Used**: When supply noise is critical concern

---

### **1.3 Complementary (CMOS) Cross-Coupled Pair**

**Circuit Topology**:
```
        VDD
         |
    [Inductor L]
         |
    +----+----+
    |    |    |
   MP1  MP2  |
    |    |    |
    +----+----+
    |    |    |
   MN1  MN2  |
    |    |    |
    +----+----+
         |
    [Varactor Cv]
         |
        VSS
```

**Key Components**:
- **MP1, MP2**: PMOS cross-coupled pair
- **MN1, MN2**: NMOS cross-coupled pair
- **Both pairs** provide negative resistance

**Advantages**:
- **Highest output swing** (rail-to-rail capability)
- **Best phase noise** (symmetric, low 1/f upconversion)
- **Low supply pushing** (balanced design)

**Disadvantages**:
- **Higher power** (both NMOS and PMOS active)
- **More complex** (4 active devices)
- **Layout complexity** (symmetry critical)

**Design Parameters**:
- **Inductor L**: 0.5-1.5 nH (differential)
- **Varactor Cv**: 100-300 fF
- **Tail current**: 3-6 mA (higher than NMOS-only)
- **Device sizing**: Optimize for symmetry and noise

**Phase Noise Performance**:
- @ 1 MHz offset: -112 to -118 dBc/Hz (best among topologies)
- @ 10 MHz offset: -128 to -135 dBc/Hz

**Reference**: Used in high-performance designs (JSSC 2018 P2 likely uses this or NMOS)

---

## 2. Tail Current Source Design

### **2.1 Simple NMOS Current Source**

**Circuit**:
```
        VDD
         |
    [Resistor/Current Mirror]
         |
        Vbias
         |
        MN_tail
         |
        VSS
```

**Characteristics**:
- **Simple** but **noisy** (thermal noise from tail)
- **1/f noise** upconverts to close-in phase noise
- **Common-mode noise** couples to tank

**Design**: Large W/L to reduce noise, but increases headroom loss

---

### **2.2 Cascode Current Source**

**Circuit**:
```
        VDD
         |
    [Cascode Device]
         |
        Vbias2
         |
        MN_tail
         |
        Vbias1
         |
        VSS
```

**Advantages**:
- **Better supply rejection** (cascode isolates tail from supply)
- **Lower noise** (reduced noise coupling)

**Disadvantages**:
- **More headroom loss** (two devices in series)
- **Higher complexity**

---

### **2.3 Low-Noise Tail with Filtering**

**Circuit**:
```
        VDD
         |
    [RC Filter]
         |
    [Large W/L NMOS]
         |
        VSS
```

**Design Techniques**:
- **Large device** (W/L >> 1) to reduce thermal noise
- **RC filter** on bias line to filter supply noise
- **Separate bias generation** (low-noise reference)

**Critical**: Tail noise is a major contributor to close-in phase noise

---

## 3. Varactor Tuning Architectures

### **3.1 Accumulation-Mode MOS Varactor (AMOS)**

**Structure**: MOS capacitor in accumulation mode

**Characteristics**:
- **High Q** (> 50 at 10 GHz)
- **Wide tuning range** (Cmax/Cmin ~ 2-3)
- **Good linearity** (for small tuning range)
- **Low phase noise** (high Q)

**Tuning Range**: Typically 15-25% of center frequency

**Control Voltage**: 0 to VDD (or negative for wider range)

**Design**: Optimize W/L and oxide thickness for desired C and tuning range

---

### **3.2 Inversion-Mode MOS Varactor (IMOS)**

**Structure**: MOS capacitor in inversion mode

**Characteristics**:
- **Wider tuning range** than AMOS (Cmax/Cmin ~ 3-4)
- **Lower Q** than AMOS (more lossy)
- **Nonlinear** (requires calibration for linear tuning)

**When Used**: When wide tuning range is critical

---

### **3.3 Switched Capacitor Array (Coarse Tuning)**

**Circuit**:
```
    [Varactor Cv_fine] (fine tuning)
         |
    +----+----+----+
    |    |    |    |
   C1   C2   C3  ... (switched capacitors)
    |    |    |    |
   SW1  SW2  SW3
```

**Purpose**: Extend tuning range beyond varactor-only capability

**Design**:
- **Binary-weighted** or **thermometer-coded** switches
- **Low on-resistance** switches (minimize Q degradation)
- **Minimize switch capacitance** (parasitic loading)

**Tuning Strategy**:
- **Coarse tuning**: Switched capacitors (digital control)
- **Fine tuning**: Varactor (analog control from PLL)

**Total Tuning Range**: Can achieve 30-50% with switched array + varactor

---

## 4. Inductor Design for 5-10 GHz

### **4.1 Differential Inductor (Symmetric)**

**Structure**: Two symmetric spiral inductors with center tap

**Key Parameters** (for 10 GHz):
- **Inductance L**: 0.5-1.5 nH (differential)
- **Quality Factor Q**: > 12-15 (target)
- **Self-resonant frequency**: > 20 GHz (well above operating frequency)
- **Differential coupling**: k ≈ 0.3-0.5 (mutual inductance)

**Design Considerations**:
- **Top metal layers** (thick metal, low resistance)
- **Wide traces** (reduce series resistance, improve Q)
- **Symmetry** (critical for differential operation)
- **Shielding** (ground plane below, minimize substrate loss)

**Layout**:
- **Octagonal or circular** (better Q than square)
- **Center tap** for common-mode biasing
- **Guard rings** around inductor (substrate isolation)

---

### **4.2 Transformer-Coupled Inductor**

**Structure**: Two coupled inductors (transformer)

**Advantages**:
- **Higher Q** (better coupling, lower loss)
- **Voltage gain** (if used as transformer)
- **Isolation** (primary/secondary isolation)

**When Used**: High-performance designs requiring best Q

---

## 5. Complete VCO Architecture Examples

### **5.1 Standard NMOS Cross-Coupled VCO (Recommended for 10 GHz)**

**Complete Circuit**:
```
        VDD
         |
    [L: 1 nH, Q>15]
         |
    +----+----+  Vout+
    |    |    |
   M1   M2   |
    |    |    |
    +----+----+  Vout-
         |
    [Cv: AMOS varactor, 200 fF]
         |
    [Vctrl: 0-1.2V]
         |
    [MN_tail: Large W/L, 3 mA]
         |
    [Vbias: Low-noise]
         |
        VSS
```

**Design Specifications**:
- **Frequency**: 10.0-11.8 GHz (tuning range ~18%)
- **Inductor**: 1 nH differential, Q > 15
- **Varactor**: AMOS, 150-250 fF range
- **Tail current**: 3-4 mA
- **Power**: 4-6 mW (from 1.2V supply)
- **Phase noise**: -110 dBc/Hz @ 1 MHz (target)

**Layout Considerations**:
- **Symmetrical layout** (critical for differential operation)
- **Guard rings** around entire VCO
- **Separate supply** (if possible)
- **Minimize routing** (reduce parasitic capacitance)

---

### **5.2 Complementary (CMOS) Cross-Coupled VCO (Best Performance)**

**Complete Circuit**:
```
        VDD
         |
    [L: 1 nH, Q>15]
         |
    +----+----+  Vout+
    |    |    |
   MP1  MP2  |
    |    |    |
    +----+----+
    |    |    |
   MN1  MN2  |
    |    |    |
    +----+----+  Vout-
         |
    [Cv: AMOS varactor, 200 fF]
         |
    [Vctrl: 0-1.2V]
         |
        VSS
```

**Design Specifications**:
- **Frequency**: 10.0-11.8 GHz
- **Inductor**: 1 nH differential, Q > 15
- **Varactor**: AMOS, 150-250 fF
- **Tail current**: 4-5 mA (both pairs active)
- **Power**: 5-7 mW
- **Phase noise**: -115 dBc/Hz @ 1 MHz (best performance)

**Advantages Over NMOS-Only**:
- **Better phase noise** (symmetric, low 1/f upconversion)
- **Higher output swing** (rail-to-rail)
- **Lower supply pushing**

---

## 6. Phase Noise Optimization Techniques

### **6.1 Symmetry for 1/f Noise Reduction**

**Principle**: Symmetric waveforms reduce 1/f noise upconversion (Hajimiri-Lee theory)

**Implementation**:
- **Perfect differential symmetry** (layout matching)
- **Complementary topology** (CMOS cross-coupled)
- **Symmetric biasing** (equal currents in both branches)

---

### **6.2 Tail Current Noise Filtering**

**Techniques**:
- **Large tail device** (reduce thermal noise)
- **RC filter on bias** (filter supply/substrate noise)
- **Cascode tail** (isolate from supply)
- **Separate low-noise bias generation**

---

### **6.3 Supply/Substrate Isolation**

**Techniques**:
- **Guard rings** (P+ or N+ rings around VCO)
- **Deep N-well** (if available, isolate PMOS devices)
- **Separate supply domain** (LDO for VCO supply)
- **Substrate contacts** (minimize substrate resistance)

---

### **6.4 Inductor Q Optimization**

**Techniques**:
- **Top metal layers** (thick metal, low resistance)
- **Wide traces** (reduce series resistance)
- **Ground plane** (minimize substrate loss)
- **Shielding** (metal layers above/below)

---

## 7. Design Flow and Sizing Guidelines

### **7.1 Design Steps**

1. **Select topology**: NMOS or CMOS cross-coupled (CMOS recommended for best performance)
2. **Choose inductor**: Design/simulate inductor for target L and Q
3. **Size varactor**: Calculate C range for desired tuning range
4. **Size active devices**: Optimize for gm (negative resistance) and noise
5. **Design tail current**: Large device, low-noise bias
6. **Layout**: Symmetrical, isolated, minimal parasitics
7. **Simulate**: Phase noise, tuning range, power, supply pushing

---

### **7.2 Sizing Guidelines (for 10 GHz VCO)**

**Inductor**:
- **L**: 0.8-1.2 nH (differential)
- **Q**: > 15 (target)
- **Trace width**: 10-20 μm (top metal)
- **Turns**: 2-3 (octagonal)

**Varactor**:
- **C range**: 150-250 fF (for ~20% tuning)
- **Type**: AMOS (high Q)
- **Size**: Optimize for Cmax/Cmin ratio

**Active Devices (NMOS/PMOS)**:
- **gm**: 5-10 mS per device (sufficient negative resistance)
- **W/L**: Optimize for noise and headroom
- **Finger layout**: Multi-finger for matching

**Tail Current**:
- **Current**: 3-5 mA (for good phase noise)
- **W/L**: Large (reduce noise)
- **Headroom**: Minimize (VDS,sat < 200 mV if possible)

---

## 8. Layout Considerations

### **8.1 Symmetry**

**Critical for**:
- **Differential operation** (common-mode rejection)
- **Phase noise** (symmetric waveforms reduce 1/f upconversion)
- **Spur suppression** (even-order harmonics cancellation)

**Layout Rules**:
- **Perfect mirror symmetry** (left-right or top-bottom)
- **Matching devices** (same orientation, same environment)
- **Symmetric routing** (equal lengths, equal parasitics)

---

### **8.2 Isolation**

**Guard Rings**:
- **P+ guard ring** (p-type substrate) or **N+ guard ring** (n-type)
- **Connected to VSS** (or separate ground)
- **Width**: 2-5 μm
- **Around entire VCO** (including inductor, active devices)

**Deep N-Well** (if available):
- **Isolate PMOS devices** from substrate
- **Reduce substrate coupling**

**Physical Separation**:
- **Distance from PA**: > 100 μm (if possible)
- **Distance from digital**: > 50 μm
- **Separate supply routing**: Isolated from noisy supplies

---

### **8.3 Parasitic Minimization**

**Routing**:
- **Minimize trace lengths** (reduce parasitic L and C)
- **Top metal layers** (lower capacitance to substrate)
- **Wide traces** (lower resistance, but balance with capacitance)

**Capacitance**:
- **Minimize overlap** (reduce parasitic C)
- **Shield sensitive nodes** (if needed)

---

## 9. Performance Targets (for 10 GHz VCO)

| Parameter | Target | Notes |
|-----------|--------|-------|
| **Frequency Range** | 10.0-11.8 GHz | Covers 5.0-5.9 GHz after ÷2 |
| **Tuning Range** | ≥ 18% | With PVT margin |
| **Phase Noise @ 100 kHz** | ≤ -99 dBc/Hz | After ÷2: -105 dBc/Hz |
| **Phase Noise @ 1 MHz** | ≤ -109 dBc/Hz | After ÷2: -115 dBc/Hz |
| **Phase Noise @ 10 MHz** | ≤ -124 dBc/Hz | After ÷2: -130 dBc/Hz |
| **Power** | < 6 mW | From 1.2V supply |
| **Supply Pushing (Kvdd)** | < 50 MHz/V | Minimize sensitivity |
| **Tuning Sensitivity (Kvco)** | 50-150 MHz/V | Moderate (avoid excessive noise) |

---

## 10. Research Papers and References

### **Foundational Theory**

1. **Hajimiri & Lee, JSSC 1998**: "A General Theory of Phase Noise in Electrical Oscillators"
   - ISF (Impulse Sensitivity Function) methodology
   - Explains 1/f noise upconversion
   - Symmetry effects on phase noise
   - File: `docs/papers/Hajimiri_Lee_Phase_Noise_Theory_1998.pdf`

### **Implementation Papers**

2. **JSSC 2018 (P2)**: "A 5.5-7.3 GHz Analog Fractional-N Sampling PLL"
   - LC-tank VCO implementation
   - Achieved 75 fs rms jitter
   - Likely uses NMOS or CMOS cross-coupled topology
   - Link: `https://ieeexplore.ieee.org/document/8428844/`

3. **ISSCC/JSSC papers** (see `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`)
   - Multiple examples of LC-tank VCOs in 5-10 GHz range
   - Typical phase noise: -110 to -120 dBc/Hz @ 1 MHz

---

## 11. Design Checklist

### **Architecture Selection**
- [ ] Topology chosen (NMOS or CMOS cross-coupled)
- [ ] Inductor type selected (differential, transformer)
- [ ] Varactor type selected (AMOS, IMOS, or switched array)

### **Circuit Design**
- [ ] Inductor designed (L, Q, self-resonant frequency)
- [ ] Varactor sized (C range, tuning range)
- [ ] Active devices sized (gm, noise, headroom)
- [ ] Tail current designed (low-noise, filtered)

### **Phase Noise Optimization**
- [ ] Symmetry ensured (differential, layout matching)
- [ ] Tail noise minimized (large device, filtering)
- [ ] Supply/substrate isolation (guard rings, separate supply)
- [ ] Inductor Q optimized (top metal, wide traces)

### **Layout**
- [ ] Symmetrical layout (perfect matching)
- [ ] Guard rings implemented
- [ ] Physical separation from PA/digital
- [ ] Parasitic minimization (short routes, top metal)

### **Verification**
- [ ] Phase noise simulated (meets targets)
- [ ] Tuning range verified (covers frequency range)
- [ ] Supply pushing measured (< 50 MHz/V)
- [ ] Power consumption verified (< 6 mW)

---

## References

- **VCO Architecture Doc**: `docs/VCO_ARCHITECTURE_AND_SPECS.md`
- **VCO Frequency Planning**: `docs/VCO_FREQUENCY_PLANNING_5GHZ_WLAN.md`
- **Paper Survey**: `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
- **VCO Paper Survey**: `docs/VCO_PAPER_SURVEY.csv`
- **Full PLL Report**: `docs/pll_wifi7_5ghz_4096qam_report.md`
