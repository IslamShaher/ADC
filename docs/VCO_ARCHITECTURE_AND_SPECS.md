# VCO Architecture and Specifications for 5 GHz WLAN PLL

## VCO Architecture Options for 5 GHz Band

### **1. LC-Tank VCO (Recommended for Low Phase Noise)**

**Architecture**: Differential LC-tank oscillator with cross-coupled pair

**Key Features**:
- **High Q inductor** (on-chip or bondwire) for low phase noise
- **Differential topology** for common-mode noise rejection
- **Varactor tuning** for frequency control
- **Tail current source** with low noise bias

**Advantages**:
- **Best phase noise performance** at 5 GHz (typically -110 to -120 dBc/Hz @ 1 MHz offset)
- **Low 1/f noise upconversion** with symmetric design
- **Good supply/substrate noise rejection** with differential structure

**Disadvantages**:
- **Larger area** (inductor typically 0.1-0.3 mm²)
- **Limited tuning range** (typically 10-20% with varactor-only tuning)
- **Sensitivity to process variations** in inductor Q

**Typical Phase Noise Performance** (from literature):
- @ 100 kHz offset: -95 to -105 dBc/Hz
- @ 1 MHz offset: -110 to -120 dBc/Hz
- @ 10 MHz offset: -125 to -135 dBc/Hz

**Reference Papers**:
- JSSC 2018 (P2): LC-tank VCO in 5.5-7.3 GHz PLL achieving 75 fs rms jitter
- ISSCC/JSSC papers typically use LC-tank for WLAN-band PLLs

---

### **2. Ring Oscillator VCO (Alternative for Compact Design)**

**Architecture**: Multi-stage ring oscillator (typically 3-5 stages)

**Key Features**:
- **Fully integrated** (no external components)
- **Wide tuning range** (can achieve 50%+ with current-starved design)
- **Small area** (< 0.01 mm²)
- **Low power** option

**Advantages**:
- **Very compact** area
- **Wide tuning range** for multi-band coverage
- **No inductor** (process-independent)

**Disadvantages**:
- **Worse phase noise** than LC-tank (typically 10-15 dB worse)
- **Higher 1/f noise upconversion** (waveform asymmetry)
- **More sensitive to supply/substrate noise**

**Typical Phase Noise Performance**:
- @ 100 kHz offset: -85 to -95 dBc/Hz
- @ 1 MHz offset: -100 to -110 dBc/Hz
- @ 10 MHz offset: -115 to -125 dBc/Hz

**Reference Papers**:
- Ring-VCO-based PLL achieving 440 fs rms jitter (IEEE paper)
- Used in some compact PLL designs but typically not for Wi-Fi-7-class jitter targets

---

### **3. Hybrid/Coupled VCO Architectures**

**Architecture**: Multiple coupled oscillators or hybrid LC-ring

**Key Features**:
- **Coupled LC-tanks** for multiphase outputs
- **Hybrid topologies** combining LC and ring benefits

**Use Cases**:
- Multiphase clock generation
- Specialized applications requiring specific phase relationships

---

## VCO Phase Noise Specifications (Targets)

### **Phase Noise Mask Requirements**

Based on the PLL jitter budget (60 fs rms nominal, 70 fs rms worst-case for VCO contribution) and assuming a loop bandwidth of ~1.5 MHz, the VCO phase noise must meet:

| Offset Frequency | Phase Noise Target (dBc/Hz) | Notes |
|-----------------|----------------------------|-------|
| **100 kHz** | **≤ -105 dBc/Hz** (nominal)<br>**≤ -100 dBc/Hz** (worst-case) | Close-in phase noise; affects CPE in OFDM |
| **1 MHz** | **≤ -115 dBc/Hz** (nominal)<br>**≤ -110 dBc/Hz** (worst-case) | Near loop bandwidth; critical for integrated jitter |
| **10 MHz** | **≤ -130 dBc/Hz** (nominal)<br>**≤ -125 dBc/Hz** (worst-case) | Far-out phase noise; affects ICI in OFDM |
| **100 MHz** | **≤ -140 dBc/Hz** | Wideband noise floor |

