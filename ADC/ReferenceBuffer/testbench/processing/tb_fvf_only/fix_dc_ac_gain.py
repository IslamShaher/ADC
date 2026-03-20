#!/usr/bin/env python3
"""
Fix DC/AC Gain - EASIEST SPEC TO FIX NEXT
Goal: Improve gain from ~0.19 V/V to ~1.0 V/V

Root Cause: M3 is in triode (high gds, poor feedback)
Strategy: Fix M3 biasing to get it into saturation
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
    'ibias': '600u'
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

def run_sim_and_get_metrics():
    """Run simulation and extract metrics"""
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
    
    # Extract metrics
    output = result_analyze.stdout
    metrics = {}
    
    # M3 saturation
    m3_vds = None
    m3_vdsat = None
    for line in output.split('\n'):
        if "M3" in line and "VDS" in line and "=" in line and "VDSAT" not in line and "Margin" not in line:
            m = re.search(r'VDS\s*=\s*([-\d.]+)', line)
            if m:
                m3_vds = abs(float(m.group(1)))
        
        if "M3" in line and "VDSAT" in line and "=" in line:
            m = re.search(r'VDSAT\s*=\s*([-\d.]+)', line)
            if m:
                m3_vdsat = abs(float(m.group(1)))
        
        if "M3" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M3_gm_gds'] = float(m.group(1))
        
        if "Gain" in line and "=" in line and "V/V" in line:
            m = re.search(r'Gain\s*=\s*([\d.]+)', line)
            if m:
                metrics['DC_Gain'] = float(m.group(1))
    
    if m3_vds and m3_vdsat:
        metrics['M3_sat'] = m3_vds > m3_vdsat
        metrics['M3_margin'] = m3_vds - m3_vdsat
    
    return metrics if metrics else None

def fix_dc_ac_gain():
    """Fix DC/AC gain by fixing M3 biasing"""
    print("="*70)
    print("FIXING DC/AC GAIN (EASIEST SPEC TO FIX)")
    print("="*70)
    print("\nGoal: Improve gain from ~0.19 V/V to ~1.0 V/V")
    print("Strategy: Fix M3 biasing (currently in triode)")
    print("\nCurrent parameters:")
    print(f"  w_pmos = {CURRENT_PARAMS['w_pmos']}")
    print(f"  l_pmos = {CURRENT_PARAMS['l_pmos']}")
    print(f"  ibias = {CURRENT_PARAMS['ibias']}")
    
    # Strategy: For M3 (PMOS), we need |VDS| > |VDSAT|
    # M3: Source at VDD, Drain at VOUT
    # To increase |VDS|, we need to lower VOUT (increase bias current) or adjust device sizes
    
    # Current: M3 |VDS| = 0.1172 V < |VDSAT| = 0.4764 V
    # Need: Increase |VDS| by ~0.36 V
    
    test_configs = [
        # Try reducing M3 width (less current density, lower VDSAT)
        {"name": "Reduce W to 120u", "w": "120u", "l": "1.5u", "ib": "600u"},
        {"name": "Reduce W to 100u", "w": "100u", "l": "1.5u", "ib": "600u"},
        
        # Try increasing channel length (reduces VDSAT)
        {"name": "L=2.0u, W=150u", "w": "150u", "l": "2.0u", "ib": "600u"},
        {"name": "L=2.5u, W=150u", "w": "150u", "l": "2.5u", "ib": "600u"},
        
        # Try reducing bias current (lowers VOUT, increases M3 |VDS|)
        {"name": "Reduce Ibias to 500u", "w": "150u", "l": "1.5u", "ib": "500u"},
        {"name": "Reduce Ibias to 400u", "w": "150u", "l": "1.5u", "ib": "400u"},
        
        # Combined: Smaller W + longer L
        {"name": "W=120u, L=2.0u", "w": "120u", "l": "2.0u", "ib": "600u"},
    ]
    
    best_gain = 0
    best_config = None
    best_metrics = None
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n[{i}/{len(test_configs)}] Testing: {config['name']}")
        print(f"  w={config['w']}, l={config['l']}, ib={config['ib']}")
        
        update_params(config['w'], config['l'], config['ib'])
        metrics = run_sim_and_get_metrics()
        
        if metrics:
            m3_status = "✅ SAT" if metrics.get('M3_sat') else "❌ TRIODE"
            gain = metrics.get('DC_Gain', 0)
            m3_gm_gds = metrics.get('M3_gm_gds', 0)
            
            print(f"  M3 Saturation: {m3_status}")
            if metrics.get('M3_margin'):
                print(f"  M3 Margin: {metrics['M3_margin']:.4f} V")
            print(f"  M3 gm/gds: {m3_gm_gds:.2f}")
            print(f"  DC Gain: {gain:.4f} V/V")
            
            if gain > best_gain:
                best_gain = gain
                best_config = config
                best_metrics = metrics
        else:
            print("  ❌ Could not extract metrics")
    
    # Apply best config
    if best_config and best_gain > 0.5:  # At least 50% improvement
        print("\n" + "="*70)
        print("✅ FOUND IMPROVED CONFIGURATION")
        print("="*70)
        print(f"Best config: {best_config['name']}")
        print(f"  w_pmos = {best_config['w']}")
        print(f"  l_pmos = {best_config['l']}")
        print(f"  ibias = {best_config['ib']}")
        print(f"DC Gain: {best_gain:.4f} V/V (target: ~1.0 V/V)")
        if best_metrics.get('M3_sat'):
            print("M3: ✅ IN SATURATION")
        print(f"M3 gm/gds: {best_metrics.get('M3_gm_gds', 0):.2f}")
        
        # Apply to files
        update_params(best_config['w'], best_config['l'], best_config['ib'])
        print("\n✅ Parameters updated in circuit files")
        return True
    else:
        print("\n⚠️  Could not find configuration with gain > 0.5 V/V")
        return False

if __name__ == "__main__":
    success = fix_dc_ac_gain()
    if success:
        print("\n✅ DC/AC gain improved! Next: Verify and check other specs.")
    else:
        print("\n❌ Could not improve gain. May need topology review.")
