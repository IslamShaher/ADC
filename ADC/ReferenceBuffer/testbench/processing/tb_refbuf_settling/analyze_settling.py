#!/usr/bin/env python3
"""
Extract settling time measurements from reference buffer settling testbench
"""

import re
import os
from pathlib import Path

# Find results directory
script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_settling" / "tb_refbuf_settling.raw"
tran_file = results_dir / "tran.tran"

if not tran_file.exists():
    print(f"Error: {tran_file} not found")
    exit(1)

# Parse PSF ASCII format
print("="*70)
print("Reference Buffer Settling Time Analysis")
print("="*70)

# Read tran.tran file
with open(tran_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section and parse multi-line format
in_value = False
time_data = []
vref_channel_data = []
vref_master_data = []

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
        # "time" value
        # "vref_in" value
        # "vref_master" value
        # "vref_channel" value
        if i + 3 < len(lines):
            try:
                time_line = lines[i].strip()
                vref_in_line = lines[i+1].strip()
                vref_master_line = lines[i+2].strip()
                vref_channel_line = lines[i+3].strip()
                
                # Parse: "time" value
                time_match = re.match(r'"time"\s+([-\d.eE+-]+)', time_line)
                vref_master_match = re.match(r'"vref_master"\s+([-\d.eE+-]+)', vref_master_line)
                vref_channel_match = re.match(r'"vref_channel"\s+([-\d.eE+-]+)', vref_channel_line)
                
                if time_match and vref_master_match and vref_channel_match:
                    time = float(time_match.group(1))
                    vref_master = float(vref_master_match.group(1))
                    vref_channel = float(vref_channel_match.group(1))
                    time_data.append(time)
                    vref_master_data.append(vref_master)
                    vref_channel_data.append(vref_channel)
                i += 4
                continue
            except (ValueError, IndexError, AttributeError):
                pass
    i += 1

if not time_data:
    print("Error: Could not parse transient data")
    exit(1)

# Find settling time (time to reach 0.1% of final value)
final_value = vref_channel_data[-1]
initial_value = vref_channel_data[0]
step_size = abs(final_value - initial_value)
target_accuracy = 0.001  # 0.1%

settling_time = None
for i, (t, v) in enumerate(zip(time_data, vref_channel_data)):
    error = abs(v - final_value) / step_size if step_size > 0 else 0
    if error < target_accuracy:
        settling_time = t
        break

print(f"\nSettling Analysis:")
print(f"  Initial value: {initial_value:.6f} V")
print(f"  Final value: {final_value:.6f} V")
print(f"  Step size: {step_size:.6f} V")
if settling_time:
    print(f"  Settling time (0.1%): {settling_time*1e9:.3f} ns")
else:
    print(f"  Settling time (0.1%): > {time_data[-1]*1e9:.3f} ns (not reached)")

# Save results
output_file = script_dir / "measurements.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer Settling Time Measurements\n")
    f.write("="*70 + "\n\n")
    f.write(f"Initial value: {initial_value:.6f} V\n")
    f.write(f"Final value: {final_value:.6f} V\n")
    f.write(f"Step size: {step_size:.6f} V\n")
    if settling_time:
        f.write(f"Settling time (0.1%): {settling_time*1e9:.3f} ns\n")
    else:
        f.write(f"Settling time (0.1%): > {time_data[-1]*1e9:.3f} ns\n")
    f.write(f"\nTarget: < 1 ns\n")
    if settling_time and settling_time < 1e-9:
        f.write("Status: PASS\n")
    else:
        f.write("Status: FAIL (or not reached)\n")

print(f"\nResults saved to: {output_file}")