**Integration**: These phase noise values must integrate to ≤ 60 fs rms (nominal) or ≤ 70 fs rms (worst-case) over the frequency range where VCO noise dominates (typically > loop bandwidth, i.e., > 1.5 MHz).

---

### **Integrated Phase Noise Requirements**

**Integration Bands** (as defined in the PLL design):

1. **Control/Close-in Band**: 1 kHz - 20 MHz
   - VCO contribution: Dominant for offsets > 1.5 MHz (loop BW)
   - Target integrated jitter: ≤ 60 fs rms (nominal)

2. **Wideband OFDM Band**: 1 kHz - 160 MHz
   - VCO contribution: Dominant for offsets > 1.5 MHz
   - Target integrated jitter: ≤ 60 fs rms (nominal)

**Calculation Method**:
$$\sigma_\phi^2 = 2\int_{f_1}^{f_2} 10^{L(f)/10} df$$

$$\sigma_t = \frac{\sigma_\phi}{2\pi f_{LO}}$$

Where:
- $L(f)$ = SSB phase noise in dBc/Hz
- $f_1, f_2$ = Integration limits
- $f_{LO}$ = 5 GHz (output frequency)

---

## VCO Design Specifications

### **Frequency Specifications**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Tuning Range** | ≥ 5.0 - 5.9 GHz | With PVT margin |
| **Extended Range** | 5.0 - 6.0 GHz | If covering 6 GHz band |
| **Kvco** | Moderate (50-150 MHz/V typical) | Avoid excessive control-node noise / supply pushing |
| **Tuning Linearity** | Minimize nonlinearity | Reduces spurs and calibration complexity |

### **Phase Noise Specifications**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **@ 100 kHz** | ≤ -105 dBc/Hz (nominal)<br>≤ -100 dBc/Hz (worst-case) | Close-in phase noise |
| **@ 1 MHz** | ≤ -115 dBc/Hz (nominal)<br>≤ -110 dBc/Hz (worst-case) | Near loop bandwidth |
| **@ 10 MHz** | ≤ -130 dBc/Hz (nominal)<br>≤ -125 dBc/Hz (worst-case) | Far-out phase noise |
| **Integrated Jitter** | ≤ 60 fs rms (nominal)<br>≤ 70 fs rms (worst-case) | Over offsets > loop BW |

### **Power and Area**

| Parameter | Target | Notes |
|-----------|--------|-------|
| **VCO Power** | < 5-8 mW | Typical for LC-tank at 5 GHz |
| **Area** | < 0.3 mm² | Including inductor (LC-tank) or < 0.01 mm² (ring) |

### **Supply and Substrate Noise Rejection**

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Supply Pushing (Kvdd)** | < 50 MHz/V | Minimize sensitivity to supply noise |
| **Substrate Coupling** | Isolated tank | Guard rings, deep N-well if available |
| **Common-Mode Rejection** | High | Differential topology required |

---

## VCO Architecture Selection for 5 GHz WLAN

### **Recommended: LC-Tank Differential VCO**

**Rationale**:
1. **Best phase noise performance** required for ≤ 80 fs rms total PLL jitter
2. **5 GHz frequency** is well-suited for on-chip inductors (reasonable Q)
3. **WLAN applications** prioritize phase noise over area
4. **Reference designs** (JSSC 2018 P2) use LC-tank for similar specs

**Design Considerations**:
- **Inductor Q**: Target Q > 15-20 at 5 GHz for good phase noise
- **Varactor design**: Optimize for tuning range vs. phase noise trade-off
- **Tail current**: Low-noise bias, consider current reuse techniques
- **Symmetry**: Critical for minimizing 1/f noise upconversion
- **Isolation**: Guard rings, separate supply if possible

---

## Phase Noise Theory and Design Guidelines

### **Hajimiri-Lee Phase Noise Model**

**Key Principles** (from Hajimiri & Lee, JSSC 1998):
1. **Time-variant system**: Oscillators are periodically time-varying, not LTI
2. **Impulse Sensitivity Function (ISF)**: Describes noise-to-phase conversion
3. **1/f noise upconversion**: Depends on waveform symmetry
4. **Noise sources**: Thermal, flicker, and external (supply/substrate)

**Design Implications**:
- **Symmetric waveforms** reduce 1/f noise upconversion
- **Low noise during zero crossings** (where ISF is maximum)
- **Supply/substrate isolation** critical for low phase noise

