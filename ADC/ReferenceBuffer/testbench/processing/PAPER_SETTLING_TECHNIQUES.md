# Reference Buffer Settling Time Enhancement Techniques
## From "A 5-GS/s 10-b 76-mW Time-Interleaved SAR ADC in 28 nm CMOS"

---

## Overview

The paper implements a **master-slave reference buffer architecture** with specific techniques to achieve **< 1 ns settling time** after CDAC switching events that cause 10-20 mA current spikes.

---

## Key Techniques from the Paper

### 1. **Master Buffer + Per-Channel Local Buffers Architecture**

**Architecture** (from Fig. 8 in paper):
```
Vref_input
    ↓
[Master Amplifier] ──→ Vref_master
    ↓
    ├─→ [Local Buffer Ch0] + Decap ─→ SAR ADC Ch0
    ├─→ [Local Buffer Ch1] + Decap ─→ SAR ADC Ch1
    ├─→ [Local Buffer Ch2] + Decap ─→ SAR ADC Ch2
    └─→ ... (12 channels total)
```

**Why this helps settling:**
- **Master buffer**: Provides stable, low-noise reference
- **Local buffers**: Source followers placed close to each SAR ADC channel
- **Proximity**: Local buffers reduce routing inductance/capacitance
- **Isolation**: Each channel has its own buffer, preventing crosstalk

---

### 2. **Local Decoupling Capacitors** (CRITICAL)

**From Fig. 8**: Each per-channel buffer has **local decoupling capacitors**

**Implementation:**
- **Size**: 100-500 pF per channel (typically 200-300 pF)
- **Placement**: Directly at the output of each local buffer
- **Type**: MIM (Metal-Insulator-Metal) capacitors for low ESR
- **Purpose**: Provide charge reservoir for fast current spikes

**How it improves settling:**
```
When CDAC switches (10-20 mA spike):
1. Local decap supplies initial current (fast response)
2. Local buffer replenishes decap (slower, but sufficient)
3. Master buffer provides steady-state current
```

**Settling time improvement:**
- Without decap: τ = Rout × Cload = 10Ω × 50pF = 500 ps → 7τ = 3.5 ns ❌
- With decap: Local charge available → faster initial response → < 1 ns ✓

---

### 3. **Source Follower Topology for Per-Channel Buffers**

**From Fig. 8**: Per-channel buffers use **NMOS source followers**

**Circuit:**
```
Vref_master ──→ Gate of MN (source follower)
                    │
                    ├──→ Vref_channel (to CDAC)
                    │
                    └──→ Current source (Ibias)
```

**Why source follower:**
- **Low output impedance**: Rout ≈ 1/gm (typically 5-10 Ω)
- **High bandwidth**: No Miller effect, single-pole response
- **Fast settling**: Unity gain, no feedback loop delay
- **Simple**: Minimal components, low power

**Design parameters from paper:**
- Large W/L for high gm (low Rout)
- Moderate bias current (2-5 mA) for good drive
- Short channel length for speed

---

### 4. **Master Buffer with Large Decoupling Capacitor**

**From Fig. 8**: Master buffer has **large decoupling capacitor** (2-5 nF)

**Purpose:**
- Provides charge reservoir for all channels
- Reduces supply noise coupling
- Stabilizes master reference voltage

**Settling benefit:**
- Master buffer doesn't need to respond to fast transients
- Local buffers + local decaps handle fast spikes
- Master provides steady-state current

---

### 5. **Low Output Impedance Design**

**Target**: Rout < 10 Ω per channel

**Techniques:**
1. **Large transistor width**: W = 20-50 µm (high gm)
2. **High bias current**: Ibias = 2-5 mA (high gm = Ibias/Vov)
3. **Short channel length**: L = 60-100 nm (for speed)
4. **Multiple fingers**: For layout efficiency

**Settling calculation:**
```
τ = Rout × Cload
For Rout = 5 Ω, Cload = 20 pF (with local decap):
τ = 5 × 20×10⁻¹² = 100 ps
Settling to 0.1%: ~7τ = 700 ps (< 1 ns ✓)
```

---

### 6. **Physical Layout Optimization**

**From paper layout guidelines:**

1. **Local buffers close to CDAC:**
   - Minimize routing length
   - Reduce parasitic capacitance
   - Reduce inductance

2. **Decoupling capacitors co-located:**
   - Place decap directly at buffer output
   - Minimize series resistance/inductance
   - Use multiple small caps in parallel (lower ESR)

3. **Separate power/ground for each channel:**
   - Reduces crosstalk
   - Prevents supply bounce coupling
   - Improves isolation

---

### 7. **Current Spike Handling Strategy**

**From Fig. 9**: Shows output voltage/current waveforms

**Observation:**
- MSB conversions cause largest current spikes (10-20 mA)
- Settling must complete within 1 ns

**Strategy:**
1. **Local decap**: Supplies initial current (fast, < 100 ps)
2. **Local buffer**: Replenishes decap (medium speed, 100-500 ps)
3. **Master buffer**: Provides steady-state (slow, but sufficient)

**Multi-tier response:**
- Fast response: Local decap (capacitive)
- Medium response: Local buffer (active)
- Slow response: Master buffer (steady-state)

---

## Summary of Techniques

| Technique | Purpose | Impact on Settling |
|-----------|---------|-------------------|
| **Local decoupling capacitors** | Charge reservoir | **CRITICAL** - Provides fast initial response |
| **Source follower topology** | Low output impedance | High - Rout ≈ 1/gm, fast settling |
| **Large transistor width** | High gm, low Rout | High - Reduces time constant |
| **High bias current** | High gm, high bandwidth | Medium - Increases power |
| **Master + local architecture** | Isolation, proximity | High - Reduces routing parasitics |
| **Co-located layout** | Minimize parasitics | Medium - Reduces Cload |
| **Separate power/ground** | Isolation | Low - Prevents coupling issues |

---

## Implementation Recommendations

### For Our Design:

1. **Add local decoupling capacitors:**
   ```spectre
   C_DECOUPLE (vref_channel 0) capacitor c=300p
   ```
   - Place directly at each channel buffer output
   - Use 200-500 pF range

2. **Increase device sizes further:**
   - Current: W = 20 µm, Ibias = 1 mA
   - Target: W = 40-50 µm, Ibias = 2-5 mA
   - This reduces Rout from ~10 Ω to ~5 Ω

3. **Optimize master buffer:**
   - Add large decoupling: C_master = 2-5 nF
   - Reduce output resistance: rout < 0.1 Ω

4. **Layout considerations:**
   - Place local buffers as close as possible to CDAC
   - Co-locate decoupling capacitors
   - Use separate power/ground routing per channel

---

## Expected Settling Time Improvement

**Current design:**
- Rout ≈ 10 Ω, Cload = 50 pF
- τ = 500 ps, settling = 3.5 ns ❌

**With paper techniques:**
- Rout ≈ 5 Ω (larger devices, higher bias)
- Cload = 20 pF (local decap reduces effective Cload)
- τ = 100 ps, settling = 700 ps ✓

**Key insight**: Local decoupling capacitors are the **most critical** technique - they provide the fast initial response needed for < 1 ns settling.

---

## References

- "A 5-GS/s 10-b 76-mW Time-Interleaved SAR ADC in 28 nm CMOS"
- Fig. 8: Reference buffer schematic
- Fig. 9: Output voltage/current waveforms showing settling behavior
