#!/usr/bin/env python3
"""
Fixed optimization test - clears results and properly updates parameters
"""

import subprocess
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_BASE = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only"
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"

# Test a few key options to verify it works
TEST_OPTIONS = [
    {"name": "Baseline", "l": "0.9u", "w": "180u", "ib": "200u"},
    {"name": "LongChannel", "l": "2.0u", "w": "180u", "ib": "200u"},
    {"name": "HighCurrent", "l": "0.9u", "w": "180u", "ib": "400u"},
    {"name": "NarrowWidth", "l": "0.9u", "w": "100u", "ib": "200u"},
]

def update_params_robust(l, w, ib):
    """Update parameters using line-by-line replacement"""
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and ('w_pmos' in line or 'l_pmos' in line or 'ibias' in line):
            # Replace each parameter individually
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
    
    # Verify
    with open(FVF_CIR, 'r') as f:
        content = f.read()
        assert f'w_pmos={w}' in content, f"w_pmos not updated in fvf_only.cir!"
        assert f'l_pmos={l}' in content, f"l_pmos not updated in fvf_only.cir!"
        assert f'ibias={ib}' in content, f"ibias not updated in fvf_only.cir!"
    
    print(f"  ✓ Parameters updated: l={l}, w={w}, ib={ib}")

def clear_results():
    """Clear results directory"""
    if RESULTS_BASE.exists():
        shutil.rmtree(RESULTS_BASE)
        print("  ✓ Cleared old results")
    RESULTS_BASE.mkdir(parents=True, exist_ok=True)

def run_simulation():
    """Run simulation"""
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR)
    return result.returncode == 0

def extract_metrics():
    """Extract metrics from analysis"""
    raw_dir = RESULTS_BASE / "tb_fvf_only.raw"
    if not raw_dir.exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(raw_dir)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR)
    
    output = result.stdout
    metrics = {}
    
    # Parse M2 metrics
    lines = output.split('\n')
    for i, line in enumerate(lines):
        if "M2 (PMOS Source Follower):" in line:
            for j in range(i+1, min(i+15, len(lines))):
                if "gm/gds" in lines[j] and "=" in lines[j]:
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            ratio = float(parts[1].strip().split()[0])
                            metrics['M2_gm_gds'] = ratio
                            metrics['M2_ok'] = ratio > 10
                    except:
                        pass
                if "Margin" in lines[j] and "=" in lines[j]:
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            margin = float(parts[1].strip().split()[0])
                            metrics['M2_margin'] = margin
                            metrics['M2_sat'] = margin > 0
                    except:
                        pass
    
    return metrics

def main():
    print("="*70)
    print("FVF Optimization Test - FIXED VERSION")
    print("="*70)
    print("\nThis version:")
    print("  1. Clears results directory before each run")
    print("  2. Uses robust parameter updating")
    print("  3. Verifies parameters are updated")
    print("  4. Extracts fresh results for each test")
    print()
    
    results = []
    
    for i, opt in enumerate(TEST_OPTIONS, 1):
        print(f"\n[{i}/{len(TEST_OPTIONS)}] Testing {opt['name']}")
        print(f"  Parameters: l={opt['l']}, w={opt['w']}, ib={opt['ib']}")
        
        # Update parameters
        try:
            update_params_robust(opt['l'], opt['w'], opt['ib'])
        except AssertionError as e:
            print(f"  ❌ Parameter update failed: {e}")
            continue
        
        # Clear old results
        clear_results()
        
        # Run simulation
        print("  Running simulation...")
        if not run_simulation():
            print("  ❌ Simulation failed")
            results.append({**opt, 'success': False})
            continue
        
        # Extract metrics
        print("  Extracting metrics...")
        metrics = extract_metrics()
        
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
            results.append({**opt, 'success': False})
    
    # Report
    print("\n" + "="*70)
    print("RESULTS (with fixes applied)")
    print("="*70)
    
    successful = [r for r in results if r.get('M2_gm_gds')]
    if successful:
        print(f"\n{'Option':<20} {'l':<8} {'w':<8} {'ib':<8} {'gm/gds':<10} {'margin':<10} {'Status':<10}")
        print("-" * 70)
        
        for r in successful:
            status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
            margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
            print(f"{r['name']:<20} {r['l']:<8} {r['w']:<8} {r['ib']:<8} {r['M2_gm_gds']:<10.2f} {margin:<10} {status:<10}")
        
        # Check if values are different
        gm_gds_values = [r['M2_gm_gds'] for r in successful]
        if len(set(gm_gds_values)) == 1:
            print(f"\n⚠️  WARNING: All values are the same ({gm_gds_values[0]:.2f})")
            print("   This suggests parameters are not actually changing or there's a fundamental limit")
        else:
            print(f"\n✓ Values are different - parameters are working!")
            print(f"   Range: {min(gm_gds_values):.2f} to {max(gm_gds_values):.2f}")
    else:
        print("\nNo successful results")

if __name__ == "__main__":
    main()
