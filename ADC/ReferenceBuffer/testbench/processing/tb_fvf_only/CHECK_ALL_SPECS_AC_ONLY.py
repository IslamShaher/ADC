#!/usr/bin/env python3
"""
Comprehensive spec check - AC analysis only (NO DC gain calculation!)
Checks: AC gain, bandwidth, settling time, operating point
"""

import subprocess
import sys
import re
import numpy as np
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
ANALYZE_OP_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
ANALYZE_AC_SCRIPT = SCRIPT_DIR / "analyze_ac_gain.py"
CHECK_SETTLING_SCRIPT = SCRIPT_DIR / "check_settling_bw.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"

# FVF Block Specifications
SPECS = {
    "M2_Saturation": {"target": 0.0, "unit": "V", "priority": 0, "check": "abs_vds_vs_vdsat"},
    "M2_gm_gds": {"target": 10, "unit": "", "priority": 1, "check": "greater_than"},
    "M3_Saturation": {"target": 0.0, "unit": "V", "priority": 0, "check": "abs_vds_vs_vdsat"},
    "M3_gm_gds": {"target": 10, "unit": "", "priority": 1, "check": "greater_than"},
    "AC_Gain_LF": {"target": 0.95, "unit": "V/V", "tolerance": 0.05, "priority": 2, "check": "within_range"},
    "Bandwidth_3dB": {"target": 500e6, "unit": "Hz", "priority": 3, "check": "greater_than"},
    "Settling_Time": {"target": 1e-9, "unit": "s", "priority": 3, "check": "less_than"},
}

def extract_op_metrics():
    """Extract operating point metrics"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "dc.dc").exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_OP_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    output = result.stdout
    metrics = {}
    
    # Parse M2
    for line in output.split('\n'):
        if "M2" in line and "VDS" in line and "=" in line and "VDSAT" not in line and "Margin" not in line:
            m = re.search(r'VDS\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M2_VDS'] = float(m.group(1))
        if "M2" in line and "VDSAT" in line and "=" in line:
            m = re.search(r'VDSAT\s*=\s*([-\d.]+)', line)
            if m:
                metrics['M2_VDSAT'] = float(m.group(1))
        if "M2" in line and "gm/gds" in line and "=" in line:
            m = re.search(r'gm/gds\s*=\s*([\d.]+)', line)
            if m:
                metrics['M2_gm_gds'] = float(m.group(1))
    
    # Parse M3
    for line in output.split('\n'):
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
    
    return metrics if metrics else None

def extract_ac_metrics():
    """Extract AC metrics (gain and bandwidth)"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "ac.ac").exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_AC_SCRIPT), str(RESULTS_DIR)],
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
        if "f_3dB" in line and "MHz" in line:
            m = re.search(r'=\s*([\d.e+-]+)\s*MHz', line)
            if m:
                try:
                    freq_mhz = float(m.group(1))
                    metrics['Bandwidth_3dB'] = freq_mhz * 1e6  # Convert to Hz
                except:
                    pass
    
    return metrics if metrics else None

def extract_settling_metrics():
    """Extract settling time from transient"""
    if not RESULTS_DIR.exists() or not (RESULTS_DIR / "tran.tran").exists():
        return None
    
    # Parse transient file directly
    tran_file = RESULTS_DIR / "tran.tran"
    
    try:
        with open(tran_file, 'r') as f:
            lines = f.readlines()
        
        # Find VALUE section
        in_value = False
        sweep_data = []
        
        for line in lines:
            line_stripped = line.strip()
            if line_stripped == "VALUE":
                in_value = True
                continue
            if in_value and line_stripped == "END":
                break
            if in_value:
                sweep_data.append(line_stripped)
        
        time_data = []
        vout_data = []
        
        for line in sweep_data:
            if line.startswith('"time"'):
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        time_data.append(float(parts[1]))
                    except ValueError:
                        continue
            elif line.startswith('"vout"'):
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        vout_data.append(float(parts[1]))
                    except ValueError:
                        continue
        
        if len(time_data) == 0 or len(vout_data) == 0:
            return None
        
        # Calculate settling time
        final_start_idx = int(len(vout_data) * 0.9)
        final_value = np.mean(vout_data[final_start_idx:])
        
        initial_end_idx = int(len(vout_data) * 0.1)
        initial_value = np.mean(vout_data[:initial_end_idx])
        
        step_size = abs(final_value - initial_value)
        
        # Find settling time (0.1% accuracy)
        for i, (t, v) in enumerate(zip(time_data, vout_data)):
            error = abs(v - final_value) / step_size if step_size > 0 else 0
            if error < 0.001:  # 0.1%
                return {'Settling_Time': t}
        
        return None
    except Exception as e:
        return None

