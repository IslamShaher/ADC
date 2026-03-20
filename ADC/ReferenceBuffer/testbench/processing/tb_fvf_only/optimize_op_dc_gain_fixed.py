#!/usr/bin/env python3
"""
Optimize FVF circuit - FIXED VERSION
Extracts metrics directly from run_fvf_simulation.py output
"""

import subprocess
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"

# Key optimization options
OPTIONS = [
    {"name": "Baseline", "l": "0.9u", "w": "180u", "ib": "200u"},
    {"name": "L2.0u", "l": "2.0u", "w": "180u", "ib": "200u"},
    {"name": "L3.0u", "l": "3.0u", "w": "180u", "ib": "200u"},
    {"name": "IB300u", "l": "0.9u", "w": "180u", "ib": "300u"},
    {"name": "IB400u", "l": "0.9u", "w": "180u", "ib": "400u"},
    {"name": "L2.0u_IB300u", "l": "2.0u", "w": "180u", "ib": "300u"},
    {"name": "L3.0u_IB300u", "l": "3.0u", "w": "180u", "ib": "300u"},
]

def update_params(l, w, ib):
    """Update parameters"""
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        content = f.read()
    content = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', content)
    content = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', content)
    content = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', content)
    with open(FVF_CIR, 'w') as f:
        f.write(content)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        content = f.read()
    content = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', content)
    content = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', content)
    content = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', content)
    with open(TB_SCS, 'w') as f:
        f.write(content)

def extract_metrics(output):
    """Extract metrics from output"""
    metrics = {}
    lines = output.split('\n')
    
    # Find M2 section
    for i, line in enumerate(lines):
        if "M2 (PMOS Source Follower):" in line:
            # Parse next 20 lines
            for j in range(i+1, min(i+25, len(lines))):
                l = lines[j]
                
                # gm/gds
                if "gm/gds" in l and "=" in l:
                    m = re.search(r'gm/gds\s*=\s*([\d.]+)', l)
                    if m:
                        metrics['M2_gm_gds'] = float(m.group(1))
                        metrics['M2_ok'] = metrics['M2_gm_gds'] > 10
                
                # Margin
                if "Margin" in l and "=" in l:
                    m = re.search(r'Margin\s*=\s*([-\d.]+)', l)
                    if m:
                        metrics['M2_margin'] = float(m.group(1))
                        metrics['M2_sat'] = metrics['M2_margin'] > 0
                
                # VDS
                if "VDS" in l and "=" in l and "VDSAT" not in l and "Margin" not in l:
                    m = re.search(r'VDS\s*=\s*([-\d.]+)', l)
                    if m:
                        metrics['M2_VDS'] = float(m.group(1))
                
                # gds
                if "gds" in l and "=" in l and "μS" in l and "gm/gds" not in l:
                    m = re.search(r'gds\s*=\s*([\d.]+)', l)
                    if m:
                        metrics['M2_gds'] = float(m.group(1))
                
                # Stop at M3
                if "M3" in l and "PMOS" in l:
                    break
    
    # DC gain
    for line in lines:
        if "Gain" in line and "=" in line and "V/V" in line:
            m = re.search(r'Gain\s*=\s*([\d.]+)', line)
            if m:
                metrics['DC_gain'] = float(m.group(1))
                break
    
    return metrics if metrics else None

def clear_results():
    """Clear results directory - but keep base directory"""
    results_dir = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only"
    if results_dir.exists():
        import shutil
        # Remove contents but keep directory
        for item in results_dir.iterdir():
            if item.is_dir():
                shutil.rmtree(item)
            else:
                try:
                    item.unlink()
                except:
                    pass
    else:
        results_dir.mkdir(parents=True, exist_ok=True)

