#!/usr/bin/env python3
"""
Verify SAR logic works correctly with ideal behavioral CDAC.
No circuit - pure Python model matching sar_phase_and_logic.va + cdac_ideal.va.
If ENOB >= 9, the SAR Verilog-A algorithm is correct.
"""

import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from analyze_sar_fft_enob import compute_sinad_enob, BIN_IN, N_SAMPLES

VDD = 1.0
FS = 50e6
T_SAMPLE = 1.0 / FS
PART_DURATION = T_SAMPLE / 13.0
VREF = 0.9


def sar_convert_one_sample(vin_sampled):
    """
    One 12-bit SAR conversion. Matches Verilog-A logic:
    - Sample with all caps at Vref: v_top = vin (after sampling)
    - residual = V_sampled - (code/4095)*Vref
    - Keep bit=1 if residual > 0 (v_top > v_cm)
    - Trial: set bit j to 1, others above j from previous, below j = 0
    """
    b = [0] * 12
    for j in range(11, -1, -1):  # MSB to LSB
        code = 0
        for k in range(11, j, -1):
            code += b[k] << k
        code += 1 << j  # trial: bit j = 1
        residual = vin_sampled - (code / 4095.0) * VREF
        b[j] = 1 if residual > 0 else 0
    return sum(b[k] << k for k in range(12))


def main():
    print("=" * 60)
    print("SAR + Ideal CDAC verification (Python, no circuit)")
    print("=" * 60)

    n = N_SAMPLES
    t = np.arange(n) * T_SAMPLE
    vin = 0.5 + 0.2 * np.sin(2 * np.pi * BIN_IN / n * np.arange(n))

    codes = []
    for i in range(n):
        vin_s = vin[i]
        code = sar_convert_one_sample(vin_s)
        codes.append(code)

    codes = np.array(codes)
    ideal = np.clip(np.round(vin / VREF * 4095), 0, 4095).astype(int)
    err = np.abs(codes - ideal)
    max_err = np.max(err)

    SINAD_dB, ENOB, _ = compute_sinad_enob(list(codes), n, BIN_IN, apply_window=False)
    print(f"ideal code (vin/vref*4095) vs SAR code: max diff = {max_err}")
    print(f"SINAD: {SINAD_dB:.2f} dB")
    print(f"ENOB: {ENOB:.2f} bits")
    print()
    if ENOB >= 9:
        print("PASS: SAR Verilog-A algorithm is correct (ENOB >= 9)")
    else:
        print("CHECK: ENOB < 9 - verify algorithm or normalization")
    print("=" * 60)
    return 0 if ENOB >= 9 else 1


if __name__ == "__main__":
    sys.exit(main())
