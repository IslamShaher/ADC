#!/usr/bin/env python3
"""
Check FVF block specifications and identify failures
Fix one spec at a time, starting with easiest
"""

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"
AC_ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_ac_gain.py"

# FVF Block Specifications (from design doc)
SPECS = {
    "DC_Gain": {"target": 0.95, "unit": "V/V", "tolerance": 0.05, "priority": 1},
    "AC_Gain_LF": {"target": 0.95, "unit": "V/V", "tolerance": 0.05, "priority": 1},
    "Bandwidth_3dB": {"target": 500e6, "unit": "Hz", "tolerance": 0.1, "priority": 2},  # > 500 MHz
    "M2_gm_gds": {"target": 10, "unit": "", "tolerance": 0.1, "priority": 2},
    "M2_Saturation": {"target": 0.0, "unit": "V", "tolerance": 0.0, "priority": 0},  # Margin > 0
    "M3_gm_gds": {"target": 10, "unit": "", "tolerance": 0.1, "priority": 3},
    "M3_Saturation": {"target": 0.0, "unit": "V", "tolerance": 0.0, "priority": 1},
    "Output_Impedance": {"target": 10, "unit": "Ohm", "tolerance": 0.1, "priority": 3},
}

def run_simulation():
    """Run simulation"""
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR, timeout=600)
    return result.returncode == 0

def extract_op_metrics():
    """Extract operating point metrics"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "dc.dc").exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    import re
    output = result.stdout
    metrics = {}
    
    # Parse M2 metrics
    for line in output.split('\n'):
        if "M2" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M2_gm_gds'] = float(m.group(1))
        
        if "M2" in line and "Margin" in line and "=" in line:
            m = re.search(r'Margin\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M2_Saturation'] = float(m.group(1))  # Margin value
        
        if "M3" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M3_gm_gds'] = float(m.group(1))
        
        if "M3" in line and "Margin" in line and "=" in line:
            m = re.search(r'Margin\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M3_Saturation'] = float(m.group(1))
        
        if "Gain" in line and "=" in line and "V/V" in line:
            m = re.search(r'Gain\s*=\s*([\d.]+)', line)
            if m:
                metrics['DC_Gain'] = float(m.group(1))
    
    return metrics if metrics else None

def extract_ac_metrics():
    """Extract AC metrics"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "ac.ac").exists():
        return None
    
    result = subprocess.run([sys.executable, str(AC_ANALYZE_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    import re
    output = result.stdout
    metrics = {}
    
    # Parse AC gain
    for line in output.split('\n'):
        if "Low-Frequency AC Gain" in line or "Gain (magnitude)" in line:
            m = re.search(r'Gain.*?=\s*([\d.]+)', line)
            if m:
                metrics['AC_Gain_LF'] = float(m.group(1))
        
        if "3dB" in line and "=" in line:
            m = re.search(r'=\s*([\d.e+-]+)', line)
            if m:
                try:
                    freq = float(m.group(1))
                    if freq < 1e9:  # Less than 1 GHz, likely in Hz
                        metrics['Bandwidth_3dB'] = freq
                except:
                    pass
    
    return metrics if metrics else None

def check_specs():
    """Check all specs and identify failures"""
    print("="*70)
    print("FVF Block Specification Check")
    print("="*70)
    
    # Run simulation if needed
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "dc.dc").exists():
        print("\nRunning simulation...")
        if not run_simulation():
            print("❌ Simulation failed")
            return None
        import time
        time.sleep(3)
    
    # Extract metrics
    print("\nExtracting metrics...")
    op_metrics = extract_op_metrics()
    ac_metrics = extract_ac_metrics()
    
    all_metrics = {}
    if op_metrics:
        all_metrics.update(op_metrics)
    if ac_metrics:
        all_metrics.update(ac_metrics)
    
    if not all_metrics:
        print("❌ Could not extract metrics")
        return None
    
    # Check specs
    print("\n" + "="*70)
    print("Specification Check Results")
    print("="*70)
    
    failures = []
    passes = []
    
    for spec_name, spec_info in SPECS.items():
        target = spec_info['target']
        unit = spec_info['unit']
        priority = spec_info['priority']
        
        if spec_name not in all_metrics:
            print(f"⚠️  {spec_name}: Not measured")
            continue
        
        value = all_metrics[spec_name]
        
        # Check if spec passes
        if spec_name.endswith("_Saturation"):
            # For saturation, margin must be > 0
            pass_check = value > target
            status = "✅ PASS" if pass_check else "❌ FAIL"
        elif spec_name == "Bandwidth_3dB":
            # Bandwidth must be >= target
            pass_check = value >= target
            status = "✅ PASS" if pass_check else "❌ FAIL"
        else:
            # For others, check if within tolerance
            tolerance = spec_info.get('tolerance', 0.1)
            lower = target * (1 - tolerance)
            upper = target * (1 + tolerance) if target > 0 else target * (1 + tolerance)
            pass_check = lower <= value <= upper
            status = "✅ PASS" if pass_check else "❌ FAIL"
        
        print(f"{spec_name:<20} Target: {target:>8} {unit:<8} Actual: {value:>8.4f} {unit:<8} {status}")
        
        if not pass_check:
            failures.append({
                'name': spec_name,
                'target': target,
                'actual': value,
                'unit': unit,
                'priority': priority
            })
        else:
            passes.append(spec_name)
    
    # Summary
    print("\n" + "="*70)
    print("Summary")
    print("="*70)
    print(f"✅ Passing: {len(passes)}/{len(SPECS)}")
    print(f"❌ Failing: {len(failures)}/{len(SPECS)}")
    
    if failures:
        # Sort by priority (lower = higher priority)
        failures.sort(key=lambda x: x['priority'])
        
        print("\n" + "="*70)
        print("FAILING SPECS (sorted by priority - easiest first)")
        print("="*70)
        
        for i, fail in enumerate(failures, 1):
            print(f"\n{i}. {fail['name']} (Priority: {fail['priority']})")
            print(f"   Target: {fail['target']} {fail['unit']}")
            print(f"   Actual: {fail['actual']:.4f} {fail['unit']}")
            print(f"   Gap: {fail['target'] - fail['actual']:.4f} {fail['unit']}")
        
        # Recommend easiest fix
        easiest = failures[0]
        print("\n" + "="*70)
        print(f"RECOMMENDED FIX: {easiest['name']}")
        print("="*70)
        print(f"This is the highest priority (easiest) failing spec.")
        print(f"Target: {easiest['target']} {easiest['unit']}")
        print(f"Current: {easiest['actual']:.4f} {easiest['unit']}")
        
        return easiest
    else:
        print("\n✅ All specs passing!")
        return None

if __name__ == "__main__":
    easiest_fail = check_specs()
    
    if easiest_fail:
        print(f"\nNext step: Fix {easiest_fail['name']}")
