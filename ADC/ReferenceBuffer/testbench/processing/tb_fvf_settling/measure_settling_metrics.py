#!/usr/bin/env python3
"""
Measure overshoot, undershoot, and settling time from FVF settling simulation
"""

import sys
import numpy as np
from pathlib import Path

def parse_psf_ascii_tran(file_path):
    """Parse PSF ASCII format transient results"""
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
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
    vcap_data = []
    vctrl_data = []
    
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
        elif '"vcap_node"' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vcap_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif '"vctrl"' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vctrl_data.append(float(parts[1]))
                except ValueError:
                    continue
    
    return time_data, vout_data, vcap_data, vctrl_data

def find_switching_time(time_data, vctrl_data):
    """Find when switching occurs"""
    if len(vctrl_data) == 0:
        return None, None
    
    vctrl = np.array(vctrl_data)
    vctrl_diff = np.abs(np.diff(vctrl))
    
    if np.max(vctrl_diff) > 0.1:  # Significant change
        switch_idx = np.argmax(vctrl_diff)
        switch_time = time_data[switch_idx]
        return switch_time, switch_idx
    return None, None

def measure_overshoot_undershoot(time_data, vout_data, switch_time, switch_idx):
    """Measure overshoot and undershoot"""
    if switch_time is None:
        return None, None, None, None
    
    # Initial value (before switching)
    initial_end_idx = max(0, switch_idx - 10)
    initial_value = np.mean(vout_data[:initial_end_idx]) if initial_end_idx > 0 else vout_data[0]
    
    # Find peak (overshoot) and valley (undershoot) after switching
    post_switch_data = vout_data[switch_idx:]
    post_switch_time = np.array(time_data[switch_idx:])
    
    if len(post_switch_data) == 0:
        return None, None, None, None
    
    # Find maximum (overshoot)
    max_idx = np.argmax(post_switch_data)
    max_value = post_switch_data[max_idx]
    max_time = post_switch_time[max_idx]
    overshoot = max_value - initial_value
    
    # Find minimum (undershoot)
    min_idx = np.argmin(post_switch_data)
    min_value = post_switch_data[min_idx]
    min_time = post_switch_time[min_idx]
    undershoot = initial_value - min_value
    
    return overshoot, undershoot, max_time, min_time

def measure_settling_time(time_data, vout_data, switch_time, switch_idx, accuracy=0.001):
    """Measure settling time to given accuracy (0.1% = 0.001)"""
    if switch_time is None:
        return None, None, None
    
    # Initial value (before switching)
    initial_end_idx = max(0, switch_idx - 10)
    initial_value = np.mean(vout_data[:initial_end_idx]) if initial_end_idx > 0 else vout_data[0]
    
    # Final value (last 20% of data)
    final_start_idx = int(len(vout_data) * 0.8)
    final_value = np.mean(vout_data[final_start_idx:])
    
    step_size = abs(final_value - initial_value)
    
    if step_size < 1e-6:
        return None, initial_value, final_value
    
    # Find settling time (when error < accuracy)
    settling_time = None
    settling_idx = None
    
    for i in range(switch_idx, len(time_data)):
        error = abs(vout_data[i] - final_value) / step_size if step_size > 0 else 0
        if error < accuracy:
            settling_time = time_data[i] - switch_time
            settling_idx = i
            break
    
    return settling_time, initial_value, final_value

