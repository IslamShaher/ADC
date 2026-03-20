#!/usr/bin/env python3
"""
Sweep buffer capacitance and current, measure impact on settling time
"""

import sys
import subprocess
import re
from pathlib import Path

# Get workspace paths
SCRIPT_DIR = Path(__file__).parent
PROCESSING_DIR = SCRIPT_DIR.parent
TESTBENCH_DIR = PROCESSING_DIR.parent
REFBUF_DIR = TESTBENCH_DIR.parent
ADC_DIR = REFBUF_DIR.parent
WORKSPACE_ROOT = ADC_DIR.parent

TB_CDAC = TESTBENCH_DIR / "netlists" / "tb_fvf_settling_cdac.scs"
MEASURE_SCRIPT = SCRIPT_DIR / "measure_settling_metrics.py"

# Sweep parameters
C_DECAP_VALUES = [1e-12, 2e-12, 5e-12]  # 1pF, 2pF, 5pF
IBIAS_VALUES = [0.8e-3, 1.2e-3, 1.6e-3, 2.0e-3]  # 0.8mA, 1.2mA, 1.6mA, 2.0mA

def update_testbench(cdecap, ibias):
    """Update testbench with new parameters"""
    with open(TB_CDAC, 'r') as f:
        content = f.read()
    
    # Update cdecap
    content = re.sub(r'parameters cdecap=[\d.e-]+', f'parameters cdecap={cdecap}', content)
    
    # Update ibias
    content = re.sub(r'parameters ibias=[\d.e-]+', f'parameters ibias={ibias}', content)
    content = re.sub(r'ibias=[\d.e-]+[um]', f'ibias={ibias}', content)
    
    with open(TB_CDAC, 'w') as f:
        f.write(content)

def run_simulation():
    """Run simulation"""
    run_script = PROCESSING_DIR / "tb_fvf_settling" / "run_cdac_settling.py"
    result = subprocess.run([sys.executable, str(run_script)],
                          capture_output=True, text=True, timeout=600)
    return result.returncode == 0

def extract_settling_time():
    """Extract settling time from results"""
    results_dir = TESTBENCH_DIR / "results" / "tb_fvf_settling_cdac" / "tb_fvf_settling_cdac.raw"
    
    result = subprocess.run([sys.executable, str(MEASURE_SCRIPT), str(results_dir)],
                          capture_output=True, text=True, timeout=60)
    
    output = result.stdout
    # Extract 0.1% settling time
    match = re.search(r'0\.1% accuracy: ([\d.]+) ns', output)
    if match:
        return float(match.group(1))
    
    # Check if not reached
    if "Not reached" in output:
        return None
    
    return None

def main():
    print("="*70)
    print("Buffer Parameter Sweep: Impact on Settling Time")
    print("="*70)
    print(f"\nSweeping:")
    print(f"  C_DECAP: {[f'{c*1e12:.1f}pF' for c in C_DECAP_VALUES]}")
    print(f"  IBIAS: {[f'{i*1e3:.1f}mA' for i in IBIAS_VALUES]}")
    print(f"\nTotal combinations: {len(C_DECAP_VALUES) * len(IBIAS_VALUES)}")
    
    results = []
    
    for cdecap in C_DECAP_VALUES:
        for ibias in IBIAS_VALUES:
            print(f"\n{'='*70}")
            print(f"Testing: C_DECAP={cdecap*1e12:.1f}pF, IBIAS={ibias*1e3:.1f}mA")
            print(f"{'='*70}")
            
            # Update testbench
            update_testbench(cdecap, ibias)
            
            # Run simulation
            print("Running simulation...")
            if not run_simulation():
                print("✗ Simulation failed")
                results.append((cdecap, ibias, None, "FAILED"))
                continue
            
            # Extract settling time
            print("Extracting settling time...")
            settling_time = extract_settling_time()
            
            if settling_time is not None:
                status = "PASS" if settling_time < 1.0 else "FAIL"
                print(f"  Settling time: {settling_time:.3f} ns ({status})")
            else:
                settling_time = float('inf')
                status = "NOT_REACHED"
                print(f"  Settling time: Not reached within simulation time")
            
            results.append((cdecap, ibias, settling_time, status))
    
    # Print summary
    print(f"\n{'='*70}")
    print("Sweep Results Summary")
    print(f"{'='*70}")
    print(f"{'C_DECAP (pF)':<15} {'IBIAS (mA)':<15} {'Settling (ns)':<15} {'Status':<15}")
    print("-"*70)
    
    for cdecap, ibias, settling, status in results:
        c_str = f"{cdecap*1e12:.1f}"
        i_str = f"{ibias*1e3:.1f}"
        if settling == float('inf'):
            s_str = "N/A"
        else:
            s_str = f"{settling:.3f}"
        print(f"{c_str:<15} {i_str:<15} {s_str:<15} {status:<15}")
    
    # Find best combination
    valid_results = [(c, i, s, st) for c, i, s, st in results if s is not None and s != float('inf')]
    if valid_results:
        best = min(valid_results, key=lambda x: x[2])
        print(f"\n{'='*70}")
        print("Best Combination:")
        print(f"  C_DECAP: {best[0]*1e12:.1f} pF")
        print(f"  IBIAS: {best[1]*1e3:.1f} mA")
        print(f"  Settling time: {best[2]:.3f} ns")
        print(f"{'='*70}")

if __name__ == "__main__":
    main()
