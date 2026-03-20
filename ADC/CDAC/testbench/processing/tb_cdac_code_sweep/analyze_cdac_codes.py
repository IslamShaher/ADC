#!/usr/bin/env python3
"""
Analyze CDAC Code Sweep Results
- Calculate expected DC outputs for different codes
- Compare with simulated results
- Measure settling time for each code
- Generate comparison table
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import re

def calculate_expected_output(code, vrefp=1.0, vrefn=0.0, vcm=0.5, n_bits=11):
    """
    Calculate expected CDAC output for a given code
    For split-capacitor CDAC (5+6 bits):
    - MSB: 5 bits (0-31)
    - LSB: 6 bits (0-63)
    - Total: 11 bits (0-2047)
    
    Output formula for split-capacitor:
    Vout_diff = (D / 2^N) * (Vrefp - Vrefn)
    Where D is the digital code (0-2047)
    """
    # Extract MSB and LSB
    code_msb = (code >> 6) & 0x1F  # Upper 5 bits
    code_lsb = code & 0x3F          # Lower 6 bits
    
    # For split-capacitor CDAC:
    # Vout = Vcm + (code_msb / 32) * (Vrefp - Vrefn) + (code_lsb / 64) * (Vrefp - Vrefn) / 32
    # Simplified: Vout = Vcm + (code / 2048) * (Vrefp - Vrefn)
    
    vref_range = vrefp - vrefn
    vout_single = vcm + (code / (2**n_bits)) * vref_range
    
    # Differential output (positive - negative)
    # For code D, positive side gets more, negative gets less
    vout_diff = (code / (2**n_bits)) * vref_range * 2  # Differential is 2x single-ended
    
    return vout_single, vout_diff, code_msb, code_lsb

def parse_psf_ascii(filepath):
    """Parse PSF ASCII file and extract waveforms"""
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Extract time points
    time_pattern = r'"time"\s+([\d.eE+-]+)'
    times = [float(x) for x in re.findall(time_pattern, content)]
    
    result = {'time': np.array(times)}
    
    # Extract signal values
    trace_section = re.search(r'TRACE(.*?)VALUE', content, re.DOTALL)
    if trace_section:
        signal_lines = trace_section.group(1).strip().split('\n')
        for line in signal_lines:
            parts = line.split('"')
            if len(parts) >= 2:
                signal_name = parts[1].strip()
                if signal_name and signal_name != "time":
                    pattern = f'"{re.escape(signal_name)}"\\s+([\\d.eE+-]+)'
                    values = [float(x) for x in re.findall(pattern, content)]
                    if len(values) == len(times):
                        result[signal_name] = np.array(values)
    
    return result

def extract_settling_time(time, voltage, final_value, accuracy=0.001):
    """Extract settling time: time to reach within accuracy% of final value"""
    if len(voltage) == 0:
        return None
    
    step_size = abs(final_value - voltage[0])
    error_band = step_size * accuracy
    
    for i in range(len(voltage)):
        error = abs(voltage[i] - final_value)
        if error <= error_band:
            settled_count = 0
            for j in range(i, min(i+10, len(voltage))):
                if abs(voltage[j] - final_value) <= error_band:
                    settled_count += 1
            if settled_count >= 10:
                return time[i]
    
    return None

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(script_dir, '../../results/tb_cdac_code_sweep')
    
    # Test codes: key points for 11-bit CDAC
    test_codes = [
        0,      # All zeros
        1,      # LSB
        16,     # MSB bit 4
        32,     # MSB bit 5
        64,     # LSB bit 6
        128,    # LSB bit 7
        256,    # LSB bit 8
        512,    # LSB bit 9
        1024,   # MSB bit 10
        2047,   # All ones (max code)
    ]
    
    results = []
    
    print("="*70)
    print("CDAC Code Sweep Analysis")
    print("="*70)
    print(f"Testing {len(test_codes)} codes: {test_codes}")
    print()
    
    for code in test_codes:
        code_msb = (code >> 6) & 0x1F
        code_lsb = code & 0x3F
        
        # Calculate expected values
        vout_single_exp, vout_diff_exp, _, _ = calculate_expected_output(code)
        
        # Look for simulation results for this code
        # For now, we'll use a simplified approach - run DC analysis
        # In actual implementation, you would run simulations for each code
        
        # Expected values
        results.append({
            'Code': code,
            'Code_MSB': code_msb,
            'Code_LSB': code_lsb,
            'Code_Binary': f"{code:011b}",
            'Vout_Diff_Expected_mV': vout_diff_exp * 1e3,
            'Vout_Single_Expected_mV': vout_single_exp * 1e3,
            'Vout_Diff_Simulated_mV': None,  # Will be filled from simulation
            'Vout_Single_Simulated_mV': None,
            'Error_mV': None,
            'Error_LSB': None,
            'Settling_Time_ns': None,
        })
    
    # Create DataFrame
    df = pd.DataFrame(results)
    
    # Save results
    output_csv = os.path.join(script_dir, 'cdac_code_analysis.csv')
    df.to_csv(output_csv, index=False)
    
    # Create comparison table
    print("\n" + "="*70)
    print("CDAC Code Analysis Results")
    print("="*70)
    print(df.to_string(index=False))
    print()
    
    # Create plot
    fig, axes = plt.subplots(2, 1, figsize=(14, 10))
    
    # Plot 1: Expected vs Simulated DC Output
    ax1 = axes[0]
    codes = df['Code'].values
    vout_exp = df['Vout_Diff_Expected_mV'].values
    
    ax1.plot(codes, vout_exp, 'b-o', linewidth=2, markersize=8, label='Expected', alpha=0.8)
    if df['Vout_Diff_Simulated_mV'].notna().any():
        vout_sim = df['Vout_Diff_Simulated_mV'].values
        ax1.plot(codes, vout_sim, 'r-s', linewidth=2, markersize=8, label='Simulated', alpha=0.8)
    
    ax1.set_xlabel('CDAC Code', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Differential Output (mV)', fontsize=12, fontweight='bold')
    ax1.set_title('CDAC DC Transfer Characteristic', fontsize=14, fontweight='bold')
    ax1.legend(loc='best', fontsize=11)
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim([-50, 2100])
    
    # Plot 2: Error (if simulated data available)
    ax2 = axes[1]
    if df['Error_mV'].notna().any():
        error = df['Error_mV'].values
        ax2.plot(codes, error, 'g-o', linewidth=2, markersize=8, label='Error')
        ax2.axhline(0, color='k', linestyle='--', linewidth=1, alpha=0.5)
        ax2.set_xlabel('CDAC Code', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Error (mV)', fontsize=12, fontweight='bold')
        ax2.set_title('CDAC Linearity Error', fontsize=14, fontweight='bold')
        ax2.legend(loc='best', fontsize=11)
        ax2.grid(True, alpha=0.3)
        ax2.set_xlim([-50, 2100])
    else:
        ax2.text(0.5, 0.5, 'Simulation results not available.\nRun simulations for each code to get error data.', 
                transform=ax2.transAxes, fontsize=12, ha='center', va='center',
                bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.8))
        ax2.axis('off')
    
    plt.tight_layout()
    
    # Save plot
    output_png = os.path.join(script_dir, 'cdac_code_analysis.png')
    output_pdf = os.path.join(script_dir, 'cdac_code_analysis.pdf')
    plt.savefig(output_png, dpi=300, bbox_inches='tight')
    plt.savefig(output_pdf, bbox_inches='tight')
    
    print(f"\n✓ Results saved:")
    print(f"  CSV: {output_csv}")
    print(f"  PNG: {output_png}")
    print(f"  PDF: {output_pdf}")
    
    # Create summary table
    summary_file = os.path.join(script_dir, 'cdac_code_summary.txt')
    with open(summary_file, 'w') as f:
        f.write("="*70 + "\n")
        f.write("CDAC Code Sweep Analysis Summary\n")
        f.write("="*70 + "\n\n")
        f.write(df.to_string(index=False))
        f.write("\n\n")
        f.write("Expected Output Formula:\n")
        f.write("Vout_diff = (Code / 2048) * (Vrefp - Vrefn) * 2\n")
        f.write("Where: Code = 0 to 2047 (11-bit)\n")
        f.write("       Vrefp = 1.0 V, Vrefn = 0.0 V\n")
        f.write("       Differential output = 2x single-ended\n")
    
    print(f"  Summary: {summary_file}")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
