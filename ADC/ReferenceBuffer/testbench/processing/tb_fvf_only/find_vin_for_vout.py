#!/usr/bin/env python3
"""
Find VIN_DC value to achieve VOUT = 0.7V ± 30mV
Runs DC sweep and finds VIN that gives VOUT in target range
"""

import sys
from pathlib import Path
import re

def parse_psf_ascii_dc(file_path):
    """Parse PSF ASCII format DC results"""
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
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
    
    sweep_points = []
    current_point = {}
    
    for line in sweep_data:
        if line.startswith('"dc"'):
            if current_point:
                sweep_points.append(current_point)
            parts = line.split()
            if len(parts) >= 2:
                try:
                    dc_value = float(parts[1])
                    current_point = {'dc': dc_value}
                except ValueError:
                    continue
        elif line.startswith('"'):
            parts = line.split()
            if len(parts) >= 2:
                param_name = parts[0].strip('"')
                try:
                    value = float(parts[1])
                    current_point[param_name] = value
                except (ValueError, IndexError):
                    continue
    
    if current_point:
        sweep_points.append(current_point)
    
    return sweep_points

def main():
    if len(sys.argv) < 2:
        print("Usage: find_vin_for_vout.py <results_dir>")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    dc_file = results_dir / "dc.dc"
    
    if not dc_file.exists():
        print(f"Error: DC file not found: {dc_file}")
        sys.exit(1)
    
    sweep_points = parse_psf_ascii_dc(dc_file)
    
    if not sweep_points:
        print("Could not parse DC results")
        sys.exit(1)
    
    target_vout = 0.7
    vout_tolerance = 0.03  # ±30mV
    
    print("="*70)
    print("Finding VIN_DC for VOUT = 0.7V ± 30mV")
    print("="*70)
    
    valid_points = []
    for point in sweep_points:
        vin = point.get('vin', point.get('dc', 0))
        vout = point.get('vout', 0)
        if abs(vout - target_vout) <= vout_tolerance:
            valid_points.append((vin, vout))
    
    if valid_points:
        # Use middle point
        mid_idx = len(valid_points) // 2
        vin_opt, vout_opt = valid_points[mid_idx]
        print(f"\n✅ Found VIN_DC = {vin_opt:.4f}V gives VOUT = {vout_opt:.4f}V")
        print(f"   (Target: 0.7V ± 30mV, Actual: {vout_opt:.4f}V)")
        print(f"\nRecommended VIN_DC: {vin_opt:.4f}V")
    else:
        # Find closest
        closest_vin = None
        closest_vout = None
        closest_diff = float('inf')
        
        for point in sweep_points:
            vin = point.get('vin', point.get('dc', 0))
            vout = point.get('vout', 0)
            diff = abs(vout - target_vout)
            if diff < closest_diff:
                closest_diff = diff
                closest_vin = vin
                closest_vout = vout
        
        if closest_vin is not None:
            print(f"\n⚠️  No VIN found within ±30mV tolerance")
            print(f"   Closest: VIN_DC = {closest_vin:.4f}V gives VOUT = {closest_vout:.4f}V")
            print(f"   Error: {abs(closest_vout - target_vout)*1000:.1f} mV")
            print(f"\nRecommended VIN_DC: {closest_vin:.4f}V")
        
        # Show VOUT range
        vouts = [p.get('vout', 0) for p in sweep_points if 'vout' in p or 'vout' in str(p)]
        if vouts:
            print(f"\nVOUT range in sweep: {min(vouts):.4f}V to {max(vouts):.4f}V")

if __name__ == "__main__":
    main()
