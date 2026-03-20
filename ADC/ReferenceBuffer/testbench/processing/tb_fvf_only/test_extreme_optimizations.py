#!/usr/bin/env python3
"""
Test extreme optimization options that might achieve gm/gds > 10
"""

import subprocess
import sys
from pathlib import Path
import re

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"

# Extreme optimization options
EXTREME_OPTIONS = [
    {"name": "Extreme1_l3u", "l": "3.0u", "w": "180u", "ib": "200u"},
    {"name": "Extreme2_l2u_w120u", "l": "2.0u", "w": "120u", "ib": "200u"},
    {"name": "Extreme3_l2.5u_w150u", "l": "2.5u", "w": "150u", "ib": "200u"},
    {"name": "Extreme4_l1.5u_w100u", "l": "1.5u", "w": "100u", "ib": "200u"},
    {"name": "Extreme5_l2u_ib150u", "l": "2.0u", "w": "180u", "ib": "150u"},
    {"name": "Extreme6_l3u_w120u_ib150u", "l": "3.0u", "w": "120u", "ib": "150u"},
]

def update_files(l, w, ib):
    """Update circuit and testbench files"""
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        content = f.read()
    
    # Replace parameters line
    content = re.sub(r'parameters w_pmos=[\d.]+u l_pmos=[\d.]+u ibias=[\d.]+u', 
                     f'parameters w_pmos={w} l_pmos={l} ibias={ib}',
                     content)
    
    with open(FVF_CIR, 'w') as f:
        f.write(content)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        content = f.read()
    
    content = re.sub(r'parameters w_pmos=[\d.]+u l_pmos=[\d.]+u ibias=[\d.]+u',
                     f'parameters w_pmos={w} l_pmos={l} ibias={ib}',
                     content)
    
    with open(TB_SCS, 'w') as f:
        f.write(content)

def run_simulation():
    """Run simulation"""
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR)
    return result.returncode == 0

def extract_metrics():
    """Extract metrics from analysis"""
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR)
    
    output = result.stdout
    metrics = {}
    
    # Parse M2 metrics more carefully
    lines = output.split('\n')
    for i, line in enumerate(lines):
        if "M2 (PMOS Source Follower):" in line:
            # Look ahead for metrics
            for j in range(i+1, min(i+15, len(lines))):
                if "VDS" in lines[j] and "=" in lines[j]:
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            vds = float(parts[1].strip().split()[0])
                            metrics['M2_VDS'] = vds
                    except:
                        pass
                if "VDSAT" in lines[j] and "=" in lines[j]:
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            vdsat = float(parts[1].strip().split()[0])
                            metrics['M2_VDSAT'] = vdsat
                    except:
                        pass
                if "Margin" in lines[j]:
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            margin_str = parts[1].strip().split()[0]
                            margin = float(margin_str)
                            metrics['M2_margin'] = margin
                            metrics['M2_sat'] = margin > 0
                    except:
                        pass
                if "gm/gds" in lines[j] and "M2" in str(lines[max(0,i-2):i+2]):
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            ratio = float(parts[1].strip().split()[0])
                            metrics['M2_gm_gds'] = ratio
                            metrics['M2_ok'] = ratio > 10
                    except:
                        pass
                if "gds" in lines[j] and "μS" in lines[j] and "M2" in str(lines[max(0,i-2):i+2]):
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            gds = float(parts[1].strip().split()[0])
                            metrics['M2_gds'] = gds
                    except:
                        pass
    
    return metrics

def main():
    print("="*70)
    print("Testing Extreme Optimization Options")
    print("="*70)
    
    results = []
    
    for i, opt in enumerate(EXTREME_OPTIONS, 1):
        print(f"\n[{i}/{len(EXTREME_OPTIONS)}] {opt['name']}")
        print(f"  l={opt['l']}, w={opt['w']}, ib={opt['ib']}")
        
        update_files(opt['l'], opt['w'], opt['ib'])
        
        print("  Running simulation...")
        if run_simulation():
            print("  Extracting metrics...")
            metrics = extract_metrics()
            result = {**opt, **metrics}
            results.append(result)
            
            if metrics.get('M2_gm_gds'):
                status = "✅" if metrics.get('M2_ok') else "❌"
                print(f"  M2 gm/gds: {metrics['M2_gm_gds']:.2f} {status}")
                if metrics.get('M2_margin'):
                    sat_status = "✅" if metrics.get('M2_sat') else "❌"
                    print(f"  M2 margin: {metrics['M2_margin']:.4f} V {sat_status}")
        else:
            print("  ❌ Simulation failed")
            results.append({**opt, 'success': False})
    
    # Report
    print("\n" + "="*70)
    print("EXTREME OPTIMIZATION RESULTS")
    print("="*70)
    
    successful = [r for r in results if r.get('M2_gm_gds')]
    if successful:
        successful.sort(key=lambda x: x.get('M2_gm_gds', 0), reverse=True)
        
        print(f"\n{'Option':<25} {'l':<8} {'w':<8} {'ib':<8} {'gm/gds':<10} {'margin':<10} {'Status':<10}")
        print("-" * 70)
        
        for r in successful:
            status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
            margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
            print(f"{r['name']:<25} {r['l']:<8} {r['w']:<8} {r['ib']:<8} {r['M2_gm_gds']:<10.2f} {margin:<10} {status:<10}")
        
        best = successful[0]
        print(f"\nBest: {best['name']} - gm/gds = {best['M2_gm_gds']:.2f}")
    else:
        print("\nNo successful results")

if __name__ == "__main__":
    main()
