#!/usr/bin/env python3
"""
Extract operating point parameters across common mode sweep (0V to 1V, 100mV steps)
Check VDS, VDSAT, gm, gds for all devices at each common mode
Check gm/gds ratio (should be > 10) across the entire range
"""

from pathlib import Path
import re

script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_op" / "tb_refbuf_op.raw"
dc_file = results_dir / "dc.dc"

if not dc_file.exists():
    print(f"Error: DC file not found: {dc_file}")
    exit(1)

print("="*70)
print("Reference Buffer Operating Point Analysis - Common Mode Sweep")
print("="*70)
print("Sweep: vref_in from 0V to 1V in 100mV steps")
print()

# Devices to check
devices = {
    'MN_CH': 'Source Follower (Main buffer)',
    'MP_BIAS': 'PMOS Current Source',
    'MP_BIAS_REF': 'PMOS Bias Reference (Diode-connected)'
}

# Parse DC file (PSF ASCII format)
with open(dc_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section
in_value = False
sweep_data = []

for i, line in enumerate(lines):
    line_stripped = line.strip()
    if line_stripped == "VALUE":
        in_value = True
        continue
    if in_value and line_stripped == "END":
        break
    if in_value:
        sweep_data.append(line_stripped)

# Parse sweep data - extract values for each DC point
sweep_points = []
current_point = {}

for line in sweep_data:
    if line.startswith('"dc"'):
        # New sweep point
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
        # Device parameter
        parts = line.split()
        if len(parts) >= 2:
            param_name = parts[0].strip('"')
            try:
                value = float(parts[1])
                current_point[param_name] = value
            except (ValueError, IndexError):
                continue

# Add last point
if current_point:
    sweep_points.append(current_point)

# Extract parameters for each device at each sweep point
device_data = {name: [] for name in devices.keys()}

for point in sweep_points:
    dc_value = point.get('dc', None)
    if dc_value is None:
        continue
    
    for device_name in devices.keys():
        device_point = {'dc': dc_value}
        
        params = ['vds', 'vgs', 'vdsat', 'gm', 'gds', 'gmb', 'ids']
        for param in params:
            param_name = f"XREF_CH.{device_name}:{param}"
            if param_name in point:
                device_point[param] = point[param_name]
            else:
                device_point[param] = None
        
        # Calculate gm/gds ratio
        if device_point.get('gm') is not None and device_point.get('gds') is not None:
            if device_point['gds'] > 0:
                device_point['gm_gds_ratio'] = device_point['gm'] / device_point['gds']
            else:
                device_point['gm_gds_ratio'] = None
        else:
            device_point['gm_gds_ratio'] = None
        
        # Calculate VDS - VDSAT margin
        if device_point.get('vds') is not None and device_point.get('vdsat') is not None:
            device_point['vds_margin'] = device_point['vds'] - device_point['vdsat']
        else:
            device_point['vds_margin'] = None
        
        device_data[device_name].append(device_point)

# Print results
print("Device Operating Point Parameters vs Common Mode:")
print("-" * 70)

issues = []
all_ok = True

for device_name, device_desc in devices.items():
    data = device_data[device_name]
    
    print(f"\n{device_name} ({device_desc}):")
    print(f"{'CM (V)':<8} {'VDS (V)':<10} {'VDSAT (V)':<10} {'Margin (V)':<12} {'gm/gds':<10} {'Status':<10}")
    print("-" * 70)
    
    for point in data:
        dc_val = point.get('dc', 0)
        vds = point.get('vds')
        vdsat = point.get('vdsat')
        margin = point.get('vds_margin')
        gm_gds = point.get('gm_gds_ratio')
        
        if vds is not None:
            vds_str = f"{vds:.4f}"
        else:
            vds_str = "N/A"
        
        if vdsat is not None:
            vdsat_str = f"{vdsat:.4f}"
        else:
            vdsat_str = "N/A"
        
        if margin is not None:
            margin_str = f"{margin:.4f}"
        else:
            margin_str = "N/A"
        
        if gm_gds is not None:
            gm_gds_str = f"{gm_gds:.2f}"
            if gm_gds < 10:
                status = "❌ FAIL"
                all_ok = False
                issues.append({
                    'device': device_name,
                    'cm': dc_val,
                    'gm_gds': gm_gds,
                    'vds': vds,
                    'vdsat': vdsat,
                    'margin': margin
                })
            else:
                status = "✅ OK"
        else:
            gm_gds_str = "N/A"
            status = "⚠️  N/A"
        
        print(f"{dc_val:<8.3f} {vds_str:<10} {vdsat_str:<10} {margin_str:<12} {gm_gds_str:<10} {status}")

# Summary
print("\n" + "="*70)
print("Summary")
print("="*70)

if all_ok:
    print("✅ All devices have gm/gds > 10 across entire common mode range (0V to 1V)")
else:
    print("❌ Some devices have biasing issues at certain common modes:")
    print()
    
    # Group issues by device
    device_issues = {}
    for issue in issues:
        dev = issue['device']
        if dev not in device_issues:
            device_issues[dev] = []
        device_issues[dev].append(issue)
    
    for dev, dev_issues in device_issues.items():
        print(f"\n  {dev}:")
        print(f"    Common modes with gm/gds < 10:")
        for issue in sorted(dev_issues, key=lambda x: x['cm']):
            print(f"      CM = {issue['cm']:.3f} V: gm/gds = {issue['gm_gds']:.2f}, "
                  f"VDS = {issue['vds']:.4f} V, VDSAT = {issue['vdsat']:.4f} V, "
                  f"Margin = {issue['margin']:.4f} V")

# Find worst case
worst_gm_gds = None
worst_point = None
for device_name in devices.keys():
    for point in device_data[device_name]:
        gm_gds = point.get('gm_gds_ratio')
        if gm_gds is not None:
            if worst_gm_gds is None or gm_gds < worst_gm_gds:
                worst_gm_gds = gm_gds
                worst_point = (device_name, point)

if worst_point:
    dev, point = worst_point
    print(f"\n⚠️  Worst case: {dev} at CM = {point['dc']:.3f} V")
    print(f"    gm/gds = {worst_gm_gds:.2f}")
    if point.get('vds') is not None and point.get('vdsat') is not None:
        print(f"    VDS = {point['vds']:.4f} V, VDSAT = {point['vdsat']:.4f} V")
        print(f"    Margin = {point['vds_margin']:.4f} V")

# Save results
output_file = script_dir / "op_sweep_analysis.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer Operating Point Analysis - Common Mode Sweep\n")
    f.write("="*70 + "\n\n")
    f.write("Sweep: vref_in from 0V to 1V in 100mV steps\n\n")
    
    for device_name, device_desc in devices.items():
        data = device_data[device_name]
        f.write(f"{device_name} ({device_desc}):\n")
        f.write(f"{'CM (V)':<8} {'VDS (V)':<10} {'VDSAT (V)':<10} {'Margin (V)':<12} {'gm/gds':<10} {'Status':<10}\n")
        f.write("-" * 70 + "\n")
        
        for point in data:
            dc_val = point.get('dc', 0)
            vds = point.get('vds', 0)
            vdsat = point.get('vdsat', 0)
            margin = point.get('vds_margin', 0)
            gm_gds = point.get('gm_gds_ratio', 0)
            
            if gm_gds and gm_gds < 10:
                status = "FAIL"
            elif gm_gds:
                status = "OK"
            else:
                status = "N/A"
            
            f.write(f"{dc_val:<8.3f} {vds:<10.4f} {vdsat:<10.4f} {margin:<12.4f} "
                   f"{gm_gds if gm_gds else 0:<10.2f} {status:<10}\n")
        f.write("\n")
    
    if issues:
        f.write("\nIssues Found:\n")
        for issue in issues:
            f.write(f"  {issue['device']} at CM = {issue['cm']:.3f} V: "
                   f"gm/gds = {issue['gm_gds']:.2f}\n")

print(f"\nResults saved to: {output_file}")
