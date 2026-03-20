#!/usr/bin/env python3
"""
Extract crosstalk measurements from reference buffer crosstalk testbench
"""

import re
import os
from pathlib import Path
import math

# Find results directory
script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_crosstalk" / "tb_refbuf_crosstalk.raw"
ac_file = results_dir / "ac.ac"

if not ac_file.exists():
    print(f"Error: {ac_file} not found")
    exit(1)

# Parse PSF ASCII format
print("="*70)
print("Reference Buffer Crosstalk Analysis")
print("="*70)

# Read ac.ac file
with open(ac_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section
in_value = False
freq_data = []
vref_ch0_mag = []
vref_ch1_mag = []

for i, line in enumerate(lines):
    if line.strip() == 'VALUE':
        in_value = True
        continue
    if in_value and line.strip() == 'END':
        break
    if in_value:
        # Parse: "freq" value "vref_in" (real imag) "vref_master" (real imag) "vref_ch0" (real imag) "vref_ch1" (real imag)
        parts = line.strip().split('"')
        if len(parts) >= 11:
            try:
                freq = float(parts[1])
                # Parse complex: (real imag)
                ch0_match = re.search(r'\(([-\d.]+)\s+([-\d.]+)\)', parts[7])
                ch1_match = re.search(r'\(([-\d.]+)\s+([-\d.]+)\)', parts[9])
                if ch0_match and ch1_match:
                    ch0_real = float(ch0_match.group(1))
                    ch0_imag = float(ch0_match.group(2))
                    ch1_real = float(ch1_match.group(1))
                    ch1_imag = float(ch1_match.group(2))
                    
                    ch0_mag = math.sqrt(ch0_real**2 + ch0_imag**2)
                    ch1_mag = math.sqrt(ch1_real**2 + ch1_imag**2)
                    
                    freq_data.append(freq)
                    vref_ch0_mag.append(ch0_mag)
                    vref_ch1_mag.append(ch1_mag)
            except (ValueError, IndexError, AttributeError):
                continue

if not freq_data:
    print("Error: Could not parse AC data")
    exit(1)

# Calculate crosstalk = 20*log10(Vref_ch1 / Vref_ch0)
crosstalk_data = []
for ch0, ch1 in zip(vref_ch0_mag, vref_ch1_mag):
    if ch0 > 1e-12:
        crosstalk_db = 20 * math.log10(ch1 / ch0)
    else:
        crosstalk_db = -200
    crosstalk_data.append(crosstalk_db)

# Find crosstalk at key frequencies
key_freqs = [1e3, 100e3, 1e6, 10e6, 100e6]
print(f"\nCrosstalk (Channel 0 -> Channel 1) at key frequencies:")
results = {}
for target_freq in key_freqs:
    closest_idx = min(range(len(freq_data)), key=lambda i: abs(freq_data[i] - target_freq))
    freq = freq_data[closest_idx]
    crosstalk = crosstalk_data[closest_idx]
    results[target_freq] = crosstalk
    print(f"  {freq/1e6:.3f} MHz: {crosstalk:.2f} dB")

# Maximum (worst-case) crosstalk
max_crosstalk = max(crosstalk_data)
max_crosstalk_freq = freq_data[crosstalk_data.index(max_crosstalk)]
print(f"\nMaximum (worst-case) crosstalk: {max_crosstalk:.2f} dB at {max_crosstalk_freq/1e6:.3f} MHz")

# Save results
output_file = script_dir / "measurements.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer Crosstalk Measurements\n")
    f.write("="*70 + "\n\n")
    for target_freq in key_freqs:
        if target_freq in results:
            f.write(f"Crosstalk @ {target_freq/1e6:.1f} MHz: {results[target_freq]:.2f} dB\n")
    f.write(f"\nMaximum crosstalk: {max_crosstalk:.2f} dB @ {max_crosstalk_freq/1e6:.3f} MHz\n")
    f.write(f"\nTarget: < -80 dB\n")
    if max_crosstalk < -80:
        f.write("Status: PASS\n")
    else:
        f.write("Status: FAIL\n")

print(f"\nResults saved to: {output_file}")
