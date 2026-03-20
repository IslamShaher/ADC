#!/usr/bin/env python3
"""
Run CDAC Code Sweep Simulations
- Run DC and transient simulations for each code
- Extract DC output and settling time
- Compare with expected values
"""

import os
import sys
import subprocess
import numpy as np
import pandas as pd
import re

def run_simulation_for_code(code, script_dir):
    """Run simulation for a specific CDAC code"""
    netlist_dir = os.path.join(script_dir, '../../netlists')
    netlist_template = os.path.join(netlist_dir, 'tb_cdac_code_sweep.scs')
    
    # Extract MSB and LSB
    code_msb = (code >> 6) & 0x1F
    code_lsb = code & 0x3F
    
    # Read template
    with open(netlist_template, 'r') as f:
        netlist_content = f.read()
    
    # Replace code parameters
    netlist_content = re.sub(r'parameters code_msb=\d+', f'parameters code_msb={code_msb}', netlist_content)
    netlist_content = re.sub(r'parameters code_lsb=\d+', f'parameters code_lsb={code_lsb}', netlist_content)
    
    # Save modified netlist
    netlist_file = os.path.join(netlist_dir, f'tb_cdac_code_sweep_code{code}.scs')
    with open(netlist_file, 'w') as f:
        f.write(netlist_content)
    
    # Run simulation using automation script
    # For now, return placeholder - actual implementation would call simulation
    return None, None, None

def calculate_expected_output(code, vrefp=1.0, vrefn=0.0, vcm=0.5):
    """Calculate expected CDAC output"""
    vref_range = vrefp - vrefn
    vout_single = vcm + (code / 2048.0) * vref_range
    vout_diff = (code / 2048.0) * vref_range * 2
    return vout_single, vout_diff

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Test codes
    test_codes = [0, 1, 16, 32, 64, 128, 256, 512, 1024, 2047]
    
    results = []
    
    print("="*70)
    print("CDAC Code Sweep Simulation")
    print("="*70)
    print(f"Testing {len(test_codes)} codes")
    print()
    
    for code in test_codes:
        code_msb = (code >> 6) & 0x1F
        code_lsb = code & 0x3F
        
        # Calculate expected
        vout_single_exp, vout_diff_exp = calculate_expected_output(code)
        
        print(f"Code {code:4d} (MSB={code_msb:2d}, LSB={code_lsb:2d}): ", end='')
        
        # For now, use placeholder values
        # In actual implementation, run simulation and extract results
        vout_diff_sim = None
        vout_single_sim = None
        settling_time = None
        
        if vout_diff_sim is not None:
            error_mv = (vout_diff_sim - vout_diff_exp) * 1e3
            error_lsb = error_mv / (1000.0 / 2048.0)  # LSB in mV
            print(f"Vout={vout_diff_sim*1e3:.3f} mV, Error={error_mv:.3f} mV ({error_lsb:.3f} LSB), Settling={settling_time:.3f} ns")
        else:
            print(f"Expected: {vout_diff_exp*1e3:.3f} mV (simulation not run)")
        
        results.append({
            'Code': code,
            'Code_MSB': code_msb,
            'Code_LSB': code_lsb,
            'Code_Binary': f"{code:011b}",
            'Vout_Diff_Expected_mV': vout_diff_exp * 1e3,
            'Vout_Single_Expected_mV': vout_single_exp * 1e3,
            'Vout_Diff_Simulated_mV': vout_diff_sim * 1e3 if vout_diff_sim else None,
            'Vout_Single_Simulated_mV': vout_single_sim * 1e3 if vout_single_sim else None,
            'Error_mV': error_mv if vout_diff_sim else None,
            'Error_LSB': error_lsb if vout_diff_sim else None,
            'Settling_Time_ns': settling_time,
        })
    
    # Create DataFrame
    df = pd.DataFrame(results)
    
    # Save results
    output_csv = os.path.join(script_dir, 'cdac_code_sweep_results.csv')
    df.to_csv(output_csv, index=False)
    
    print("\n" + "="*70)
    print("Results Summary")
    print("="*70)
    print(df.to_string(index=False))
    print(f"\n✓ Results saved to: {output_csv}")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
