#!/usr/bin/env python3
"""
Extract load regulation measurements from reference buffer load regulation testbench
"""

import re
import os
from pathlib import Path

# Find results directory
script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_load_reg" / "tb_refbuf_load_reg.raw"
dc_file = results_dir / "dc.dc"

if not dc_file.exists():
    print(f"Error: {dc_file} not found")
    exit(1)

# Parse PSF ASCII format
print("="*70)
print("Reference Buffer Load Regulation Analysis")
print("="*70)

# Read dc.dc file
with open(dc_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section and parse multi-line format
in_value = False
iload_data = []
vref_channel_data = []

i = 0
while i < len(lines):
    line = lines[i].strip()
    if line == 'VALUE':
        in_value = True
        i += 1
        continue
    if in_value and line == 'END':
        break
    if in_value:
        # Each data point spans 4 lines:
        # "dc" value (this is the ILOAD current)
        # "vref_in" value
        # "vref_master" value
        # "vref_channel" value
        if i + 3 < len(lines):
            try:
                dc_line = lines[i].strip()
                vref_in_line = lines[i+1].strip()
                vref_master_line = lines[i+2].strip()
                vref_channel_line = lines[i+3].strip()
                
                # Parse: "dc" value (ILOAD current)
                dc_match = re.match(r'"dc"\s+([-\d.eE+-]+)', dc_line)
                vref_channel_match = re.match(r'"vref_channel"\s+([-\d.eE+-]+)', vref_channel_line)
                
                if dc_match and vref_channel_match:
                    iload = float(dc_match.group(1))
                    vref_channel = float(vref_channel_match.group(1))
                    iload_data.append(iload)
                    vref_channel_data.append(vref_channel)
                i += 4
                continue
            except (ValueError, IndexError, AttributeError):
                pass
    i += 1

if not iload_data:
    print("Error: Could not parse DC data")
    exit(1)

# Calculate load regulation
vref_no_load = vref_channel_data[0]
vref_max_load = vref_channel_data[-1]
delta_v = abs(vref_max_load - vref_no_load)
regulation_percent = (delta_v / vref_no_load * 100) if abs(vref_no_load) > 1e-6 else 0

print(f"\nLoad Regulation:")
print(f"  Vref @ 0 mA load: {vref_no_load:.6f} V")
print(f"  Vref @ 20 mA load: {vref_max_load:.6f} V")
print(f"  Delta V: {delta_v:.6f} V")
print(f"  Regulation: {regulation_percent:.4f} %")

# Save results
output_file = script_dir / "measurements.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer Load Regulation Measurements\n")
    f.write("="*70 + "\n\n")
    f.write(f"Vref @ 0 mA: {vref_no_load:.6f} V\n")
    f.write(f"Vref @ 20 mA: {vref_max_load:.6f} V\n")
    f.write(f"Delta V: {delta_v:.6f} V\n")
    f.write(f"Regulation: {regulation_percent:.4f} %\n")
    f.write(f"\nTarget: < 0.1%\n")
    if regulation_percent < 0.1:
        f.write("Status: PASS\n")
    else:
        f.write("Status: FAIL\n")

print(f"\nResults saved to: {output_file}")
