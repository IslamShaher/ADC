#!/usr/bin/env python3
"""
Show detailed FVF results: terminal voltages, DC gain, AC analysis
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
        elif line.startswith('"') and ':' in line:
            # Device parameter (e.g., "XFVF.M2:vds")
            parts = line.split()
            if len(parts) >= 2:
                param_name = parts[0].strip('"')
                try:
                    value = float(parts[1])
                    current_point[param_name] = value
                except (ValueError, IndexError):
                    continue
        elif line.startswith('"') and not ':' in line:
            # Node voltage (e.g., "vin", "vout")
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
        print("Usage: python show_fvf_results.py <results_dir>")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    dc_file = results_dir / "dc.dc"
    
    if not dc_file.exists():
        print(f"Error: DC file not found: {dc_file}")
        sys.exit(1)
    
    print("="*70)
    print("FVF Detailed Results")
    print("="*70)
    
    sweep_points = parse_psf_ascii_dc(dc_file)
    
    # Find point at VIN = 0.75V
    target_vin = 0.75
    closest_point = None
    closest_diff = float('inf')
    
    for point in sweep_points:
        vin_val = point.get('vin', point.get('dc', 0))
        diff = abs(vin_val - target_vin)
        if diff < closest_diff:
            closest_diff = diff
            closest_point = point
    
    if not closest_point:
        closest_point = sweep_points[len(sweep_points)//2]
    
    # Remove debug print
    
    # Get VIN value - check both 'vin' and 'dc' keys
    vin_val = closest_point.get('vin')
    if vin_val is None:
        vin_val = closest_point.get('dc', 0)
    
    # Get VOUT value
    vout = closest_point.get('vout', 0)
    
    # Get VY value - this is node Y (M2 drain)
    # We can get it from M2 drain voltage if available
    vy = closest_point.get('vy')
    if vy is None:
        # Try to get from M2 drain voltage
        vd_m2 = closest_point.get('XFVF.M2:vd')
        if vd_m2 is not None:
            vy = vd_m2
        else:
            vy = 0
    
    print(f"\nAt VIN = {vin_val:.3f}V:")
    print("-" * 70)
    print(f"VOUT = {vout:.4f} V")
    print(f"VY   = {vy:.4f} V")
    print(f"DC Gain = {vout/vin_val if vin_val > 0 else 0:.4f} V/V")
    
    print("\n" + "="*70)
    print("M2 (PMOS Source Follower) Terminal Voltages:")
    print("="*70)
    vd_m2 = closest_point.get('XFVF.M2:vd')
    vs_m2 = closest_point.get('XFVF.M2:vs')
    vg_m2 = closest_point.get('XFVF.M2:vg')
    vb_m2 = closest_point.get('XFVF.M2:vb')
    
    if vd_m2 is not None:
        print(f"VD (Drain)  = {vd_m2:8.4f} V")
    if vs_m2 is not None:
        print(f"VS (Source) = {vs_m2:8.4f} V")
    if vg_m2 is not None:
        print(f"VG (Gate)   = {vg_m2:8.4f} V")
    if vb_m2 is not None:
        print(f"VB (Bulk)   = {vb_m2:8.4f} V")
    
    vds_m2 = closest_point.get('XFVF.M2:vds')
    vgs_m2 = closest_point.get('XFVF.M2:vgs')
    vdsat_m2 = closest_point.get('XFVF.M2:vdsat')
    
    if vds_m2 is not None:
        print(f"\nVDS = {vds_m2:8.4f} V")
    if vdsat_m2 is not None:
        print(f"VDSAT = {vdsat_m2:8.4f} V")
    if vds_m2 is not None and vdsat_m2 is not None:
        margin_m2 = abs(vds_m2) - abs(vdsat_m2)  # For PMOS, use absolute
        print(f"Margin = {margin_m2:8.4f} V", end="")
        if margin_m2 > 0:
            print(" ✅ (saturation)")
        else:
            print(" ❌ (triode)")
    
    gm_m2 = closest_point.get('XFVF.M2:gm')
    gds_m2 = closest_point.get('XFVF.M2:gds')
    if gm_m2 is not None and gds_m2 is not None and gds_m2 > 0:
        print(f"gm/gds = {gm_m2/gds_m2:.2f}", end="")
        if gm_m2/gds_m2 > 10:
            print(" ✅ (> 10)")
        else:
            print(f" ❌ (< 10)")
    
    print("\n" + "="*70)
    print("M3 (PMOS Device) Terminal Voltages:")
    print("="*70)
    vd_m3 = closest_point.get('XFVF.M3:vd')
    vs_m3 = closest_point.get('XFVF.M3:vs')
    vg_m3 = closest_point.get('XFVF.M3:vg')
    vb_m3 = closest_point.get('XFVF.M3:vb')
    
    if vd_m3 is not None:
        print(f"VD (Drain)  = {vd_m3:8.4f} V")
    if vs_m3 is not None:
        print(f"VS (Source) = {vs_m3:8.4f} V")
    if vg_m3 is not None:
        print(f"VG (Gate)   = {vg_m3:8.4f} V")
    if vb_m3 is not None:
        print(f"VB (Bulk)   = {vb_m3:8.4f} V")
    
    vds_m3 = closest_point.get('XFVF.M3:vds')
    vdsat_m3 = closest_point.get('XFVF.M3:vdsat')
    
    if vds_m3 is not None:
        print(f"\nVDS = {vds_m3:8.4f} V")
    if vdsat_m3 is not None:
        print(f"VDSAT = {vdsat_m3:8.4f} V")
    if vds_m3 is not None and vdsat_m3 is not None:
        margin_m3 = abs(vds_m3) - abs(vdsat_m3)
        print(f"Margin = {margin_m3:8.4f} V", end="")
        if margin_m3 > 0:
            print(" ✅ (saturation)")
        else:
            print(" ❌ (triode)")
    
    gm_m3 = closest_point.get('XFVF.M3:gm')
    gds_m3 = closest_point.get('XFVF.M3:gds')
    if gm_m3 is not None and gds_m3 is not None and gds_m3 > 0:
        print(f"gm/gds = {gm_m3/gds_m3:.2f}", end="")
        if gm_m3/gds_m3 > 10:
            print(" ✅ (> 10)")
        else:
            print(f" ❌ (< 10)")

if __name__ == "__main__":
    main()
