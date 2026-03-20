#!/usr/bin/env python3
"""
Analyze FVF DC, OP, and AC results
Extract: gm/gds, VDS, VDSAT, DC gain, AC gain, bandwidth
"""

import sys
from pathlib import Path
import re

def parse_psf_ascii_dc(file_path):
    """Parse PSF ASCII format DC results"""
    with open(file_path, 'r') as f:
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
    
    # Parse sweep points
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
            # Handle both device parameters (with ':') and node voltages (without ':')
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

def analyze_dc_op(results_dir):
    """Analyze DC operating point"""
    dc_file = Path(results_dir) / "dc.dc"
    if not dc_file.exists():
        print(f"Error: DC file not found: {dc_file}")
        return None
    
    print("="*70)
    print("FVF Operating Point Analysis")
    print("="*70)
    
    sweep_points = parse_psf_ascii_dc(dc_file)
    
    if not sweep_points:
        print("Could not parse DC results")
        return None
    
    # Find point near VIN = 0.75V (typical)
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
        closest_point = sweep_points[len(sweep_points)//2]  # Use middle point
    
    vin_val = closest_point.get('vin', closest_point.get('dc', 0))
    
    print(f"\nOperating Point at VIN = {vin_val:.3f}V:")
    print("-" * 70)
    
    devices = {
        'M2': 'PMOS Source Follower',
        'M3': 'PMOS Device'
    }
    
    all_ok = True
    
    for dev_name, dev_desc in devices.items():
        print(f"\n{dev_name} ({dev_desc}):")
        print("-" * 70)
        
        # Extract parameters
        vds = closest_point.get(f'XFVF.{dev_name}:vds')
        vgs = closest_point.get(f'XFVF.{dev_name}:vgs')
        vdsat = closest_point.get(f'XFVF.{dev_name}:vdsat')
        gm = closest_point.get(f'XFVF.{dev_name}:gm')
        gds = closest_point.get(f'XFVF.{dev_name}:gds')
        ids = closest_point.get(f'XFVF.{dev_name}:ids')
        
        # Terminal voltages
        vd = closest_point.get(f'XFVF.{dev_name}:vd')
        vs = closest_point.get(f'XFVF.{dev_name}:vs')
        vg = closest_point.get(f'XFVF.{dev_name}:vg')
        
        if vds is not None:
            print(f"  VDS     = {vds:8.4f} V")
        if vdsat is not None:
            print(f"  VDSAT   = {vdsat:8.4f} V")
        if vds is not None and vdsat is not None:
            margin = vds - vdsat if dev_name == 'M2' else abs(vds) - abs(vdsat)  # PMOS uses absolute
            print(f"  Margin  = {margin:8.4f} V", end="")
            if margin > 0:
                print(" ✅ (saturation)")
            else:
                print(" ❌ (triode)")
                all_ok = False
        
        if gm is not None:
            print(f"  gm      = {gm*1e6:8.2f} μS")
        if gds is not None:
            print(f"  gds     = {gds*1e6:8.2f} μS")
        if gm is not None and gds is not None and gds > 0:
            gm_gds_ratio = gm / gds
            print(f"  gm/gds  = {gm_gds_ratio:8.2f}", end="")
            if gm_gds_ratio > 10:
                print(" ✅ (> 10)")
            else:
                print(f" ❌ (< 10)")
                all_ok = False
        
        if ids is not None:
            print(f"  IDS     = {ids*1e6:8.2f} μA")
        
        if vd is not None and vs is not None and vg is not None:
            print(f"\n  Terminal Voltages:")
            print(f"    VD = {vd:8.4f} V")
            print(f"    VS = {vs:8.4f} V")
            print(f"    VG = {vg:8.4f} V")
    
    # DC operating point (NOT gain - gain only from AC analysis!)
    vout = closest_point.get('vout')
    if vout is not None and vin_val is not None:
        print(f"\nDC Operating Point:")
        print(f"  VIN  = {vin_val:.4f} V")
        print(f"  VOUT = {vout:.4f} V")
        print(f"  Note: Gain must be measured from AC analysis, not DC values!")
    
    return all_ok, closest_point

def analyze_ac(results_dir):
    """Analyze AC frequency response"""
    ac_file = Path(results_dir) / "ac.ac"
    if not ac_file.exists():
        print("\n" + "="*70)
        print("AC Analysis")
        print("="*70)
        print("⚠️  AC file not found")
        return None
    
    print("\n" + "="*70)
    print("AC Frequency Response Analysis")
    print("="*70)
    
    # Parse AC file (similar to DC)
    with open(ac_file, 'r') as f:
        content = f.read()
    
    # Look for frequency and gain data
    # This is simplified - actual parsing would need to handle PSF format properly
    print("AC analysis results available in: " + str(ac_file))
    print("(Full AC parsing requires PSF library)")
    
    return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_fvf_op_dc_ac.py <results_dir>")
        print("Example: python analyze_fvf_op_dc_ac.py ../results/tb_fvf_only/tb_fvf_only.raw")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    
    # Analyze DC/OP
    result = analyze_dc_op(results_dir)
    
    # Analyze AC
    analyze_ac(results_dir)
    
    # Summary
    print("\n" + "="*70)
    print("Summary")
    print("="*70)
    if result:
        all_ok, point = result
        if all_ok:
            print("✅ All devices properly biased (gm/gds > 10, in saturation)")
        else:
            print("❌ Some devices have biasing issues")
    
    print(f"\nResults directory: {results_dir}")

if __name__ == "__main__":
    main()
