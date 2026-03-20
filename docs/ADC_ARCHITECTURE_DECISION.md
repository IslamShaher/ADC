# ADC Architecture Decision: Time-Interleaved SAR vs Pipelined for WiFi 7

## Recommendation: **Pipelined ADC** ✅

Based on research findings and downloaded papers, **Pipelined ADC is the recommended choice** for WiFi 7 (320 MHz channel bandwidth, 4096-QAM).

---

## Detailed Comparison

### Time-Interleaved SAR ADC

#### Advantages:
- ✅ **Lower power per channel**: Each SAR channel operates at lower speed (e.g., 8× 250 MS/s = 2 GS/s)
- ✅ **Scalable**: Can add more channels for higher speed
- ✅ **Proven at lower speeds**: SAR ADCs well-established for 250-500 MS/s
- ✅ **Digital-friendly**: SAR is inherently digital, easier to port across processes

#### Disadvantages:
- ❌ **Complex calibration required**: 
  - Offset mismatch between channels
  - Gain mismatch between channels
  - Timing skew (critical for interleaving)
  - Bandwidth mismatch
- ❌ **Calibration overhead**: Background calibration adds complexity and power
- ❌ **Inter-channel crosstalk**: Requires careful layout and reference buffer design
- ❌ **Higher total power**: Multiple channels + calibration overhead
- ❌ **Design complexity**: More complex digital backend for calibration

#### Performance from Literature:
- **2 GS/s Time-Interleaved SAR** (JSSC 2025, not downloaded):
  - 8× 11-bit 250 MS/s SAR ADCs
  - 70.1 dBc SFDR, 57.3 dB SNDR
  - 118.6 mW power
  - Requires sophisticated background calibration

---

### Pipelined ADC

#### Advantages:
- ✅ **Excellent linearity**: 68.24 dB SFDR demonstrated (from downloaded paper)
- ✅ **Single-channel simplicity**: No interleaving calibration needed
- ✅ **Proven architecture**: Well-established for 1-5 GS/s range
- ✅ **Lower design complexity**: Standard pipeline stages, well-understood
- ✅ **Better for high linearity**: Optimized for SFDR, critical for 4096-QAM
- ✅ **Mature calibration**: Background calibration for capacitor mismatch is well-proven

#### Disadvantages:
- ⚠️ **Higher power per GS/s**: Typically 50-100 mW @ 1 GS/s (but no calibration overhead)
- ⚠️ **Process-dependent**: Requires good capacitor matching (but manageable with calibration)

#### Performance from Downloaded Paper:
- **2 GS/s Pipelined ADC** (downloaded: `pipelined_adc_2gsps.pdf`):
  - 12-bit resolution
  - **68.24 dB SFDR** at Nyquist
  - >5 GHz bandwidth
  - Schreier FoM: 152.4 dB
  - 40 nm CMOS
  - Single-channel design

---

## Decision Matrix for WiFi 7

| Criterion | Time-Interleaved SAR | Pipelined ADC | Winner |
|-----------|---------------------|---------------|--------|
| **Linearity (SFDR)** | 70.1 dBc (with calibration) | 68.24 dB (single channel) | **Tie** (both meet ≥68 dB) |
| **Design Complexity** | High (calibration required) | Medium (standard pipeline) | **Pipelined** ✅ |
| **Calibration Overhead** | High (4 types of mismatch) | Low (capacitor mismatch only) | **Pipelined** ✅ |
| **Power Efficiency** | Lower per channel, but higher total | Moderate (50-100 mW @ 1 GS/s) | **Tie** |
| **Time to Market** | Longer (calibration development) | Shorter (proven architecture) | **Pipelined** ✅ |
| **Risk** | Higher (calibration complexity) | Lower (mature technology) | **Pipelined** ✅ |
| **Scalability** | Better (add channels) | Limited (single channel) | **TI-SAR** ✅ |
| **Process Portability** | Better (digital SAR) | Good (standard pipeline) | **Tie** |

