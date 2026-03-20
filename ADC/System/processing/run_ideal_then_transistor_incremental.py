#!/usr/bin/env python3
"""
Incremental ENOB verification: ideal baseline then transistor CDAC.
1. Ideal diff CDAC (ideal caps + ideal switches): use Python behavioral → ENOBfs ~12
2. Transistor diff CDAC: run Spectre, report ENOB
3. Document degradation point
"""

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from analyze_sar_fft_enob import compute_sinad_enob, BIN_IN, N_SAMPLES
from verify_sar_diff_ideal import sar_diff_convert, vin_diff, VREF_EFF
import numpy as np

def step1_ideal_baseline():
    """Ideal diff CDAC: Python behavioral, no transistors. Target ENOBfs ~12."""
    print("\n" + "=" * 60)
    print("Step 1: Ideal diff CDAC (ideal caps + ideal switches)")
    print("Method: Python behavioral (Spectre ideal has extraction bug)")
    print("=" * 60)
    N = N_SAMPLES
    codes = np.array([sar_diff_convert(vin_diff[i]) for i in range(N)])
    SINAD_dB, ENOBfs, _ = compute_sinad_enob(list(codes), N, BIN_IN, apply_window=False)
    print(f"Code range: {codes.min()} .. {codes.max()}")
    print(f"SINAD: {SINAD_dB:.2f} dB")
    print(f"ENOBfs: {ENOBfs:.2f} bits")
    assert ENOBfs >= 11.0, f"Expected ideal ENOBfs >= 11, got {ENOBfs}"
    print("PASS: Ideal baseline ENOBfs ~12")
    return ENOBfs

def step2_transistor():
    """Run Spectre with transistor diff CDAC, report ENOB."""
    print("\n" + "=" * 60)
    print("Step 2: Transistor diff CDAC (cu=2f, ideal reference)")
    print("=" * 60)
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "run_sar_diff_transistor_one_trial.py"), "2f", "100000", "500u", "1000u"],
        timeout=120,
        cwd=str(SCRIPT_DIR.parent.parent)
    )
    # Parse ENOB from last run
    r = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"),
         str(SCRIPT_DIR.parent / "results" / "tb_sar_diff_transistor")],
        capture_output=True, text=True, timeout=30, cwd=str(SCRIPT_DIR)
    )
    import re
    m = re.search(r"ENOB:\s*([-\d.]+)\s*bits", r.stdout)
    enob = float(m.group(1)) if m else float("-inf")
    print(f"Transistor ENOB: {enob:.2f} bits")
    return enob

def main():
    print("Incremental ENOB verification: ideal → transistor")
    enob_ideal = step1_ideal_baseline()
    enob_tran = step2_transistor()
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Ideal (behavioral): ENOBfs = {enob_ideal:.2f} bits")
    print(f"Transistor (Spectre): ENOB = {enob_tran:.2f} bits")
    print(f"Degradation: {enob_ideal - enob_tran:.2f} bits")
    print("\nNext: add transistors incrementally (ideal caps + transistor switches, etc.)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
