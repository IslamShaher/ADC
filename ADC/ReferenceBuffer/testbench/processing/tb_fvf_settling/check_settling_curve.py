#!/usr/bin/env python3
"""Quick check of settling curve"""

import sys
from pathlib import Path
import re

results_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("ADC/ReferenceBuffer/testbench/results/tb_fvf_settling/tb_fvf_settling.raw")
tran_file = results_dir / "tran.tran"

if not tran_file.exists():
    print(f"Error: {tran_file} not found")
    sys.exit(1)

with open(tran_file, 'r') as f:
    lines = f.readlines()

in_value = False
time_data = []
vout_data = []

for line in lines:
    if line.strip() == "VALUE":
        in_value = True
        continue
    if in_value and line.strip() == "END":
        break
    if in_value:
        if line.startswith('"time"'):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    time_data.append(float(parts[1]) * 1e9)  # Convert to ns
                except:
                    pass
        elif line.startswith('"vout"'):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vout_data.append(float(parts[1]))
                except:
                    pass

print(f"Time points: {len(time_data)}")
print(f"Time range: {time_data[0]:.3f} ns to {time_data[-1]:.3f} ns")
print(f"\nFirst 10 points:")
for i in range(min(10, len(time_data))):
    print(f"  t={time_data[i]:.3f} ns, vout={vout_data[i]:.6f} V")

print(f"\nLast 10 points:")
for i in range(max(0, len(time_data)-10), len(time_data)):
    print(f"  t={time_data[i]:.3f} ns, vout={vout_data[i]:.6f} V")

# Check if still dropping
if len(vout_data) >= 2:
    initial = vout_data[0]
    final = vout_data[-1]
    drop = initial - final
    print(f"\nVoltage drop: {drop:.6f} V ({drop/initial*100:.2f}%)")
    
    # Check rate of change at end
    if len(vout_data) >= 5:
        last_5 = vout_data[-5:]
        last_5_times = time_data[-5:]
        rate = (last_5[-1] - last_5[0]) / (last_5_times[-1] - last_5_times[0])
        print(f"Rate of change at end: {rate*1e6:.2f} V/μs")
        if abs(rate) < 0.001:  # < 1 mV/μs
            print("  → Settling (slow rate)")
        else:
            print("  → Still changing (not settled)")
