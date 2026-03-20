# VCO Frequency Planning for 5 GHz WLAN LC-Tank PLLs

## Frequency Pulling Problem

**Frequency pulling** (also called **injection locking** or **injection pulling**) occurs when:
1. **PA output** (at 5 GHz) couples back into the VCO through:
   - Substrate coupling
   - Supply lines
   - Bondwire/package coupling
   - On-chip routing proximity
2. The VCO **locks to harmonics/subharmonics** of the output frequency
3. Results in:
   - Frequency shift
   - Phase noise degradation
   - Spur generation
   - Lock range reduction

**Critical Issue**: If VCO operates at **exactly 5 GHz**, it is **directly susceptible** to pulling from the PA output.

---

## VCO Frequency Options for 5 GHz WLAN

### **Option 1: Direct 5 GHz VCO (Not Recommended Due to Pulling)**

**VCO Frequency**: 5.0 - 5.9 GHz (direct)

**Architecture**:
```
VCO (5 GHz) → [Divider] → Output (5 GHz)
```

**Advantages**:
- **Simplest architecture** (no frequency conversion)
- **Lower divider ratio** (N ≈ 125 for 40 MHz ref)
- **Lower power** (no multiplier/divider overhead)

**Disadvantages**:
- **Severe pulling risk** from PA at 5 GHz
- **Requires strong isolation** (guard rings, separate supplies, physical separation)
- **Difficult to achieve** sufficient isolation in integrated transceivers

**When Used**: 
- Only with **excellent isolation** (separate chips, advanced packaging)
- **Not recommended** for integrated SoC designs

**Reference**: Some older designs, but modern WLAN PLLs typically avoid this.

---

### **Option 2: 2× Frequency VCO (10-12 GHz) with ÷2 Divider (Common)**

**VCO Frequency**: 10.0 - 11.8 GHz (2× the output)

**Architecture**:
```
VCO (10 GHz) → [÷2 Divider] → Output (5 GHz)
```

**Advantages**:
- **Avoids direct pulling** (VCO at 2×, not at output frequency)
- **Good compromise** between complexity and pulling immunity
- **Reasonable LC-tank Q** at 10 GHz (still achievable on-chip)
- **Moderate divider ratio** (N ≈ 250 for 40 MHz ref)

**Disadvantages**:
- **Higher VCO frequency** → slightly worse phase noise (typically 6 dB worse due to 2× frequency)
- **Divider adds jitter** (but typically small with careful design)
- **Higher power** (VCO at 2× frequency)

**Phase Noise Impact**:
- VCO phase noise at 10 GHz: typically 6 dB worse than at 5 GHz (for same Q)
- After ÷2: phase noise improves by 6 dB (frequency scaling)
- **Net effect**: Similar phase noise performance to direct 5 GHz VCO
- **But**: Divider adds some jitter (typically < 5 fs rms if well-designed)

**Reference Examples**:
- Common in modern WLAN PLLs
- Used in many ISSCC/JSSC papers for 5 GHz applications

---

### **Option 3: 4× Frequency VCO (20-24 GHz) with ÷4 Divider**

**VCO Frequency**: 20.0 - 23.6 GHz (4× the output)

**Architecture**:
```
VCO (20 GHz) → [÷4 Divider] → Output (5 GHz)
```

**Advantages**:
- **Best pulling immunity** (VCO far from output frequency)
- **No harmonic/subharmonic overlap** with 5 GHz output

**Disadvantages**:
- **Worse LC-tank Q** at 20 GHz (on-chip inductors have lower Q)
- **Significantly worse phase noise** at VCO (12 dB worse than 5 GHz)
- **After ÷4**: Phase noise improves by 12 dB, but divider chain adds jitter
- **Higher power** (VCO at 4× frequency)
- **More complex divider** (÷4 instead of ÷2)
- **Higher divider ratio** (N ≈ 500 for 40 MHz ref)

