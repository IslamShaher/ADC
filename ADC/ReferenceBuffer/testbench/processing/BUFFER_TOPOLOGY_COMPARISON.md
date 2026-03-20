# Reference Buffer Topology Comparison
## Simple Source Follower vs. Flipped Voltage Follower (FVF) vs. Super Source Follower

---

## 1. Simple Source Follower (Current Implementation)

### Circuit Topology
```
Vref_master ──→ Gate (MN)
                    │
                    ├──→ Source (MN) = Vref_channel (output)
                    │
                    └──→ PMOS Current Source (MP_BIAS)
```

### Characteristics
- **Gain**: ~0.9-0.95 (Vout ≈ Vin - Vth)
- **Output Impedance**: Rout ≈ 1/gm_n (typically 5-10 Ω)
- **Bandwidth**: High (single-pole, no Miller effect)
- **Settling**: Fast (< 1 ns achievable)
- **Complexity**: Simple (2 transistors: 1 NMOS + 1 PMOS)

### Advantages
✅ Simple design
✅ Fast settling
✅ High bandwidth
✅ Low power
✅ Good isolation (low crosstalk)

### Disadvantages
❌ Voltage drop: Vout = Vin - Vth (lossy)
❌ Body effect reduces gain
❌ Output impedance limited by gm

---

## 2. Flipped Voltage Follower (FVF)

### Circuit Topology
```
Vref_master ──→ Gate (M1, common-source)
                    │
                    ├──→ Drain (M1) ──→ Gate (M2, source follower)
                    │                      │
                    │                      ├──→ Source (M2) = Vref_channel
                    │                      │
                    └──→ Current Source ────┘
```

**Key Feature**: M1 acts as common-source, M2 as source follower in feedback loop

### Characteristics
- **Gain**: ~0.98-0.99 (closer to unity)
- **Output Impedance**: Rout ≈ 1/(gm1 × gm2 × ro) (much lower, ~1-2 Ω)
- **Bandwidth**: High (but slightly lower than simple SF due to feedback)
- **Settling**: Very fast (< 500 ps achievable)
- **Complexity**: Moderate (3-4 transistors)

### Advantages
✅ **Lower output impedance** (better load regulation)
✅ **Higher gain** (closer to unity)
✅ **Better noise performance** (from literature)
✅ **Faster settling** (lower Rout)
✅ Reduced body effect impact

### Disadvantages
❌ More complex (feedback loop)
❌ Slightly lower bandwidth (due to feedback)
❌ More power (additional transistor)
❌ Stability considerations (feedback loop)

### Papers Using FVF
- "A Fully Integrated FVF Based Low-Noise Voltage Buffer for ADC Reference" (IEEE)
- Used in high-performance ADC reference buffers for better settling

---

## 3. Super Source Follower (Cascode Source Follower)

### Circuit Topology
```
Vref_master ──→ Gate (M1, source follower)
                    │
                    ├──→ Source (M1) ──→ Gate (M2, cascode)
                    │                      │
                    │                      ├──→ Source (M2) = Vref_channel
                    │                      │
                    └──→ Current Source ────┘
```

**Key Feature**: Cascode structure for higher output impedance (current source) or lower (buffer)

### Characteristics
- **Gain**: ~0.95-0.98
- **Output Impedance**: Rout ≈ 1/(gm1 × gm2 × ro2) (very low, ~0.5-1 Ω)
- **Bandwidth**: High (cascode reduces Miller effect)
- **Settling**: Very fast (< 500 ps)
- **Complexity**: Moderate (3 transistors)

### Advantages
✅ **Very low output impedance** (best load regulation)
✅ **High bandwidth** (cascode reduces parasitics)
✅ **Fast settling** (lowest Rout)
✅ Good PSRR

### Disadvantages
❌ More complex
❌ Higher power (cascode current)
❌ Voltage headroom issues (2× Vdsat drop)

---

## Comparison Table

| Parameter | Simple SF | FVF | Super SF |
|-----------|-----------|-----|----------|
| **Gain** | 0.90-0.95 | 0.98-0.99 | 0.95-0.98 |
| **Rout** | 5-10 Ω | 1-2 Ω | 0.5-1 Ω |
| **Bandwidth** | Highest | High | High |
| **Settling Time** | < 1 ns | < 500 ps | < 500 ps |
| **Complexity** | Low (2T) | Medium (3-4T) | Medium (3T) |
| **Power** | Low | Medium | Medium |
| **Noise** | Good | Better | Good |
| **Stability** | Excellent | Good | Excellent |

---

## Recommendation for Our Design

### Current Choice: **Simple Source Follower** ✓

**Why:**
1. **Paper uses simple SF**: The 5-GS/s paper uses simple source followers
2. **Meets requirements**: Can achieve < 1 ns settling with proper sizing
3. **Simplicity**: Easier to design, verify, and layout
4. **Power**: Lower power consumption (important for 8 channels)
5. **Isolation**: Good crosstalk performance

### When to Consider FVF or Super SF:

**Use FVF if:**
- Need Rout < 2 Ω (very strict load regulation)
- Need gain > 0.98 (very strict accuracy)
- Power budget allows

**Use Super SF if:**
- Need Rout < 1 Ω (extremely strict)
- Have voltage headroom available
- Can tolerate higher complexity

---

## Implementation Notes

### Current Implementation (Simple SF with PMOS Current Source)
```spectre
// NMOS source follower
MN_CH (vdd vref_master vref_ch vss) nch ...

// PMOS current source (diode-connected bias)
MP_BIAS_REF (vbias_p vbias_p vdd vdd) pch ...
MP_BIAS (vref_ch vbias_p vdd vdd) pch ...
```

**Benefits of PMOS current source:**
- More realistic (matches silicon implementation)
- Better matching (can use current mirror)
- Adjustable bias (via current mirror ratio)

---

## Future Optimization Path

1. **Current (Simple SF)**: Meets < 1 ns settling with proper sizing ✓
2. **If needed (FVF)**: Upgrade to FVF for Rout < 2 Ω
3. **If critical (Super SF)**: Use Super SF for Rout < 1 Ω

**For now, simple source follower is the right choice** based on:
- Paper implementation
- Requirements (Rout < 10 Ω, settling < 1 ns)
- Design simplicity
- Power constraints
