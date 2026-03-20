# FVF AC Gain Analysis Results

## Summary

AC analysis is now working correctly. Results extracted from AC analysis (not DC voltage division).

---

## AC Gain Measurements

### Low-Frequency AC Gain
- **Gain (magnitude)**: 0.1907 V/V
- **Gain (dB)**: -14.39 dB
- **Phase**: -0.12 degrees
- **Measurement frequency**: 10 kHz

**Note**: This is much lower than expected for a unity-gain buffer. Expected gain should be close to 1.0 V/V (0 dB).

### Frequency Response

#### 3dB Cutoff Frequency
- **f_3dB**: 4.41 MHz
- This is the frequency where gain drops by 3 dB from the low-frequency value

#### 1dB Cutoff Frequency
- **f_1dB**: 2.24 MHz
- This is the frequency where gain drops by 1 dB from the low-frequency value

### Gain at Key Frequencies

| Frequency | Gain (V/V) | Gain (dB) | Phase (deg) |
|-----------|------------|-----------|-------------|
| 1 kHz     | 0.1907     | -14.39    | -0.0        |
| 10 kHz    | 0.1907     | -14.39    | -0.1        |
| 100 kHz   | 0.1907     | -14.39    | -1.2        |
| 1 MHz     | 0.1860     | -14.61    | -11.8       |
| 10 MHz    | 0.0780     | -22.16    | -56.0       |
| 100 MHz   | 0.0176     | -35.08    | -32.2       |

---

## Analysis

### Issues Identified

1. **Very Low AC Gain**: 0.1907 V/V (-14.39 dB) instead of expected ~1.0 V/V (0 dB)
   - This suggests the circuit is not operating correctly
   - Possible causes:
     - Biasing issues (devices in triode or cutoff)
     - Incorrect circuit topology
     - Load impedance mismatch

2. **Limited Bandwidth**: 3dB bandwidth is 4.41 MHz
   - For a unity-gain buffer, this may be acceptable depending on application
   - However, the low gain makes this measurement less meaningful

### Next Steps

1. Check DC operating point of all devices (M2, M3, IBIAS)
2. Verify device biasing (VDS, VDSAT, gm/gds ratios)
3. Check if devices are in saturation
4. Verify circuit connections match the paper's FVF topology

---

## Measurement Method

- **AC Analysis**: Small-signal AC analysis with 1 mV excitation
- **Input Source**: Separate DC and AC sources (workaround for older Spectre version)
  - DC source: `VIN_DC` with `dc=vin_dc`
  - AC source: `VIN_AC` with `type=sine ampl=1m freq=1Meg`
- **Frequency Range**: 1 kHz to 100 MHz (501 points, logarithmic sweep)
- **Gain Calculation**: `Gain = |VOUT| / |VIN|` (complex magnitude)
- **3dB Cutoff**: Frequency where `|Gain| = |Gain_LF| / sqrt(2)`

---

## Files

- **AC Results**: `ADC/ReferenceBuffer/testbench/results/tb_fvf_only/tb_fvf_only.raw/ac.ac`
- **Analysis Script**: `ADC/ReferenceBuffer/testbench/processing/tb_fvf_only/analyze_ac_gain.py`
- **Testbench**: `ADC/ReferenceBuffer/testbench/netlists/tb_fvf_only.scs`