### **Phase Noise vs. Jitter Relationship**

For a given phase noise profile $L(f)$:

**RMS Phase Error**:
$$\sigma_\phi^2 = 2\int_{f_1}^{f_2} 10^{L(f)/10} df$$

**RMS Time Jitter**:
$$\sigma_t = \frac{\sigma_\phi}{2\pi f_{LO}}$$

**Example**: For 60 fs rms jitter at 5 GHz:
$$\sigma_\phi = 2\pi \cdot 5 \cdot 10^9 \cdot 60 \cdot 10^{-15} \approx 1.88 \text{ mrad}$$

This corresponds to an integrated phase noise of approximately:
$$\sigma_\phi^2 \approx 3.5 \cdot 10^{-6} \text{ rad}^2$$

---

## Research Papers on VCO Architectures

### **Foundational Theory**

1. **Hajimiri & Lee, JSSC 1998**: "A General Theory of Phase Noise in Electrical Oscillators"
   - Foundational theory of phase noise
   - ISF (Impulse Sensitivity Function) methodology
   - Explains 1/f noise upconversion mechanisms
   - Link: `https://people.engr.tamu.edu/spalermo/ecen620/general_pn_theory_hajimiri_jssc_1998.pdf`

### **VCO Design Papers (5-6 GHz Band)**

2. **JSSC 2018 (P2)**: "A 5.5-7.3 GHz Analog Fractional-N Sampling PLL"
   - LC-tank VCO achieving 75 fs rms jitter
   - Phase noise data: Integrated from 10 kHz to 10 MHz
   - 28 nm CMOS implementation
   - Link: `https://ieeexplore.ieee.org/document/8428844/`

3. **ISSCC/JSSC papers on WLAN PLLs** (see `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`)
   - Multiple references using LC-tank VCOs for 5-9 GHz range
   - Typical phase noise: -110 to -120 dBc/Hz @ 1 MHz

### **Ring Oscillator VCO Papers**

4. **Ring-VCO-based PLL**: 440 fs rms jitter demonstration
   - Shows ring VCO can achieve reasonable jitter
   - Typically 10-15 dB worse phase noise than LC-tank
   - Link: `https://ieeexplore.ieee.org/document/9380645/`

### **Standards and Measurement**

5. **IEEE Standard 2414-2020**: "Jitter and Phase Noise"
   - Formal definitions and measurement methodologies
   - Integration limits for jitter calculation
   - Link: `https://ieeexplore.ieee.org/document/9364950`

6. **Phase Noise Integration Limits**: IEEE paper on jitter calculation
   - Discusses proper integration limits
   - Link: `https://ieeexplore.ieee.org/document/9937231/`

---

## VCO Design Checklist

### **Architecture Selection**
- [ ] LC-tank VCO selected (recommended for 5 GHz WLAN)
- [ ] Differential topology for common-mode rejection
- [ ] Symmetric design for low 1/f upconversion

### **Phase Noise Targets**
- [ ] @ 100 kHz: ≤ -105 dBc/Hz (nominal)
- [ ] @ 1 MHz: ≤ -115 dBc/Hz (nominal)
- [ ] @ 10 MHz: ≤ -130 dBc/Hz (nominal)
- [ ] Integrated jitter: ≤ 60 fs rms (nominal, offsets > loop BW)

### **Frequency Specifications**
- [ ] Tuning range: ≥ 5.0 - 5.9 GHz (with PVT margin)
- [ ] Kvco: Moderate (50-150 MHz/V)
- [ ] Tuning linearity: Minimize nonlinearity

### **Noise Isolation**
- [ ] Supply pushing: < 50 MHz/V
- [ ] Substrate isolation: Guard rings, deep N-well
- [ ] Separate supply domain if possible

### **Power and Area**
- [ ] Power: < 5-8 mW
- [ ] Area: < 0.3 mm² (including inductor)

---

## References

- **Full PLL Report**: `docs/pll_wifi7_5ghz_4096qam_report.md`
- **Paper Survey**: `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
- **Noise Budget**: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
- **Architecture Summary**: `docs/ARCHITECTURE_AND_SPECS_SUMMARY.md`
