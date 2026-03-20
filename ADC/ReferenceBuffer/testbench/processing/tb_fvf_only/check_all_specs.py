#!/usr/bin/env python3
"""
Comprehensive spec check for FVF block
Identify all failing specs and prioritize fixes
"""

import subprocess
import sys
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
AC_ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_ac_gain.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"

# FVF Block Specifications (from design doc)
SPECS = {
    "M2_Saturation": {
        "target": 0.0,  # Margin > 0 (for PMOS: |VDS| > |VDSAT|)
        "unit": "V",
        "priority": 0,  # Highest priority (easiest)
        "check": "abs_vds_vs_vdsat"
    },
    "M2_gm_gds": {
        "target": 10,
        "unit": "",
        "priority": 1,
        "check": "greater_than"
    },
    "DC_Gain": {
        "target": 0.95,  # ~1.0 V/V
        "unit": "V/V",
        "tolerance": 0.05,
        "priority": 2,
        "check": "within_range"
    },
    "AC_Gain_LF": {
        "target": 0.95,  # ~1.0 V/V at low frequency
        "unit": "V/V",
        "tolerance": 0.05,
        "priority": 2,
        "check": "within_range"
    },
    "Bandwidth_3dB": {
        "target": 500e6,  # > 500 MHz
        "unit": "Hz",
        "priority": 3,
        "check": "greater_than"
    },
    "M3_Saturation": {
        "target": 0.0,  # Margin > 0
        "unit": "V",
        "priority": 4,
        "check": "abs_vds_vs_vdsat"
    },
    "M3_gm_gds": {
        "target": 10,
        "unit": "",
        "priority": 5,
        "check": "greater_than"
    },
}

