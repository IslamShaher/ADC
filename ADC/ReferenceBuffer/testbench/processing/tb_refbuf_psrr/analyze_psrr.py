#!/usr/bin/env python3
"""
Extract PSRR measurements from reference buffer PSRR testbench
"""

import re
import os
from pathlib import Path
import math

# Find results directory
script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_psrr" / "tb_refbuf_psrr.raw"
ac_file = results_dir / "ac.ac"

if not ac_file.exists():
    print(f"Error: {ac_file} not found")
    exit(1)

# Parse PSF ASCII format
print("="*70)
print("Reference Buffer PSRR Analysis")
print("="*70)

# Read ac.ac file
with open(ac_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section
in_value = False
freq_data = []
vref_channel_mag = []
vdd_mag = []

for i, line in enumerate(lines):
    if line.strip() == 'VALUE':
        in_value = True
        continue
    if in_value and line.strip() == 'END':
        break
    if in_value:
        # Parse: "freq" value "vdd" (real imag) "vref_in" (real imag) "vref_master" (real imag) "vref_channel" (real imag)
        parts = line.strip().split('"')
        if len(parts) >= 11:
            try:
                freq = float(parts[1])
                # Parse complex: (real imag)
                vdd_match = re.search(r'\(([-\d.]+)\s+([-\d.]+)\)', parts[3])
                vref_match = re.search(r'\(([-\d.]+)\s+([-\d.]+)\)', parts[9])
                if vdd_match and vref_match:
                    vdd_real = float(vdd_match.group(1))
                    vdd_imag = float(vdd_match.group(2))
                    vref_real = float(vref_match.group(1))
                    vref_imag = float(vref_match.group(2))
                    
                    vdd_mag_db = 20 * math.log10(math.sqrt(vdd_real**2 + vdd_imag**2) + 1e-12)
                    vref_mag_db = 20 * math.log10(math.sqrt(vref_real**2 + vref_imag**2) + 1e-12)
                    
                    freq_data.append(freq)
                    vdd_mag.append(vdd_mag_db)
                    vref_channel_mag.append(vref_mag_db)
            except (ValueError, IndexError, AttributeError):
                continue

if not freq_data:
    print("Error: Could not parse AC data")
    exit(1)

# Calculate PSRR = 20*log10(Vdd_ripple / Vref_ripple)
psrr_data = []
for vdd_db, vref_db in zip(vdd_mag, vref_channel_mag):
    # PSRR = Vdd_ripple_dB - Vref_ripple_dB
    psrr = vdd_db - vref_db if vref_db > -200 else 200  # Avoid log(0)
    psrr_data.append(psrr)

# Find PSRR at key frequencies
key_freqs = [100e3, 1e6, 10e6, 100e6]
print(f"\nPSRR at key frequencies:")
results = {}
for target_freq in key_freqs:
    closest_idx = min(range(len(freq_data)), key=lambda i: abs(freq_data[i] - target_freq))
    freq = freq_data[closest_idx]
    psrr = psrr_data[closest_idx]
    results[target_freq] = psrr
    print(f"  {freq/1e6:.3f} MHz: {psrr:.2f} dB")

# Minimum PSRR
min_psrr = min(psrr_data)
min_psrr_freq = freq_data[psrr_data.index(min_psrr)]
print(f"\nMinimum PSRR: {min_psrr:.2f} dB at {min_psrr_freq/1e6:.3f} MHz")

# Save results
output_file = script_dir / "measurements.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer PSRR Measurements\n")
    f.write("="*70 + "\n\n")
    for target_freq in key_freqs:
        if target_freq in results:
            f.write(f"PSRR @ {target_freq/1e6:.1f} MHz: {results[target_freq]:.2f} dB\n")
    f.write(f"\nMinimum PSRR: {min_psrr:.2f} dB @ {min_psrr_freq/1e6:.3f} MHz\n")
    f.write(f"\nTarget: > 60 dB\n")
    if min_psrr > 60:
        f.write("Status: PASS\n")
    else:
        f.write("Status: FAIL\n")

print(f"\nResults saved to: {output_file}")
