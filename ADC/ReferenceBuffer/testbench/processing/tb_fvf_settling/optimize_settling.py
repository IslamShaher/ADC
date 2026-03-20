#!/usr/bin/env python3
"""
Optimize FVF for settling time < 1 ns
Strategy: Increase ibias and width to reduce Rout
"""

import subprocess
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_settling.scs"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_settling.py"
RESULTS_DIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_settling" / "tb_fvf_settling.raw"

# Get run script from parent
RUN_SCRIPT = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"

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

def run_simulation():
    """Run settling simulation"""
    # Need to modify run script to use settling testbench
    # For now, just copy and run manually
    print("    Running settling simulation...")
    # This would need a custom run script for settling testbench
    return True

def extract_settling_time():
    """Extract settling time from analysis"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "tran.tran").exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    output = result.stdout
    # Parse settling time
    for line in output.split('\n'):
        if "Settling time" in line and "ns" in line:
            m = re.search(r'(\d+\.\d+)\s*ns', line)
            if m:
                return float(m.group(1)) * 1e-9  # Convert to seconds
    
    return None

def optimize_settling():
    """Optimize for settling time < 1 ns"""
    print("="*70)
    print("OPTIMIZING FVF FOR SETTLING TIME < 1 ns")
    print("="*70)
    
    # Current parameters
    current_w = "200u"
    current_l = "2.0u"
    current_ib = "180u"
    
    print(f"\nCurrent parameters:")
    print(f"  w_pmos = {current_w}")
    print(f"  l_pmos = {current_l}")
    print(f"  ibias = {current_ib}")
    
    # Strategy: Increase ibias and width to reduce Rout
    # Keep length at 2.0u for good gm/gds
    
    test_configs = [
        # Increase ibias (reduces Rout)
        {"name": "Higher Ibias", "w": "200u", "l": "2.0u", "ib": "250u"},
        {"name": "Higher Ibias 2", "w": "200u", "l": "2.0u", "ib": "300u"},
        
        # Increase width (reduces Rout)
        {"name": "Wider Device", "w": "250u", "l": "2.0u", "ib": "250u"},
        {"name": "Wider Device 2", "w": "300u", "l": "2.0u", "ib": "250u"},
        
        # Combined: Higher ibias + wider
        {"name": "Combined 1", "w": "250u", "l": "2.0u", "ib": "300u"},
        {"name": "Combined 2", "w": "300u", "l": "2.0u", "ib": "350u"},
    ]
    
    print(f"\nTesting {len(test_configs)} configurations...")
    print("Note: This requires running simulations - manual step needed")
    
    best_settling = float('inf')
    best_config = None
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n[{i}/{len(test_configs)}] {config['name']}")
        print(f"  w={config['w']}, l={config['l']}, ib={config['ib']}")
        
        update_params(config['w'], config['l'], config['ib'])
        
        # Note: Actual simulation run would go here
        # For now, just show the strategy
        print(f"  → Would run simulation and check settling time")
    
    print("\n" + "="*70)
    print("OPTIMIZATION STRATEGY")
    print("="*70)
    print("To achieve < 1 ns settling:")
    print("1. Increase ibias: 180u → 250u-350u (reduces Rout)")
    print("2. Increase width: 200u → 250u-300u (reduces Rout)")
    print("3. Keep length: 2.0u (maintains good gm/gds)")
    print("4. Ensure local decoupling: 200pF (critical!)")
    print("\nExpected: Rout ≈ 2-5 Ω → τ ≈ 100-250 ps → settling ≈ 700 ps - 1.75 ns")

if __name__ == "__main__":
    optimize_settling()
