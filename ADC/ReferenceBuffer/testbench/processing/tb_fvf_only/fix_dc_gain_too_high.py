#!/usr/bin/env python3
"""
Fix DC Gain - Too High (1.71 V/V instead of ~1.0 V/V)
Goal: Reduce VOUT to be closer to VIN (unity-gain buffer)

Current Issue:
- VOUT = 1.2832 V (too high!)
- VIN = 0.75 V
- DC Gain = 1.71 V/V (should be ~1.0 V/V)

For unity-gain buffer: VOUT ≈ VIN
Current: VOUT >> VIN (wrong!)

Strategy: Adjust biasing to lower VOUT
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
    'l_pmos': '2.0u',
    'ibias': '201u'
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

def run_sim_and_get_dc_gain():
    """Run simulation and extract DC gain"""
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
    
    # Extract DC gain
    output = result_analyze.stdout
    metrics = {}
    
    for line in output.split('\n'):
        if "VIN" in line and "=" in line:
            m = re.search(r'VIN\s*=\s*([\d.]+)', line)
            if m:
                metrics['VIN'] = float(m.group(1))
        
        if "VOUT" in line and "=" in line:
            m = re.search(r'VOUT\s*=\s*([\d.]+)', line)
            if m:
                metrics['VOUT'] = float(m.group(1))
        
        if "Gain" in line and "=" in line and "V/V" in line:
            m = re.search(r'Gain\s*=\s*([\d.]+)', line)
            if m:
                metrics['DC_Gain'] = float(m.group(1))
    
    return metrics if metrics else None

def fix_dc_gain():
    """Fix DC gain by adjusting biasing to lower VOUT"""
    print("="*70)
    print("FIXING DC GAIN (EASIEST SPEC TO FIX)")
    print("="*70)
    print("\nGoal: Reduce DC gain from 1.71 V/V to ~1.0 V/V")
    print("Strategy: Lower VOUT to be closer to VIN")
    print("\nCurrent parameters:")
    print(f"  w_pmos = {CURRENT_PARAMS['w_pmos']}")
    print(f"  l_pmos = {CURRENT_PARAMS['l_pmos']}")
    print(f"  ibias = {CURRENT_PARAMS['ibias']}")
    
    # Strategy: For PMOS source follower, VOUT should be lower than VIN
    # Current: VOUT = 1.2832 V >> VIN = 0.75 V (wrong!)
    # Need to: Increase bias current to pull VOUT down
    
    test_configs = [
        # Increase bias current (pulls VOUT down)
        {"name": "Increase Ibias to 250u", "w": "150u", "l": "2.0u", "ib": "250u"},
        {"name": "Increase Ibias to 300u", "w": "150u", "l": "2.0u", "ib": "300u"},
        {"name": "Increase Ibias to 350u", "w": "150u", "l": "2.0u", "ib": "350u"},
        
        # Increase width (more current drive, lower VOUT)
        {"name": "W=180u, Ibias=250u", "w": "180u", "l": "2.0u", "ib": "250u"},
        {"name": "W=200u, Ibias=250u", "w": "200u", "l": "2.0u", "ib": "250u"},
    ]
    
    best_gain = 999
    best_config = None
    best_metrics = None
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n[{i}/{len(test_configs)}] Testing: {config['name']}")
        print(f"  w={config['w']}, l={config['l']}, ib={config['ib']}")
        
        update_params(config['w'], config['l'], config['ib'])
        metrics = run_sim_and_get_dc_gain()
        
        if metrics and metrics.get('DC_Gain'):
            vout = metrics.get('VOUT', 0)
            vin = metrics.get('VIN', 0)
            gain = metrics['DC_Gain']
            
            print(f"  VOUT: {vout:.4f} V")
            print(f"  VIN: {vin:.4f} V")
            print(f"  DC Gain: {gain:.4f} V/V")
            
            # Check if closer to target (1.0 V/V)
            if abs(gain - 1.0) < abs(best_gain - 1.0):
                best_gain = gain
                best_config = config
                best_metrics = metrics
                
                if 0.95 <= gain <= 1.05:
                    print(f"  ✅ PASS! (gain within target range)")
                    break
    
    # Apply best config
    if best_config and 0.95 <= best_gain <= 1.05:
        print("\n" + "="*70)
        print("✅ FOUND WORKING CONFIGURATION")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"  w_pmos = {best_config['w']}")
        print(f"  l_pmos = {best_config['l']}")
        print(f"  ibias = {best_config['ib']}")
        print(f"DC Gain: {best_gain:.4f} V/V ✅ (target: ~1.0 V/V)")
        print(f"VOUT: {best_metrics.get('VOUT', 0):.4f} V")
        print(f"VIN: {best_metrics.get('VIN', 0):.4f} V")
        
        # Apply to files
        update_params(best_config['w'], best_config['l'], best_config['ib'])
        print("\n✅ Parameters updated in circuit files")
        return True
    elif best_config:
        print("\n" + "="*70)
        print("⚠️  BEST CONFIG FOUND (but gain still not in range)")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"DC Gain: {best_gain:.4f} V/V (target: 0.95-1.05 V/V)")
        print(f"VOUT: {best_metrics.get('VOUT', 0):.4f} V")
        print(f"VIN: {best_metrics.get('VIN', 0):.4f} V")
        
        # Apply if significant improvement
        if abs(best_gain - 1.0) < abs(1.71 - 1.0):
            update_params(best_config['w'], best_config['l'], best_config['ib'])
            print("\n✅ Parameters updated (improvement made)")
            return True
        return False
    else:
        print("\n❌ Could not find working configuration")
        return False

if __name__ == "__main__":
    success = fix_dc_gain()
    if success:
        print("\n✅ DC gain improved! Next: Check other specs.")
    else:
        print("\n❌ Could not improve DC gain. May need topology review.")
