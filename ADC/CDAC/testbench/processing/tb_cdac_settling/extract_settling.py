#!/usr/bin/env python3
"""
Extract CDAC Settling Time from Simulation Results
Target: < 1 ns settling to 0.1% accuracy
"""

import os
import sys
import numpy as np

def parse_psf_ascii(filepath):
    """Parse PSF ASCII file and extract waveforms using regex"""
    import re
    
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Extract all time points
    time_pattern = r'"time"\s+([\d.eE+-]+)'
    times = [float(x) for x in re.findall(time_pattern, content)]
    
    # Extract signal values
    result = {'time': np.array(times)}
    
    # Find all signal names from TRACE section
    trace_section = re.search(r'TRACE(.*?)VALUE', content, re.DOTALL)
    if trace_section:
        signal_lines = trace_section.group(1).strip().split('\n')
        for line in signal_lines:
            parts = line.split('"')
            if len(parts) >= 2:
                signal_name = parts[1].strip()
                if signal_name and signal_name != "time":
                    # Extract values for this signal
                    pattern = f'"{re.escape(signal_name)}"\\s+([\\d.eE+-]+)'
                    values = [float(x) for x in re.findall(pattern, content)]
                    if len(values) == len(times):
                        result[signal_name] = np.array(values)
    
    return result

def extract_settling_time(time, voltage, final_value, accuracy=0.001):
    """
    Extract settling time: time to reach within accuracy% of final value
    accuracy: 0.001 = 0.1%
    """
    if len(voltage) == 0:
        return None, None, None
    
    # Find final value (last 10% of simulation)
    end_idx = int(len(voltage) * 0.9)
    if end_idx >= len(voltage):
        end_idx = len(voltage) - 1
    final_val = np.mean(voltage[end_idx:])
    
    # Calculate error band (0.1% of step size)
    step_size = abs(final_val - voltage[0])
    error_band = step_size * accuracy
    
    # Find when signal enters error band and stays
    settled = False
    settling_time = None
    settling_start_idx = None
    
    for i in range(len(voltage)):
        error = abs(voltage[i] - final_val)
        if error <= error_band:
            if not settled:
                settled = True
                settling_start_idx = i
            # Check if it stays settled
            if i - settling_start_idx > 10:  # Stay settled for 10 points
                settling_time = time[settling_start_idx] if settling_start_idx < len(time) else None
                break
        else:
            settled = False
            settling_start_idx = None
    
    return settling_time, final_val, error_band

def main():
    # Find results directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(script_dir, '../../results/tb_cdac_settling')
    raw_dir = os.path.join(results_dir, 'tb_cdac_settling.raw')
    tran_file = os.path.join(raw_dir, 'tran.tran')
    
    if not os.path.exists(tran_file):
        print(f"Error: Results file not found: {tran_file}")
        return 1
    
    print("="*70)
    print("CDAC Settling Time Analysis")
    print("="*70)
    print(f"Results file: {tran_file}")
    print()
    
    # Parse results
    print("Parsing simulation results...")
    data = parse_psf_ascii(tran_file)
    
    if len(data) == 0 or 'time' not in data:
        print("Error: Could not parse data. Trying simple extraction...")
        # Simple extraction: read file and find time-value pairs
        with open(tran_file, 'r') as f:
            content = f.read()
            # Look for time and vcmp values
            import re
            time_pattern = r'"time"\s+([\d.eE+-]+)'
            vcmp_p_pattern = r'"vcmp_p_lsb"\s+([\d.eE+-]+)'
            vcmp_n_pattern = r'"vcmp_n_lsb"\s+([\d.eE+-]+)'
            
            times = [float(x) for x in re.findall(time_pattern, content)]
            vcmp_p = [float(x) for x in re.findall(vcmp_p_pattern, content)]
            vcmp_n = [float(x) for x in re.findall(vcmp_n_pattern, content)]
            
            if len(times) > 0 and len(vcmp_p) > 0 and len(vcmp_n) > 0:
                data = {
                    'time': np.array(times),
                    'vcmp_p_lsb': np.array(vcmp_p),
                    'vcmp_n_lsb': np.array(vcmp_n)
                }
            else:
                print(f"Error: Could not extract data")
                return 1
    
    print(f"Found signals: {list(data.keys())}")
    
    # Extract differential output
    if 'vcmp_p_lsb' in data and 'vcmp_n_lsb' in data:
        time = data['time']
        vcmp_p = data['vcmp_p_lsb']
        vcmp_n = data['vcmp_n_lsb']
        vdiff = vcmp_p - vcmp_n
    else:
        print(f"Error: Could not find vcmp_p_lsb or vcmp_n_lsb")
        print(f"Available signals: {list(data.keys())}")
        return 1
    
    print(f"Time range: {time[0]*1e9:.3f} ns to {time[-1]*1e9:.3f} ns")
    print(f"Number of points: {len(time)}")
    print(f"Voltage range (diff): {vdiff.min()*1e3:.3f} mV to {vdiff.max()*1e3:.3f} mV")
    print()
    
    # Calculate final value
    final_value = np.mean(vdiff[-int(len(vdiff)*0.1):])
    initial_value = vdiff[0]
    
    print(f"Initial value: {initial_value*1e3:.3f} mV")
    print(f"Final value: {final_value*1e3:.3f} mV")
    print(f"Step size: {(final_value - initial_value)*1e3:.3f} mV")
    print()
    
    # Extract settling time
    settling_time, final_val, error_band = extract_settling_time(
        time, vdiff, final_value, accuracy=0.001
    )
    
    print("="*70)
    print("SETTLING TIME MEASUREMENT")
    print("="*70)
    
    if settling_time is None:
        print("⚠ Warning: Could not determine settling time")
        print("Signal may not have settled within 0.1% accuracy")
        settling_time_ns = None
    else:
        settling_time_ns = settling_time * 1e9
        print(f"Settling time: {settling_time_ns:.3f} ns")
        print(f"Target: < 1.0 ns")
        
        if settling_time_ns < 1.0:
            print("✓ PASS: Settling time meets specification!")
            status = "PASS"
        else:
            print("✗ FAIL: Settling time exceeds specification")
            print(f"   Exceeded by: {settling_time_ns - 1.0:.3f} ns")
            status = "FAIL"
        
        print()
        print(f"Final value: {final_val*1e3:.3f} mV")
        print(f"Error band (±0.1%): ±{error_band*1e3:.6f} mV")
        print()
    
    # Save results
    output_file = os.path.join(script_dir, 'settling_measurements.txt')
    with open(output_file, 'w') as f:
        f.write("CDAC Settling Time Measurement\n")
        f.write("="*70 + "\n\n")
        if settling_time_ns:
            f.write(f"Settling time: {settling_time_ns:.3f} ns\n")
            f.write(f"Target: < 1.0 ns\n")
            f.write(f"Status: {status}\n\n")
        else:
            f.write(f"Settling time: N/A (could not determine)\n")
            f.write(f"Target: < 1.0 ns\n")
            f.write(f"Status: UNKNOWN\n\n")
        f.write(f"Initial value: {initial_value*1e3:.3f} mV\n")
        f.write(f"Final value: {final_value*1e3:.3f} mV\n")
        f.write(f"Step size: {(final_value - initial_value)*1e3:.3f} mV\n")
    
    print(f"Results saved to: {output_file}")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
