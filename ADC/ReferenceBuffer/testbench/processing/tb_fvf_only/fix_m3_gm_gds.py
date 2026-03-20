#!/usr/bin/env python3
"""
Fix M3 gm/gds - EASIEST SPEC TO FIX NEXT
Goal: Improve M3 gm/gds from 8.08 to > 10

Current Status:
- M3 is in saturation (margin = 0.0014 V) ✅
- M3 gm/gds = 8.08 (target > 10)
- M3 gds = 260.57 μS

Strategy: Increase channel length slightly to reduce gds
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
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"

# Current parameters
CURRENT_PARAMS = {
    'w_pmos': '150u',
    'l_pmos': '1.5u',
    'ibias': '280u'
}

def update_params(w, l, ib):
    """Update circuit parameters"""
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

def run_sim_and_get_m3_gm_gds():
    """Run simulation and extract M3 gm/gds"""
    print("    Running simulation...")
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR, timeout=600)
    
    if result.returncode != 0:
        return None
    
    # Wait for results
    import time
    for attempt in range(20):
        time.sleep(2)
        if RESULTS_DIR.exists() and (RESULTS_DIR / "dc.dc").exists():
            break
    
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "dc.dc").exists():
        return None
    
    # Analyze
    result_analyze = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
                                  capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result_analyze.returncode != 0:
        return None
    
    # Extract M3 metrics
    output = result_analyze.stdout
    metrics = {}
    
    for line in output.split('\n'):
        if "M3" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M3_gm_gds'] = float(m.group(1))
        
        if "M3" in line and "Margin" in line and "=" in line:
            m = re.search(r'Margin\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M3_margin'] = float(m.group(1))
                metrics['M3_sat'] = metrics['M3_margin'] > 0
        
        if "M3" in line and "gds" in line and "=" in line and "gm/gds" not in line:
            m = re.search(r'gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M3_gds'] = float(m.group(1))
    
    return metrics if metrics else None

def fix_m3_gm_gds():
    """Fix M3 gm/gds by increasing channel length"""
    print("="*70)
    print("FIXING M3 gm/gds (EASIEST SPEC TO FIX)")
    print("="*70)
    print("\nGoal: Improve M3 gm/gds from 8.08 to > 10")
    print("Strategy: Increase channel length to reduce gds")
    print("\nCurrent parameters:")
    print(f"  w_pmos = {CURRENT_PARAMS['w_pmos']}")
    print(f"  l_pmos = {CURRENT_PARAMS['l_pmos']}")
    print(f"  ibias = {CURRENT_PARAMS['ibias']}")
    
    # Strategy: Increase channel length reduces gds (channel length modulation)
    # This should improve gm/gds ratio
    
    test_configs = [
        # Increase channel length (reduces gds)
        {"name": "L=1.8u", "w": "150u", "l": "1.8u", "ib": "280u"},
        {"name": "L=2.0u", "w": "150u", "l": "2.0u", "ib": "280u"},
        {"name": "L=2.2u", "w": "150u", "l": "2.2u", "ib": "280u"},
        
        # Slightly reduce bias to increase M3 VDS margin
        {"name": "L=2.0u, Ibias=270u", "w": "150u", "l": "2.0u", "ib": "270u"},
    ]
    
    best_gm_gds = 0
    best_config = None
    best_metrics = None
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n[{i}/{len(test_configs)}] Testing: {config['name']}")
        print(f"  w={config['w']}, l={config['l']}, ib={config['ib']}")
        
        update_params(config['w'], config['l'], config['ib'])
        metrics = run_sim_and_get_m3_gm_gds()
        
        if metrics and metrics.get('M3_gm_gds'):
            m3_status = "✅ SAT" if metrics.get('M3_sat') else "❌ TRIODE"
            gm_gds = metrics['M3_gm_gds']
            gds = metrics.get('M3_gds', 0)
            margin = metrics.get('M3_margin', 0)
            
            print(f"  M3 Saturation: {m3_status} (margin: {margin:.4f} V)")
            print(f"  M3 gm/gds: {gm_gds:.2f}")
            print(f"  M3 gds: {gds:.2f} μS")
            
            # Check if passes and M3 still in saturation
            if gm_gds > 10 and metrics.get('M3_sat'):
                print(f"  ✅ PASS! (gm/gds > 10 and in saturation)")
                best_gm_gds = gm_gds
                best_config = config
                best_metrics = metrics
                break
            elif gm_gds > best_gm_gds and metrics.get('M3_sat'):
                best_gm_gds = gm_gds
                best_config = config
                best_metrics = metrics
        else:
            print("  ❌ Could not extract metrics")
    
    # Apply best config
    if best_config and best_gm_gds > 10:
        print("\n" + "="*70)
        print("✅ FOUND WORKING CONFIGURATION")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"  w_pmos = {best_config['w']}")
        print(f"  l_pmos = {best_config['l']}")
        print(f"  ibias = {best_config['ib']}")
        print(f"M3 gm/gds: {best_gm_gds:.2f} ✅ (> 10)")
        print(f"M3 Margin: {best_metrics.get('M3_margin', 0):.4f} V ✅ (in saturation)")
        
        # Apply to files
        update_params(best_config['w'], best_config['l'], best_config['ib'])
        print("\n✅ Parameters updated in circuit files")
        return True
    elif best_config:
        print("\n" + "="*70)
        print("⚠️  BEST CONFIG FOUND (but gm/gds still < 10)")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"M3 gm/gds: {best_gm_gds:.2f} (target: > 10)")
        print(f"M3 Margin: {best_metrics.get('M3_margin', 0):.4f} V")
        
        # Apply anyway if it's an improvement
        if best_gm_gds > 8.08:
            update_params(best_config['w'], best_config['l'], best_config['ib'])
            print("\n✅ Parameters updated (improvement made)")
            return True
        return False
    else:
        print("\n❌ Could not find working configuration")
        return False

if __name__ == "__main__":
    success = fix_m3_gm_gds()
    if success:
        print("\n✅ M3 gm/gds improved! Next: Check other specs.")
    else:
        print("\n❌ Could not improve M3 gm/gds. May need different approach.")
