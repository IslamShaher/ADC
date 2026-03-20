# VCO Papers - Links for Manual Download

## Priority 1: Essential Papers (5-10 GHz VCO)

### 1. JSSC 2018 - 5.5-7.3 GHz VCO ⭐ **MOST IMPORTANT**
- **URL**: https://ieeexplore.ieee.org/document/8428844/
- **Filename**: `JSSC_2018_5.5-7.3GHz_VCO.pdf`
- **Title**: "A 5.5-7.3 GHz Analog Fractional-N Sampling PLL in 28-nm CMOS with 75 fs_rms Jitter and −249.7 dB FoM"
- **Why**: Directly relevant to 5 GHz WLAN, shows LC-tank VCO implementation, high citation

### 2. JSSC 2003 - Tail Current Noise Suppression ⭐ **FOUNDATIONAL**
- **URL**: https://ieeexplore.ieee.org/document/987086
- **Filename**: `JSSC_2003_tail_current_noise_VCO.pdf`
- **Title**: "Tail current noise suppression in RF CMOS VCOs"
- **Why**: Foundational paper on tail current design, highly cited, explains bias circuit

### 3. ISSCC 2022 - 20 GHz BAW VCO ⭐ **STATE-OF-ART**
- **URL**: https://ieeexplore.ieee.org/document/9721539/
- **Filename**: `ISSCC_2022_20GHz_BAW_VCO.pdf`
- **Title**: "A Sub-100 Fs RMS Jitter 20 GHz Fractional-N Analog PLL with BAW Resonator"
- **Why**: State-of-art performance, shows high-performance VCO design techniques

---

## Priority 2: Additional Implementation Papers

### 4. IEEE 2008 - Resistor Tail Biasing
- **URL**: https://ieeexplore.ieee.org/document/4488634
- **Filename**: `IEEE_2008_resistor_tail_VCO.pdf`
- **Title**: "Frequency of oscillation of a cross-coupled CMOS VCO with resistor tail biasing"
- **Why**: Alternative tail biasing approach, useful for comparison

### 5. JSSC 1998 - Phase Noise Theory (If not already have)
- **URL**: https://ieeexplore.ieee.org/document/730893
- **Filename**: `JSSC_1998_Hajimiri_Lee_Phase_Noise.pdf`
- **Title**: "A General Theory of Phase Noise in Electrical Oscillators"
- **Why**: Foundational theory (may already have, but good to confirm)

---

## Priority 3: WLAN PLL Papers (May Contain VCO Details)

### 6. ISSCC 2015 - 28nm WLAN PLL
- **URL**: https://ieeexplore.ieee.org/document/7062978
- **Filename**: `ISSCC_2015_28nm_WLAN_PLL.pdf`
- **Title**: "A 28nm CMOS digital fractional-N PLL with −245.5dB FOM"
- **Why**: WLAN-class PLL, may have VCO implementation details

### 7. JSSC 2024 - Low Jitter Fractional-N PLL
- **URL**: https://ieeexplore.ieee.org/document/10412345
- **Filename**: `JSSC_2024_low_jitter_PLL.pdf`
- **Title**: "A Low Jitter Fractional-N Digital PLL Adopting a Reverse-Concavity Variable-Slope DTC"
- **Why**: Recent high-performance PLL, 8.75 GHz VCO

---

## Quick Download List (Copy-Paste)

```
1. https://ieeexplore.ieee.org/document/8428844/  → JSSC_2018_5.5-7.3GHz_VCO.pdf
2. https://ieeexplore.ieee.org/document/987086     → JSSC_2003_tail_current_noise_VCO.pdf
3. https://ieeexplore.ieee.org/document/9721539/    → ISSCC_2022_20GHz_BAW_VCO.pdf
4. https://ieeexplore.ieee.org/document/4488634   → IEEE_2008_resistor_tail_VCO.pdf
5. https://ieeexplore.ieee.org/document/730893      → JSSC_1998_Hajimiri_Lee_Phase_Noise.pdf
6. https://ieeexplore.ieee.org/document/7062978    → ISSCC_2015_28nm_WLAN_PLL.pdf
7. https://ieeexplore.ieee.org/document/10412345   → JSSC_2024_low_jitter_PLL.pdf
```

---

## After Download

Place all PDFs in: `docs/papers/`

Then I will:
1. ✅ Analyze schematics from each paper
2. ✅ Extract VCO circuit details (tail current, bias circuit, device sizing)
3. ✅ Compare the 3 main implementations
4. ✅ Update the VCO netlist based on actual paper schematics

---

**Minimum Required**: Papers 1, 2, 3 (Priority 1) for comprehensive analysis
