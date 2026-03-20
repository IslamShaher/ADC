#!/usr/bin/env python3
"""
Check Reference Buffer Specifications
Compares simulation results against target specifications
"""

import sys
from pathlib import Path
import json

# Target Specifications
SPECS = {
    "dc_gain": {
        "target": 0.90,  # DC gain should be ~0.9x (source follower)
        "tolerance": 0.05,  # ±5%
        "unit": "V/V"
    },
    "ac_gain_dc": {
        "target": 0.90,  # Low-frequency AC gain
        "tolerance": 0.05,
        "unit": "V/V"
    },
    "ac_3db_cutoff": {
        "target": 100e6,  # 100 MHz bandwidth
        "min": 50e6,  # Minimum acceptable
        "unit": "Hz"
    },
    "ac_1db_cutoff": {
        "target": 50e6,  # 1dB bandwidth
        "min": 25e6,
        "unit": "Hz"
    },
    "gm_gds_ratio": {
        "target": 10.0,  # gm/gds > 10 for all devices
        "min": 10.0,
        "unit": "ratio"
    },
    "vds_vdsat_ratio": {
        "target": 1.5,  # VDS > 1.5×VDSAT for saturation
        "min": 1.2,
        "unit": "ratio"
    },
    "settling_time": {
        "target": 1e-9,  # < 1 ns settling time
        "max": 1e-9,
        "unit": "s"
    },
    "noise_rms": {
        "target": 100e-6,  # < 100 µV rms
        "max": 100e-6,
        "unit": "V"
    },
    "psrr": {
        "target": 60.0,  # > 60 dB PSRR
        "min": 60.0,
        "unit": "dB"
    },
    "crosstalk": {
        "target": -80.0,  # < -80 dB crosstalk
        "max": -80.0,
        "unit": "dB"
    }
}

def check_dc_gain(results_dir):
    """Check DC gain from DC analysis"""
    try:
        dc_file = Path(results_dir) / "raw" / "dc.dc"
        if not dc_file.exists():
            return None, "DC results file not found"
        
        # Parse DC results (simplified - actual parsing in analyze_refbuf_gain.py)
        # For now, return placeholder
        return None, "DC gain analysis not yet implemented in this script"
    except Exception as e:
        return None, f"Error: {e}"

def check_ac_gain(results_dir):
    """Check AC gain and bandwidth"""
    try:
        ac_file = Path(results_dir) / "raw" / "ac.ac"
        if not ac_file.exists():
            return None, "AC results file not found"
        
        # Parse AC results (simplified - actual parsing in analyze_ac_gain.py)
        return None, "AC gain analysis not yet implemented in this script"
    except Exception as e:
        return None, f"Error: {e}"

def check_op_point(results_dir):
    """Check operating point parameters"""
    try:
        dc_file = Path(results_dir) / "raw" / "dc.dc"
        if not dc_file.exists():
            return None, "OP results file not found"
        
        # Parse OP results (simplified - actual parsing in analyze_op_sweep.py)
        return None, "OP analysis not yet implemented in this script"
    except Exception as e:
        return None, f"Error: {e}"

def check_spec(measured, spec_name, spec):
    """Check if measured value meets specification"""
    if measured is None:
        return False, "No measurement available"
    
    if "target" in spec and "tolerance" in spec:
        target = spec["target"]
        tolerance = spec["tolerance"]
        if abs(measured - target) <= tolerance:
            return True, f"PASS: {measured:.4g} {spec['unit']} (target: {target:.4g} ± {tolerance:.4g})"
        else:
            return False, f"FAIL: {measured:.4g} {spec['unit']} (target: {target:.4g} ± {tolerance:.4g})"
    
    elif "min" in spec:
        min_val = spec["min"]
        if measured >= min_val:
            return True, f"PASS: {measured:.4g} {spec['unit']} (min: {min_val:.4g})"
        else:
            return False, f"FAIL: {measured:.4g} {spec['unit']} (min: {min_val:.4g})"
    
    elif "max" in spec:
        max_val = spec["max"]
        if measured <= max_val:
            return True, f"PASS: {measured:.4g} {spec['unit']} (max: {max_val:.4g})"
        else:
            return False, f"FAIL: {measured:.4g} {spec['unit']} (max: {max_val:.4g})"
    
    return False, "Unknown spec format"

def main():
    """Main specification checking function"""
    print("="*70)
    print("Reference Buffer Specification Check")
    print("="*70)
    
    # Check each testbench result
    testbenches = {
        "OP": "ADC/ReferenceBuffer/testbench/results/tb_refbuf_op",
        "DC": "ADC/ReferenceBuffer/testbench/results/tb_refbuf_gain_dc_ac",
        "AC": "ADC/ReferenceBuffer/testbench/results/tb_refbuf_gain_dc_ac"
    }
    
    results_summary = {}
    
    for tb_name, results_path in testbenches.items():
        print(f"\n[{tb_name} Analysis]")
        print("-" * 70)
        
        results_dir = Path(results_path)
        if not results_dir.exists():
            print(f"  ⚠ Results directory not found: {results_dir}")
            continue
        
        # Check if raw results exist
        raw_dir = results_dir / "raw" / f"{Path(results_path).name}.raw"
        if not raw_dir.exists():
            raw_dir = results_dir / f"{Path(results_path).name}.raw"
        if not raw_dir.exists():
            print(f"  ⚠ Raw results not found in {results_dir}")
            continue
        
        print(f"  ✓ Found results in: {raw_dir}")
        
        # Try to load processed results if available
        processed_files = list(results_dir.glob("*.json")) + list(results_dir.glob("*.txt"))
        if processed_files:
            print(f"  ✓ Found {len(processed_files)} processed result file(s)")
            for pf in processed_files:
                print(f"    - {pf.name}")
        
        results_summary[tb_name] = {
            "path": str(results_dir),
            "has_results": True
        }
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print("\nTarget Specifications:")
    for spec_name, spec in SPECS.items():
        if "target" in spec:
            print(f"  {spec_name}: {spec['target']:.4g} {spec['unit']}")
        elif "min" in spec:
            print(f"  {spec_name}: > {spec['min']:.4g} {spec['unit']}")
        elif "max" in spec:
            print(f"  {spec_name}: < {spec['max']:.4g} {spec['unit']}")
    
    print("\nTo check specifications:")
    print("  1. Run simulations: python run_op_dc_ac_checks.py")
    print("  2. Process results: Run individual analyze_*.py scripts")
    print("  3. Review processed results in results/ directories")
    
    return results_summary

if __name__ == "__main__":
    main()