**When Used**:
- When **pulling is critical** and isolation is poor
- **Not common** for 5 GHz WLAN (typically overkill)

**Reference**: Some high-performance designs, but rare for 5 GHz WLAN.

---

### **Option 4: Sub-Harmonic VCO (2.5-3 GHz) with ×2 Multiplier**

**VCO Frequency**: 2.5 - 3.0 GHz (0.5× the output)

**Architecture**:
```
VCO (2.5 GHz) → [×2 Multiplier] → Output (5 GHz)
```

**Advantages**:
- **Better LC-tank Q** at lower frequency
- **Better phase noise** at VCO (6 dB better than 5 GHz)
- **Avoids direct pulling** (VCO at sub-harmonic)

**Disadvantages**:
- **Frequency multiplier** adds complexity and power
- **Multiplier can degrade phase noise** (adds jitter/noise)
- **Spur generation** from multiplier (2× harmonics)
- **Lower divider ratio** (N ≈ 62.5 for 40 MHz ref, but fractional-N still needed)

**When Used**:
- Less common for WLAN (multiplier complexity)
- More common in cellular applications

---

### **Option 5: Intermediate Frequency (6-7 GHz) with Fractional Division**

**VCO Frequency**: 6.0 - 7.0 GHz (slightly above output)

**Architecture**:
```
VCO (6-7 GHz) → [Fractional Divider] → Output (5 GHz)
```

**Advantages**:
- **Avoids direct 5 GHz pulling**
- **Reasonable LC-tank Q** at 6-7 GHz
- **Fractional divider** provides fine channel resolution

**Disadvantages**:
- **Still close to output frequency** (pulling risk if not well-isolated)
- **Fractional divider complexity**

**Reference**: JSSC 2018 (P2) uses **5.5-7.3 GHz VCO** - this is in this range!

---

## Recommended Frequency Plan for 5 GHz WLAN

### **Recommended: 2× Frequency VCO (10-12 GHz) with ÷2 Divider**

**Rationale**:
1. **Good pulling immunity**: VCO at 10 GHz avoids direct coupling from 5 GHz PA
2. **Reasonable phase noise**: LC-tank Q still good at 10 GHz
3. **Proven in literature**: Common approach in modern WLAN PLLs
4. **Manageable complexity**: ÷2 divider is simple and low-jitter

**VCO Specifications**:
- **Frequency Range**: 10.0 - 11.8 GHz (covers 5.0 - 5.9 GHz output after ÷2)
- **With PVT margin**: 9.8 - 12.0 GHz (to ensure coverage)
- **LC-Tank Q**: Target Q > 12-15 at 10 GHz (achievable on-chip)
- **Phase Noise**: 
  - @ 100 kHz: ≤ -99 dBc/Hz (6 dB worse than 5 GHz target due to 2× frequency)
  - @ 1 MHz: ≤ -109 dBc/Hz
  - @ 10 MHz: ≤ -124 dBc/Hz
  - After ÷2: These improve by 6 dB → meet 5 GHz targets

**Divider Specifications**:
- **Type**: ÷2 static divider (low jitter)
- **Jitter contribution**: < 5 fs rms (well-designed CMOS divider)
- **Power**: < 1 mW typical

**Total Divider Ratio** (for PLL loop):
- VCO at 10 GHz, Ref at 40 MHz → N = 250 (fractional-N for fine channels)

---

## Pulling Mitigation Techniques (Regardless of VCO Frequency)

### **1. Physical Isolation**
- **Guard rings** around VCO
- **Deep N-well** isolation (if available in process)
- **Physical separation** from PA (layout planning)
- **Separate supply domains** for VCO and PA

### **2. Supply Filtering**
- **Low-dropout regulators (LDOs)** for VCO supply
- **RC filtering** on supply lines
- **Decoupling capacitors** near VCO

### **3. Substrate Isolation**
- **Substrate contacts** around VCO
- **P+ guard rings** (p-type substrate) or **N+ guard rings** (n-type)
- **Trench isolation** (if available in advanced processes)

