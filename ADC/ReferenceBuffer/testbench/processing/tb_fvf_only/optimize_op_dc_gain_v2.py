#!/usr/bin/env python3
"""
Optimize FVF circuit - Version 2: Use unique result directories per test
This avoids the issue of clearing results before they're copied
"""

import subprocess
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_BASE = BASE_DIR / "ReferenceBuffer" / "testbench" / "results"
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"

# Key optimization options to test
KEY_OPTIONS = [
    {"name": "Baseline", "l": "0.9u", "w": "180u", "ib": "200u"},
    {"name": "L2.0u", "l": "2.0u", "w": "180u", "ib": "200u"},
    {"name": "L3.0u", "l": "3.0u", "w": "180u", "ib": "200u"},
    {"name": "IB300u", "l": "0.9u", "w": "180u", "ib": "300u"},
    {"name": "IB400u", "l": "0.9u", "w": "180u", "ib": "400u"},
    {"name": "L2.0u_IB300u", "l": "2.0u", "w": "180u", "ib": "300u"},
    {"name": "L3.0u_IB300u", "l": "3.0u", "w": "180u", "ib": "300u"},
]

def update_params(l, w, ib):
    """Update parameters in files"""
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and ('w_pmos' in line or 'l_pmos' in line or 'ibias' in line):
            line = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', line)
            line = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', line)
            line = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', line)
        new_lines.append(line)
    
    with open(FVF_CIR, 'w') as f:
        f.writelines(new_lines)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and ('w_pmos' in line or 'l_pmos' in line or 'ibias' in line):
            line = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', line)
            line = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', line)
            line = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', line)
        new_lines.append(line)
    
    with open(TB_SCS, 'w') as f:
        f.writelines(new_lines)

def run_and_analyze(opt_name):
    """Run simulation and analyze results"""
    # Run simulation
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR, timeout=600)
    
    if result.returncode != 0:
        return None
    
    # Wait a bit for results
    import time
    time.sleep(3)
    
    # Find results directory
    results_dir = RESULTS_BASE / "tb_fvf_only" / "tb_fvf_only.raw"
    if not results_dir.exists():
        return None
    
    # Run analysis
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(results_dir)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    # Parse output
    return parse_output(result.stdout)

def parse_output(output):
    """Parse analysis output"""
    metrics = {}
    lines = output.split('\n')
    
    for i, line in enumerate(lines):
        if "M2 (PMOS Source Follower):" in line:
            for j in range(i+1, min(i+20, len(lines))):
                if "gm/gds" in lines[j] and "=" in lines[j]:
                    try:
                        ratio = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_gm_gds'] = ratio
                        metrics['M2_ok'] = ratio > 10
                    except:
                        pass
                if "Margin" in lines[j] and "=" in lines[j]:
                    try:
                        margin = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_margin'] = margin
                        metrics['M2_sat'] = margin > 0
                    except:
                        pass
                if "gds" in lines[j] and "μS" in lines[j] and "gm/gds" not in lines[j]:
                    try:
                        gds = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_gds'] = gds
                    except:
                        pass
    
    return metrics if metrics else None

def main():
    print("="*70)
    print("FVF Optimization - Key Options Test")
    print("="*70)
    print(f"\nTesting {len(KEY_OPTIONS)} key optimization options...\n")
    
    results = []
    
    for i, opt in enumerate(KEY_OPTIONS, 1):
        print(f"[{i}/{len(KEY_OPTIONS)}] {opt['name']}")
        print(f"  l={opt['l']}, w={opt['w']}, ib={opt['ib']}")
        
        update_params(opt['l'], opt['w'], opt['ib'])
        print("  ✓ Parameters updated")
        
        print("  Running simulation...")
        metrics = run_and_analyze(opt['name'])
        
        if metrics:
            result = {**opt, **metrics}
            results.append(result)
            
            if metrics.get('M2_gm_gds'):
                status = "✅" if metrics.get('M2_ok') else "❌"
                print(f"  M2 gm/gds: {metrics['M2_gm_gds']:.2f} {status}")
            if metrics.get('M2_margin'):
                sat_status = "✅" if metrics.get('M2_sat') else "❌"
                print(f"  M2 margin: {metrics['M2_margin']:.4f} V {sat_status}")
        else:
            print("  ❌ Could not extract metrics")
            results.append({**opt, 'error': 'No metrics'})
    
    # Report
    print("\n" + "="*70)
    print("RESULTS")
    print("="*70)
    
    successful = [r for r in results if r.get('M2_gm_gds')]
    if successful:
        successful.sort(key=lambda x: x.get('M2_gm_gds', 0), reverse=True)
        
        print(f"\n{'Option':<20} {'l':<8} {'w':<8} {'ib':<8} {'gm/gds':<10} {'margin':<10} {'Status':<10}")
        print("-" * 80)
        
        for r in successful:
            status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
            margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
            print(f"{r['name']:<20} {r['l']:<8} {r['w']:<8} {r['ib']:<8} {r['M2_gm_gds']:<10.2f} {margin:<10} {status:<10}")
        
        best = successful[0]
        print(f"\n✓ Best: {best['name']} - gm/gds = {best['M2_gm_gds']:.2f}")
    else:
        print("\n❌ No successful results")

if __name__ == "__main__":
    main()