def extract_op_metrics():
    """Extract operating point metrics"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "dc.dc").exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    output = result.stdout
    metrics = {}
    
    # Parse M2 metrics
    for line in output.split('\n'):
        if "M2" in line and "VDS" in line and "=" in line and "VDSAT" not in line and "Margin" not in line:
            m = re.search(r'VDS\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M2_VDS'] = float(m.group(1))
        
        if "M2" in line and "VDSAT" in line and "=" in line:
            m = re.search(r'VDSAT\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M2_VDSAT'] = float(m.group(1))
        
        if "M2" in line and "Margin" in line and "=" in line:
            m = re.search(r'Margin\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M2_Margin'] = float(m.group(1))
        
        if "M2" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M2_gm_gds'] = float(m.group(1))
        
        if "M3" in line and "VDS" in line and "=" in line and "VDSAT" not in line and "Margin" not in line:
            m = re.search(r'VDS\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M3_VDS'] = float(m.group(1))
        
        if "M3" in line and "VDSAT" in line and "=" in line:
            m = re.search(r'VDSAT\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M3_VDSAT'] = float(m.group(1))
        
        if "M3" in line and "Margin" in line and "=" in line:
            m = re.search(r'Margin\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M3_Margin'] = float(m.group(1))
        
        if "M3" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M3_gm_gds'] = float(m.group(1))
        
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
    
    output = result.stdout
    metrics = {}
    
    for line in output.split('\n'):
        if "Gain (magnitude)" in line or "Low-Frequency AC Gain" in line:
            m = re.search(r'Gain.*?=\s*([\d.]+)', line)
            if m:
                metrics['AC_Gain_LF'] = float(m.group(1))
        
        if "3dB" in line or "f_3dB" in line:
            m = re.search(r'=\s*([\d.e+-]+)', line)
            if m:
                try:
                    freq = float(m.group(1))
                    if freq < 1e9:  # Less than 1 GHz
                        metrics['Bandwidth_3dB'] = freq
                except:
                    pass
    
    return metrics if metrics else None

def check_spec(spec_name, spec_info, value):
    """Check if a spec passes"""
    check_type = spec_info.get('check', 'greater_than')
    
    if check_type == "abs_vds_vs_vdsat":
        # For saturation: |VDS| > |VDSAT|
        if spec_name == "M2_Saturation":
            vds = abs(value.get('M2_VDS', 0))
            vdsat = abs(value.get('M2_VDSAT', 0))
            return vds > vdsat, vds - vdsat
        elif spec_name == "M3_Saturation":
            vds = abs(value.get('M3_VDS', 0))
            vdsat = abs(value.get('M3_VDSAT', 0))
            return vds > vdsat, vds - vdsat
    
    elif check_type == "greater_than":
        target = spec_info['target']
        actual = value.get(spec_name.replace('_', '_'), 0)
        return actual >= target, actual - target
    
    elif check_type == "within_range":
        target = spec_info['target']
        tolerance = spec_info.get('tolerance', 0.1)
        actual = value.get(spec_name.replace('_', '_'), 0)
        lower = target * (1 - tolerance)
        upper = target * (1 + tolerance)
        return lower <= actual <= upper, actual - target
    
    return False, 0

def check_all_specs():
    """Check all specs and identify failures"""
    print("="*70)
    print("FVF BLOCK - COMPREHENSIVE SPECIFICATION CHECK")
    print("="*70)
    
    # Extract metrics
    print("\nExtracting metrics...")
    op_metrics = extract_op_metrics()
    ac_metrics = extract_ac_metrics()
    
    if not op_metrics:
        print("❌ Could not extract operating point metrics")
        return None
    
    all_metrics = op_metrics.copy()
    if ac_metrics:
        all_metrics.update(ac_metrics)
    
    # Check each spec
    print("\n" + "="*70)
    print("SPECIFICATION CHECK RESULTS")
    print("="*70)
    
    failures = []
    passes = []
    
    for spec_name, spec_info in sorted(SPECS.items(), key=lambda x: x[1]['priority']):
        target = spec_info['target']
        unit = spec_info['unit']
        priority = spec_info['priority']
        
        # Get actual value
        if spec_name == "M2_Saturation":
            actual_value = all_metrics
        elif spec_name == "M3_Saturation":
            actual_value = all_metrics
        else:
            # Map spec name to metric name
            metric_name = spec_name.replace('_', '_')
            if metric_name not in all_metrics:
                print(f"⚠️  {spec_name:<25} Not measured")
                continue
            actual_value = {spec_name: all_metrics[metric_name]}
        
        # Check spec
        passes_check, gap = check_spec(spec_name, spec_info, actual_value if isinstance(actual_value, dict) else {spec_name: actual_value})
        
        # Format display value
        if spec_name == "M2_Saturation":
            vds = abs(all_metrics.get('M2_VDS', 0))
            vdsat = abs(all_metrics.get('M2_VDSAT', 0))
            display_value = f"{vds:.4f} > {vdsat:.4f}"
            status = "✅ PASS" if passes_check else "❌ FAIL"
        elif spec_name == "M3_Saturation":
            vds = abs(all_metrics.get('M3_VDS', 0))
            vdsat = abs(all_metrics.get('M3_VDSAT', 0))
            display_value = f"{vds:.4f} > {vdsat:.4f}"
            status = "✅ PASS" if passes_check else "❌ FAIL"
        else:
            display_value = f"{all_metrics.get(metric_name, 0):.4f}"
            status = "✅ PASS" if passes_check else "❌ FAIL"
        
        print(f"{spec_name:<25} Target: {str(target):<12} {unit:<8} Actual: {display_value:<15} {status}")
        
        if not passes_check:
            failures.append({
                'name': spec_name,
                'target': target,
                'actual': all_metrics.get(metric_name, 0) if spec_name not in ["M2_Saturation", "M3_Saturation"] else display_value,
                'unit': unit,
                'priority': priority,
                'gap': gap
            })
        else:
            passes.append(spec_name)
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(f"✅ Passing: {len(passes)}/{len(SPECS)}")
    print(f"❌ Failing: {len(failures)}/{len(SPECS)}")
    
    if failures:
        failures.sort(key=lambda x: x['priority'])
        
        print("\n" + "="*70)
        print("FAILING SPECS (sorted by priority - easiest first)")
        print("="*70)
        
        for i, fail in enumerate(failures, 1):
            print(f"\n{i}. {fail['name']} (Priority: {fail['priority']})")
            print(f"   Target: {fail['target']} {fail['unit']}")
            print(f"   Actual: {fail['actual']}")
            print(f"   Gap: {fail['gap']:.4f} {fail['unit']}")
        
        easiest = failures[0]
        print("\n" + "="*70)
        print(f"🎯 NEXT FIX: {easiest['name']}")
        print("="*70)
        print(f"This is the highest priority (easiest) failing spec.")
        print(f"Target: {easiest['target']} {easiest['unit']}")
        print(f"Current: {easiest['actual']}")
        print(f"Gap: {easiest['gap']:.4f} {easiest['unit']}")
        
        return easiest
    else:
        print("\n✅ All specs passing!")
        return None

if __name__ == "__main__":
    easiest_fail = check_all_specs()
    
    if easiest_fail:
        print(f"\n📋 Action: Fix {easiest_fail['name']}")
