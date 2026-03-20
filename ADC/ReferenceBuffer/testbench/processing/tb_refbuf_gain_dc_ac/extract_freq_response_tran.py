#!/usr/bin/env python3
"""
Extract frequency response from transient analysis
Sweeps frequency and measures gain at each frequency point
Extracts: DC gain, 1dB cutoff, 3dB cutoff
"""

import numpy as np
from pathlib import Path
import subprocess
import sys

# Frequency sweep points (logarithmic)
freqs = np.logspace(3, 8, 50)  # 1 kHz to 100 MHz, 50 points

script_dir = Path(__file__).parent
netlist_dir = script_dir.parent.parent.parent / "netlists"
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_freq_response_tran"

print("="*70)
print("Reference Buffer Frequency Response via Transient Analysis")
print("="*70)
print(f"Frequency points: {len(freqs)}")
print(f"Range: {freqs[0]/1e3:.1f} kHz to {freqs[-1]/1e6:.1f} MHz")
print()

# This would require running multiple simulations
# For now, let's try to extract from existing AC data if available
# Or use a simpler approach: estimate from settling time

print("Note: Full transient frequency sweep requires multiple simulations.")
print("Alternative: Estimate bandwidth from settling time or use AC analysis when fixed.")
print()
print("For now, checking if we can extract from DC gain measurement...")

# Check DC gain
dc_script = script_dir / "analyze_refbuf_gain.py"
if dc_script.exists():
    result = subprocess.run([sys.executable, str(dc_script)], 
                          capture_output=True, text=True, cwd=str(script_dir))
    print(result.stdout)
    if result.stderr:
        print("Errors:", result.stderr)

print()
print("To get frequency response:")
print("1. Fix AC analysis (preferred)")
print("2. Or run transient sweep at multiple frequencies")
print("3. Or estimate from settling time: BW ≈ 0.35 / t_settling")