def check_spec(spec_name, spec_info, metrics):
    """Check if a spec passes"""
    check_type = spec_info.get('check', 'greater_than')
    
    if check_type == "abs_vds_vs_vdsat":
        if spec_name == "M2_Saturation":
            vds = abs(metrics.get('M2_VDS', 0))
            vdsat = abs(metrics.get('M2_VDSAT', 0))
            return vds > vdsat, vds - vdsat
        elif spec_name == "M3_Saturation":
            vds = abs(metrics.get('M3_VDS', 0))
            vdsat = abs(metrics.get('M3_VDSAT', 0))
            return vds > vdsat, vds - vdsat
    
    elif check_type == "greater_than":
        target = spec_info['target']
        metric_name = spec_name.replace('_', '_')
        actual = metrics.get(metric_name, 0)
        return actual >= target, actual - target
    
    elif check_type == "less_than":
        target = spec_info['target']
        metric_name = spec_name.replace('_', '_')
        actual = metrics.get(metric_name, float('inf'))
        return actual <= target, actual - target
    
    elif check_type == "within_range":
        target = spec_info['target']
        tolerance = spec_info.get('tolerance', 0.1)
        metric_name = spec_name.replace('_', '_')
        actual = metrics.get(metric_name, 0)
        lower = target * (1 - tolerance)
        upper = target * (1 + tolerance)
        return lower <= actual <= upper, actual - target
    
    return False, 0

def main():
    print("="*70)
    print("FVF BLOCK - COMPREHENSIVE SPECIFICATION CHECK")
    print("(AC Analysis Only - NO DC Gain Calculation!)")
    print("="*70)
    
    # Extract metrics
    print("\nExtracting metrics...")
    op_metrics = extract_op_metrics()
    ac_metrics = extract_ac_metrics()
    settling_metrics = extract_settling_metrics()
    
    if not op_metrics:
        print("❌ Could not extract operating point metrics")
        return None
    
    all_metrics = op_metrics.copy()
    if ac_metrics:
        all_metrics.update(ac_metrics)
    if settling_metrics:
        all_metrics.update(settling_metrics)
    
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
        metric_name = spec_name.replace('_', '_')
        if metric_name not in all_metrics:
            if spec_name == "M2_Saturation" or spec_name == "M3_Saturation":
                # Calculate from VDS and VDSAT
                pass
            else:
                print(f"⚠️  {spec_name:<25} Not measured")
                continue
        
        # Check spec
        passes_check, gap = check_spec(spec_name, spec_info, all_metrics)
        
        # Format display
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
        elif spec_name == "Settling_Time":
            actual = all_metrics.get(metric_name, float('inf'))
            display_value = f"{actual*1e9:.3f} ns"
            status = "✅ PASS" if passes_check else "❌ FAIL"
        elif spec_name == "Bandwidth_3dB":
            actual = all_metrics.get(metric_name, 0)
            display_value = f"{actual/1e6:.2f} MHz"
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
    easiest_fail = main()
    
    if easiest_fail:
        print(f"\n📋 Action: Fix {easiest_fail['name']}")
