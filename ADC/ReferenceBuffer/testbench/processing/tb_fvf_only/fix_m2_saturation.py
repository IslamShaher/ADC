#!/usr/bin/env python3
"""
Fix M2 Saturation Issue - EASIEST SPEC TO FIX
Goal: Get M2 (PMOS source follower) into saturation (margin > 0)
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

# Current parameters (from files)
CURRENT_PARAMS = {
    'w_pmos': '180u',
    'l_pmos': '0.9u',
    'ibias': '400u'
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

def run_sim_and_get_m2_margin():
    """Run simulation and extract M2 margin"""
    # Run simulation
    print("    Running simulation...")
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR, timeout=600)
    
    if result.returncode != 0:
        print("    ❌ Simulation failed")
        return None
    
    # Wait for results - check multiple locations
    import time
    import os
    dc_file = None
    
    possible_locations = [
        RESULTS_DIR / "dc.dc",
        BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw" / "dc.dc",
    ]
    
    for attempt in range(30):
        time.sleep(2)
        for loc in possible_locations:
            if loc.exists():
                try:
                    # Check if file is readable and has content
                    size = loc.stat().st_size
                    if size > 100:
                        dc_file = loc
                        break
                except:
                    pass
        if dc_file:
            break
    
    if not dc_file:
        print("    ❌ Results file not found")
        return None
    
    # Analyze
    print(f"    Analyzing {dc_file.parent}...")
    result_analyze = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(dc_file.parent)],
                                  capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result_analyze.returncode != 0:
        print(f"    ❌ Analysis failed: {result_analyze.stderr[:200]}")
        return None
    
    # Extract M2 margin
    output = result_analyze.stdout
    margin = None
    for line in output.split('\n'):
        if "M2" in line and "Margin" in line and "=" in line:
            m = re.search(r'Margin\s*=\s*([-\d.]+)', line)
            if m:
                margin = float(m.group(1))
                break
    
    if margin is None:
        print("    ❌ Could not extract margin from output")
        # Debug: print relevant lines
        for line in output.split('\n'):
            if "M2" in line:
                print(f"      {line}")
    
    return margin

def fix_m2_saturation():
    """Fix M2 saturation by adjusting parameters"""
    print("="*70)
    print("FIXING M2 SATURATION (EASIEST SPEC)")
    print("="*70)
    print("\nGoal: Get M2 (PMOS source follower) into saturation (margin > 0)")
    print("Current parameters:")
    print(f"  w_pmos = {CURRENT_PARAMS['w_pmos']}")
    print(f"  l_pmos = {CURRENT_PARAMS['l_pmos']}")
    print(f"  ibias = {CURRENT_PARAMS['ibias']}")
    
    # Strategy: Increase bias current to increase VDS of M2
    # For PMOS source follower, VDS = VDD - VOUT
    # Increasing bias current will pull VOUT down, increasing |VDS|
    
    test_configs = [
        # Try increasing bias current (most direct way to increase VDS)
        {"name": "Increase Ibias to 500u", "w": "180u", "l": "0.9u", "ib": "500u"},
        {"name": "Increase Ibias to 600u", "w": "180u", "l": "0.9u", "ib": "600u"},
        {"name": "Increase Ibias to 800u", "w": "180u", "l": "0.9u", "ib": "800u"},
        
        # Try increasing channel length (reduces gds, helps saturation)
        {"name": "L=1.2u, Ibias=600u", "w": "180u", "l": "1.2u", "ib": "600u"},
        {"name": "L=1.5u, Ibias=600u", "w": "180u", "l": "1.5u", "ib": "600u"},
        
        # Try reducing width (less current density, better saturation)
        {"name": "W=150u, Ibias=600u", "w": "150u", "l": "0.9u", "ib": "600u"},
    ]
    
    best_margin = -999
    best_config = None
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n[{i}/{len(test_configs)}] Testing: {config['name']}")
        print(f"  w={config['w']}, l={config['l']}, ib={config['ib']}")
        
        update_params(config['w'], config['l'], config['ib'])
        margin = run_sim_and_get_m2_margin()
        
        if margin is not None:
            status = "✅ SAT" if margin > 0 else "❌ TRIODE"
            print(f"  M2 Margin: {margin:.4f} V {status}")
            
            if margin > best_margin:
                best_margin = margin
                best_config = config
        else:
            print("  ❌ Could not extract margin")
    
    # Apply best config
    if best_config and best_margin > 0:
        print("\n" + "="*70)
        print("✅ FOUND WORKING CONFIGURATION")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"  w_pmos = {best_config['w']}")
        print(f"  l_pmos = {best_config['l']}")
        print(f"  ibias = {best_config['ib']}")
        print(f"M2 Margin: {best_margin:.4f} V (✅ IN SATURATION)")
        
        # Apply to files
        update_params(best_config['w'], best_config['l'], best_config['ib'])
        print("\n✅ Parameters updated in circuit files")
        return True
    elif best_config:
        print("\n" + "="*70)
        print("⚠️  BEST CONFIG FOUND (but still in triode)")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"M2 Margin: {best_margin:.4f} V (still negative)")
        print("\nTrying more aggressive fixes...")
        
        # Try even more aggressive
        aggressive_configs = [
            {"name": "Very high Ibias=1000u", "w": "180u", "l": "0.9u", "ib": "1000u"},
            {"name": "Long L=2.0u, Ibias=800u", "w": "180u", "l": "2.0u", "ib": "800u"},
            {"name": "Small W=120u, Ibias=800u", "w": "120u", "l": "0.9u", "ib": "800u"},
        ]
        
        for config in aggressive_configs:
            print(f"\nTesting: {config['name']}")
            update_params(config['w'], config['l'], config['ib'])
            margin = run_sim_and_get_m2_margin()
            
            if margin is not None:
                status = "✅ SAT" if margin > 0 else "❌ TRIODE"
                print(f"  M2 Margin: {margin:.4f} V {status}")
                
                if margin > 0:
                    print(f"\n✅ FOUND WORKING CONFIG: {config['name']}")
                    return True
        
        return False
    else:
        print("\n❌ Could not find working configuration")
        return False

if __name__ == "__main__":
    success = fix_m2_saturation()
    if success:
        print("\n✅ M2 saturation fixed! Next: Check other specs.")
    else:
        print("\n❌ Could not fix M2 saturation. May need topology change.")
