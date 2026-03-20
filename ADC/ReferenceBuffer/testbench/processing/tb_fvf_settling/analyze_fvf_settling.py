#!/usr/bin/env python3
"""
Analyze FVF settling time from transient analysis
Target: < 1 ns settling to 0.1% accuracy
"""

import sys
import re
from pathlib import Path
import numpy as np

def parse_psf_ascii_tran(file_path):
    """Parse PSF ASCII format transient results"""
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    # Find VALUE section
    in_value = False
    sweep_data = []
    
    for line in lines:
        line_stripped = line.strip()
        if line_stripped == "VALUE":
            in_value = True
            continue
        if in_value and line_stripped == "END":
            break
        if in_value:
            sweep_data.append(line_stripped)
    
    time_data = []
    vout_data = []
    iload_data = []  # Load current (for verification)
    m2_ids_data = []  # M2 current
    m3_ids_data = []  # M3 current
    
    for line in sweep_data:
        if line.startswith('"time"'):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    time_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif line.startswith('"vout"'):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vout_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif '"ILOAD:ids"' in line or 'ILOAD' in line and 'ids' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    iload_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif 'XFVF.M2:ids' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    m2_ids_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif 'XFVF.M3:ids' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    m3_ids_data.append(float(parts[1]))
                except ValueError:
                    continue
    
    return time_data, vout_data, iload_data, m2_ids_data, m3_ids_data

def calculate_settling_time(time_data, vout_data, accuracy=0.001):
    """Calculate settling time to given accuracy (0.1% = 0.001)"""
    if len(time_data) == 0 or len(vout_data) == 0:
        return None, None, None
    
    # Find initial value (first few points, before load step)
    # Load step happens at t=0 or very early
    initial_end_idx = min(5, len(vout_data) // 10)  # First 5 points or 10% of data
    if initial_end_idx == 0:
        initial_end_idx = 1
    initial_value = np.mean(vout_data[:initial_end_idx])
    
    # Find final value (last portion of data, after settling)
    final_start_idx = max(int(len(vout_data) * 0.7), len(vout_data) - 10)  # Last 30% or last 10 points
    final_value = np.mean(vout_data[final_start_idx:])
    
    # Step starts immediately (t=0)
    step_start_idx = initial_end_idx
    
    step_size = abs(final_value - initial_value)
    
    if step_size < 1e-6:  # No significant step
        return None, initial_value, final_value
    
    # Find settling time (when error < accuracy)
    settling_time = None
    settling_idx = None
    
    for i in range(step_start_idx, len(time_data)):
        error = abs(vout_data[i] - final_value) / step_size if step_size > 0 else 0
        if error < accuracy:
            settling_time = time_data[i]
            settling_idx = i
            break
    
    return settling_time, initial_value, final_value

def main():
    if len(sys.argv) < 2:
        print("Usage: analyze_fvf_settling.py <results_dir>")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    tran_file = results_dir / "tran.tran"
    
    if not tran_file.exists():
        print(f"Error: {tran_file} not found")
        sys.exit(1)
    
    print("="*70)
    print("FVF Settling Time Analysis")
    print("="*70)
    
    # Parse transient data
    time_data, vout_data, iload_data, m2_ids_data, m3_ids_data = parse_psf_ascii_tran(tran_file)
    
    if len(time_data) == 0:
        print("Error: No transient data found")
        sys.exit(1)
    
    print(f"\nTransient data points: {len(time_data)}")
    print(f"Time range: {time_data[0]*1e9:.3f} ns to {time_data[-1]*1e9:.3f} ns")
    
    # Verify load current
    if len(iload_data) > 0:
        print(f"\nLoad Current Verification:")
        print(f"  ILOAD (first point): {iload_data[0]*1e3:.3f} mA")
        if len(iload_data) > 10:
            # Check after step (should be 20mA)
            iload_after = iload_data[10] if len(iload_data) > 10 else iload_data[-1]
            print(f"  ILOAD (after step): {iload_after*1e3:.3f} mA (target: 20.0 mA)")
        print(f"  ILOAD (last point): {iload_data[-1]*1e3:.3f} mA")
    
    # Check device currents
    if len(m2_ids_data) > 0 and len(m3_ids_data) > 0:
        print(f"\nDevice Currents (at end):")
        print(f"  M2 current: {abs(m2_ids_data[-1])*1e3:.3f} mA")
        print(f"  M3 current: {abs(m3_ids_data[-1])*1e3:.3f} mA")
        print(f"  Total sourced: {abs(m2_ids_data[-1] + m3_ids_data[-1])*1e3:.3f} mA")
        if len(iload_data) > 0:
            print(f"  Load current: {abs(iload_data[-1])*1e3:.3f} mA")
            mismatch = abs(iload_data[-1]) - abs(m2_ids_data[-1] + m3_ids_data[-1])
            print(f"  Current mismatch: {mismatch*1e3:.3f} mA")
    
    # Calculate settling time
    settling_time, initial_value, final_value = calculate_settling_time(
        time_data, vout_data, accuracy=0.001  # 0.1% accuracy
    )
    
    if settling_time is None:
        print("\n⚠️  Settling time not reached within simulation time")
        print(f"   Initial value: {initial_value:.6f} V")
        print(f"   Final value: {final_value:.6f} V")
        print(f"   Step size: {abs(final_value - initial_value):.6f} V")
    else:
        step_size = abs(final_value - initial_value)
        print(f"\nSettling Analysis:")
        print(f"  Initial value: {initial_value:.6f} V")
        print(f"  Final value: {final_value:.6f} V")
        print(f"  Step size: {step_size:.6f} V")
        print(f"  Settling time (0.1%): {settling_time*1e9:.3f} ns")
        
        # Check against target
        target = 1e-9  # 1 ns
        if settling_time < target:
            print(f"  ✅ PASS (target: < {target*1e9:.0f} ns)")
        else:
            gap = (settling_time - target) * 1e9
            print(f"  ❌ FAIL (target: < {target*1e9:.0f} ns, gap: {gap:.3f} ns)")
    
    # Calculate time constant
    if settling_time and initial_value and final_value:
        step_size = abs(final_value - initial_value)
        # Find time when error = 1/e (63.2% of step)
        target_63 = final_value - step_size * 0.368
        tau = None
        for i in range(len(time_data)):
            if abs(vout_data[i] - target_63) < step_size * 0.01:
                tau = time_data[i]
                break
        
        if tau:
            print(f"\nTime Constant (τ):")
            print(f"  τ = {tau*1e12:.1f} ps")
            print(f"  7τ = {7*tau*1e9:.3f} ns (theoretical settling to 0.1%)")
    
    print("\n" + "="*70)
    print("Target Specification: < 1 ns")
    print("="*70)

if __name__ == "__main__":
    main()