def main():
    if len(sys.argv) < 2:
        print("Usage: measure_settling_metrics.py <results_dir>")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    tran_file = results_dir / "tran.tran"
    
    if not tran_file.exists():
        print(f"Error: {tran_file} not found")
        sys.exit(1)
    
    print("="*70)
    print("FVF Settling Metrics Analysis")
    print("="*70)
    
    # Parse data
    time_data, vout_data, vcap_data, vctrl_data = parse_psf_ascii_tran(tran_file)
    
    if len(time_data) == 0:
        print("Error: No transient data found")
        sys.exit(1)
    
    time_ns = np.array(time_data) * 1e9
    vout = np.array(vout_data)
    
    # Find switching time
    switch_time, switch_idx = find_switching_time(time_data, vctrl_data)
    
    if switch_time is None:
        print("⚠️  Warning: Could not find switching time")
        switch_time = time_data[0]
        switch_idx = 0
    
    switch_time_ns = switch_time * 1e9
    
    print(f"\nSwitching Time: {switch_time_ns:.3f} ns")
    
    # Measure overshoot/undershoot
    overshoot, undershoot, max_time, min_time = measure_overshoot_undershoot(
        time_data, vout_data, switch_time, switch_idx
    )
    
    print(f"\n{'='*70}")
    print("Overshoot/Undershoot Analysis")
    print(f"{'='*70}")
    
    if overshoot is not None:
        print(f"Overshoot: {overshoot*1e6:.3f} µV ({overshoot*100/abs(vout[0]):.4f}%)")
        print(f"  Peak time: {max_time*1e9:.3f} ns")
        print(f"  Peak value: {np.max(vout[switch_idx:])*1e3:.3f} mV")
    else:
        print("Overshoot: Not detected")
    
    if undershoot is not None:
        print(f"Undershoot: {undershoot*1e6:.3f} µV ({undershoot*100/abs(vout[0]):.4f}%)")
        print(f"  Valley time: {min_time*1e9:.3f} ns")
        print(f"  Valley value: {np.min(vout[switch_idx:])*1e3:.3f} mV")
    else:
        print("Undershoot: Not detected")
    
    # Measure settling time for different relative accuracies (for reference)
    print(f"\n{'='*70}")
    print("Settling Time Analysis (Relative Error)")
    print(f"{'='*70}")
    
    accuracies = [0.001, 0.0005, 0.0001]  # 0.1%, 0.05%, 0.01%
    accuracy_names = ["0.1%", "0.05%", "0.01%"]
    
    last_initial = None
    last_final = None
    last_step = None
    
    for acc, acc_name in zip(accuracies, accuracy_names):
        settling_time, initial_value, final_value = measure_settling_time(
            time_data, vout_data, switch_time, switch_idx, accuracy=acc
        )
        last_initial = initial_value
        last_final = final_value
        last_step = abs(final_value - initial_value)
        
        if settling_time is not None:
            print(f"{acc_name} accuracy: {settling_time*1e9:.3f} ns")
        else:
            print(f"{acc_name} accuracy: Not reached within simulation time")
    
    # Absolute error spec: |Vout - Vfinal| < LSB/4
    print(f"\n{'='*70}")
    print("Settling Time Analysis (Absolute Error: LSB/4)")
    print(f"{'='*70}")
    
    # ADC spec: 11 bits, 1.0 V range (from CDAC design doc)
    V_RANGE = 1.0  # V
    N_BITS = 11
    LSB = V_RANGE / (2**N_BITS)
    ERR_ABS = LSB / 4.0  # LSB/4
    
    # Use last_initial/last_final if available, else recompute
    if last_step is None:
        # Fallback
        initial_value = vout[0]
        final_value = vout[-1]
        last_step = abs(final_value - initial_value)
    
    if last_step < 1e-12:
        print("Step size too small to define LSB/4 settling time")
    else:
        # Convert absolute error to relative fraction of step
        rel_acc = ERR_ABS / last_step
        settling_time_lsb, initial_value_lsb, final_value_lsb = measure_settling_time(
            time_data, vout_data, switch_time, switch_idx, accuracy=rel_acc
        )
        
        print(f"Target |error| < LSB/4 = {ERR_ABS*1e6:.3f} µV (for 11-bit, 1.0 V range)")
        if settling_time_lsb is not None:
            print(f"Settling time to LSB/4: {settling_time_lsb*1e9:.3f} ns")
            if settling_time_lsb*1e9 < 1.0:
                print("  ✅ PASS (target: < 1 ns)")
            else:
                print(f"  ❌ FAIL (target: < 1 ns, gap: {(settling_time_lsb*1e9 - 1.0):.3f} ns)")
        else:
            print("Settling to LSB/4: Not reached within simulation time")
    
    # Final statistics
    print(f"\n{'='*70}")
    print("Final Statistics")
    print(f"{'='*70}")
    print(f"Initial value: {vout[0]*1e3:.3f} mV")
    print(f"Final value: {vout[-1]*1e3:.3f} mV")
    print(f"Step size: {abs(vout[-1] - vout[0])*1e6:.3f} µV")
    print(f"Simulation time: {time_ns[-1]:.3f} ns")
    
    print(f"\n{'='*70}")

if __name__ == "__main__":
    main()