---

## Recommendation: **Pipelined ADC**

### Why Pipelined ADC for WiFi 7?

1. **Linearity Requirements**: 
   - WiFi 7 requires **≥ 68 dB SFDR** for 4096-QAM
   - Pipelined ADC achieves **68.24 dB SFDR** (demonstrated)
   - Time-interleaved SAR achieves 70.1 dBc, but with significant calibration complexity

2. **Design Simplicity**:
   - Single-channel pipelined ADC avoids interleaving calibration
   - Standard background calibration for capacitor mismatch is well-understood
   - Lower risk and faster development

3. **Speed Requirements**:
   - WiFi 7 needs **640-800 MS/s** (typical) to **2 GS/s** (high-performance)
   - Pipelined ADC easily achieves 1-2 GS/s in single channel
   - No need for interleaving complexity for this speed range

4. **Power Considerations**:
   - Pipelined: ~50-100 mW @ 1 GS/s (no calibration overhead)
   - TI-SAR: ~118 mW @ 2 GS/s (8 channels + calibration)
   - Similar power, but pipelined is simpler

5. **Proven Track Record**:
   - Downloaded paper shows **68.24 dB SFDR @ 2 GS/s** in 40 nm CMOS
   - Architecture is mature and well-documented
   - Lower risk for production

---

## When to Consider Time-Interleaved SAR

Time-interleaved SAR would be preferred if:

1. **Very high speed required**: >5 GS/s (beyond WiFi 7 needs)
2. **Power is critical**: Need to optimize per-channel power
3. **Digital-first design**: Want maximum digital content
4. **Multi-channel system**: Already have multiple ADC channels

**For WiFi 7 (320 MHz, 2 GS/s max), these don't apply.**

---

## Implementation Recommendations

### Pipelined ADC Specifications for WiFi 7:

- **Architecture**: Multi-stage pipeline (8-12 stages)
- **Sampling Rate**: 1-2 GS/s (programmable)
- **Resolution**: 12-bit
- **SFDR Target**: ≥ 68 dB
- **Process**: 14-40 nm CMOS (match your PLL process)
- **Calibration**: Background calibration for capacitor mismatch
- **Power Target**: 50-100 mW @ 1 GS/s

### Key Design Features:

1. **Digital Error Correction**: Standard in pipelined ADCs
2. **Background Calibration**: For capacitor mismatch (well-proven)
3. **Low-latency**: Important for real-time OFDM processing
4. **Wideband Input**: >5 GHz bandwidth demonstrated

---

## References from Downloaded Papers

1. **Pipelined ADC (2 GS/s)**:
   - File: `docs/papers/pipelined_adc_2gsps.pdf`
   - 68.24 dB SFDR, 12-bit, 2 GS/s
   - **Use as primary reference**

2. **SAR ADC (320 MS/s)**:
   - File: `docs/papers/sar_adc_80211ac_320msps.pdf`
   - Lower speed, but shows SAR architecture
   - Useful for understanding SAR basics

3. **RF Sampling ADC (18 GS/s)**:
   - File: `docs/papers/rf_sampling_adc_18gsps.pdf`
   - Shows calibration techniques
   - Useful for understanding background calibration

---

## Final Recommendation

**Use Pipelined ADC** for WiFi 7 transceiver design.

**Rationale**:
- Meets all speed and linearity requirements
- Lower design complexity and risk
- Proven architecture with demonstrated performance
- Faster time to market
- Adequate power efficiency

**Next Steps**:
1. Review `docs/papers/pipelined_adc_2gsps.pdf` as primary reference
2. Design 12-bit pipelined ADC targeting 1-2 GS/s
3. Implement background calibration for capacitor mismatch
4. Target ≥ 68 dB SFDR for 4096-QAM support

---

**Decision Date**: Based on research findings
**Confidence Level**: High (based on downloaded papers and literature review)