### **4. Frequency Planning**
- **Avoid harmonics/subharmonics** of output frequency
- **Use 2× or 4× VCO frequency** (as discussed above)
- **Avoid integer ratios** that create pulling windows

### **5. Layout Techniques**
- **Differential VCO** for common-mode rejection
- **Symmetrical layout** to minimize coupling
- **Shielding** (metal layers) between VCO and PA routing

---

## Frequency Plan Comparison Table

| VCO Frequency | Output Method | Pulling Risk | Phase Noise | Complexity | Power | Common? |
|--------------|---------------|--------------|-------------|-------------|-------|---------|
| **5 GHz** | Direct | **Very High** | Best (baseline) | Lowest | Lowest | ❌ Rare |
| **10 GHz** | ÷2 | **Low** | Similar (after ÷2) | Low | Medium | ✅ **Common** |
| **20 GHz** | ÷4 | **Very Low** | Worse (Q degradation) | Medium | High | ⚠️ Rare |
| **2.5 GHz** | ×2 | **Low** | Better (but multiplier adds noise) | High | Medium | ⚠️ Uncommon |
| **6-7 GHz** | Fractional ÷ | **Medium** | Good | Medium | Medium | ✅ Used (P2) |

---

## Example from Literature

### **JSSC 2018 (P2): 5.5-7.3 GHz VCO**

**Paper**: "A 5.5-7.3 GHz Analog Fractional-N Sampling PLL" (Samsung)

**VCO Frequency**: **5.5-7.3 GHz** (direct, slightly above 5 GHz band)

**Architecture**: 
- VCO operates **directly at output frequency range**
- Uses **fractional-N divider** for fine channel resolution
- Achieved **75 fs rms jitter** and **-249.7 dB FoM**

**Pulling Mitigation** (inferred):
- Likely uses **strong isolation** (guard rings, separate supplies)
- **Differential LC-tank** for common-mode rejection
- **Careful layout** and physical separation

**Note**: This design operates VCO **close to output frequency** but achieves excellent performance through **isolation techniques**. However, **2× frequency approach (10 GHz)** is more robust against pulling and is commonly used in integrated transceivers.

---

## Design Recommendation

### **For 5 GHz WLAN with LC-Tank VCO:**

**Recommended Frequency Plan**:
- **VCO Frequency**: **10.0 - 11.8 GHz** (2× output)
- **Output Method**: **÷2 static divider**
- **Rationale**: Best balance of pulling immunity, phase noise, and complexity

**Alternative** (if isolation is excellent):
- **VCO Frequency**: **5.0 - 5.9 GHz** (direct)
- **Output Method**: Direct (no divider)
- **Requires**: Strong isolation, separate supplies, careful layout

**Not Recommended**:
- **4× frequency (20 GHz)**: Overkill, worse phase noise due to Q degradation
- **Sub-harmonic with multiplier**: Multiplier complexity and spur issues

---

## Frequency Planning Checklist

- [ ] VCO frequency selected to avoid pulling (2× recommended: 10 GHz)
- [ ] Divider/multiplier architecture chosen (÷2 for 2× VCO)
- [ ] Divider jitter budget allocated (< 5 fs rms for ÷2)
- [ ] Physical isolation planned (guard rings, separate supplies)
- [ ] Layout separation from PA considered
- [ ] Supply filtering designed (LDO, RC filters)
- [ ] Substrate isolation implemented (guard rings, contacts)
- [ ] Frequency plan avoids harmonic/subharmonic overlap with output

---

## References

- **JSSC 2018 (P2)**: 5.5-7.3 GHz direct VCO example - `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
- **ISSCC 2015 (P1)**: Frequency tripler architecture - suggests sub-harmonic or intermediate frequency approach
- **VCO Architecture Doc**: `docs/VCO_ARCHITECTURE_AND_SPECS.md`
- **Full PLL Report**: `docs/pll_wifi7_5ghz_4096qam_report.md`