def main():
    print("="*70)
    print("FVF Optimization - Fixed Version")
    print("="*70)
    print(f"\nTesting {len(OPTIONS)} key options...")
    print("Each test will clear old results and run fresh simulation\n")
    
    results = []
    results_dir = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"
    analyze_script = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
    
    for i, opt in enumerate(OPTIONS, 1):
        print(f"[{i}/{len(OPTIONS)}] {opt['name']}")
        print(f"  l={opt['l']}, w={opt['w']}, ib={opt['ib']}")
        
        # Update parameters FIRST (before clearing)
        update_params(opt['l'], opt['w'], opt['ib'])
        print("  ✓ Parameters updated")
        
        # Clear old results AFTER parameter update
        clear_results()
        print("  ✓ Results cleared")
        
        # Run simulation
        print("  Running simulation...")
        result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                              capture_output=True, text=True, cwd=BASE_DIR, timeout=600)
        
        if result.returncode != 0:
            print("  ❌ Simulation failed")
            continue
        
        print("  ✓ Simulation completed")
        
        # Wait for results to be copied and analyze
        import time
        metrics = None
        
        # Wait longer for file copy from VM - check multiple locations
        print("  Waiting for results to be copied...")
        possible_dirs = [
            results_dir,
            BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw",
        ]
        
        for attempt in range(30):  # Try up to 30 times (60 seconds total)
            time.sleep(2)
            
            for check_dir in possible_dirs:
                if check_dir.exists() and (check_dir / "dc.dc").exists():
                    # Check if file is readable and has content
                    try:
                        dc_file = check_dir / "dc.dc"
                        file_size = dc_file.stat().st_size
                        if file_size > 100:  # File should have content
                            print(f"  Found results at {check_dir.name} (size: {file_size} bytes, attempt {attempt+1})...")
                            result_analyze = subprocess.run([sys.executable, str(analyze_script), str(check_dir)],
                                                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
                            if result_analyze.returncode == 0:
                                metrics = extract_metrics(result_analyze.stdout)
                                if metrics and metrics.get('M2_gm_gds'):
                                    print(f"  ✓ Metrics extracted successfully")
                                    break
                    except Exception as e:
                        continue
            
            if metrics:
                break
        
        # Debug: list what actually exists
        if not metrics:
            print("  Debug: Checking what exists...")
            results_base = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only"
            if results_base.exists():
                items = list(results_base.iterdir())
                if items:
                    for item in items:
                        print(f"    Found: {item.name} ({'dir' if item.is_dir() else 'file'})")
                        if item.is_dir():
                            subitems = list(item.iterdir())
                            for subitem in subitems[:5]:  # Show first 5
                                print(f"      {subitem.name}")
                else:
                    print("    Directory is empty")
            else:
                print("    Results base does not exist")
        
        # If still not found, try from simulation output
        if not metrics:
            print("  Trying simulation output...")
            metrics = extract_metrics(result.stdout + result.stderr)
        
        if metrics:
            result_data = {**opt, **metrics}
            results.append(result_data)
            
            if metrics.get('M2_gm_gds'):
                status = "✅" if metrics.get('M2_ok') else "❌"
                print(f"  M2 gm/gds: {metrics['M2_gm_gds']:.2f} {status}")
            if metrics.get('M2_margin'):
                sat = "✅" if metrics.get('M2_sat') else "❌"
                print(f"  M2 margin: {metrics['M2_margin']:.4f} V {sat}")
            if metrics.get('M2_VDS'):
                print(f"  M2 VDS: {metrics['M2_VDS']:.4f} V")
            if metrics.get('DC_gain'):
                print(f"  DC gain: {metrics['DC_gain']:.4f} V/V")
        else:
            print("  ❌ Could not extract metrics")
    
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
        
        # Check if values differ
        values = [r['M2_gm_gds'] for r in successful]
        if len(set([round(v, 2) for v in values])) > 1:
            print(f"✓ Values vary: {min(values):.2f} to {max(values):.2f}")
        else:
            print(f"⚠ All values similar: {values[0]:.2f}")
    else:
        print("\n❌ No successful results")

if __name__ == "__main__":
    main()
