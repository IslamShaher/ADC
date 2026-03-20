#!/usr/bin/env python3
"""Verify differential SAR + ideal CDAC: vdiff = V_diff - (2*code/4095-1)*Vref, compare vdiff>0.
   Reports ENOBfs (ENOB at full-scale) with justification."""

import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from analyze_sar_fft_enob import compute_sinad_enob, BIN_IN, N_SAMPLES

VDD = 1.0
VREF = 0.9
N = N_SAMPLES
BIN = BIN_IN
# Full-scale: differential amplitude = Vref (peak ±Vref, no clipping)
# 0.5 LSB back from rail: amplitude = Vref * (1 - 1/4096) ≈ 0.8998
VREF_EFF = VREF * (1.0 - 0.5 / 4096)  # 0.5 LSB margin
vin_diff = VREF_EFF * np.sin(2 * np.pi * BIN / N * np.arange(N))


def sar_diff_convert(V_diff):
    b = [0] * 12
    for j in range(11, -1, -1):
        code = sum(b[k] << k for k in range(12) if k > j) + (1 << j)
        dac_diff = (2.0 * code / 4095.0 - 1.0) * VREF
        vdiff = V_diff - dac_diff
        b[j] = 1 if vdiff > 0 else 0
    return sum(b[k] << k for k in range(12))


codes = [sar_diff_convert(vin_diff[i]) for i in range(N)]
codes = np.array(codes)
SINAD_dB, ENOBfs, _ = compute_sinad_enob(list(codes), N, BIN, apply_window=False)
print("Differential SAR + ideal CDAC (ideal caps, switches, ref)")
print(f"Input: full-scale sine, A_diff = {VREF_EFF:.4f} V (Vref - 0.5 LSB)")
print(f"Code range: {codes.min()} .. {codes.max()}")
print(f"SINAD: {SINAD_dB:.2f} dB")
print(f"ENOBfs: {ENOBfs:.2f} bits")
print()
print("Justification (ENOBfs):")
print("  ENOBfs = (SINAD - 1.76) / 6.02  [IEEE 1241 / IEEE 1658]")
print("  - Full-scale: A = Vref - 0.5 LSB so peak stays 0.5 LSB from rails (no clip)")
print("  - SINAD = P_signal / (P_noise + P_distortion), DC excluded from noise")
print("  - 1.76 dB = ideal quantizer SINAD at full-scale sine")
print("  - Coherent sampling: f_in = (BIN/N)*f_s, no spectral leakage")
