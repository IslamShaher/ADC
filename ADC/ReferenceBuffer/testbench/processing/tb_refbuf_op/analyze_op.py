#!/usr/bin/env python3
"""
Extract operating point parameters (VDS, VDSAT, gm, gds) for all devices
Check gm/gds ratio (should be > 10)
Identify biasing issues and suggest fixes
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
print("Reference Buffer Operating Point Analysis")
print("="*70)
print()

# Devices to check
devices = {
    'MN_CH': 'Source Follower (Main buffer)',
    'MN_BIAS': 'Current Sink (Bottom of cascode)',
    'MN_CASCODE': 'Cascode Device (Top of cascode)',
    'MN_BIAS_REF': 'Bias Reference (Diode-connected)'
}

# Parse DC file (PSF ASCII format)
device_params = {}

# Read DC file and parse VALUE section
with open(dc_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section
in_value = False
current_dc = None
data_lines = []

for i, line in enumerate(lines):
    line_stripped = line.strip()
    if line_stripped == "VALUE":
        in_value = True
        continue
    if in_value and line_stripped == "END":
        break
    if in_value:
        data_lines.append(line_stripped)

# Parse data lines - format: "param_name" value
# Each device parameter is on a separate line
param_values = {}
for line in data_lines:
    if line.startswith('"') and ':' in line:
        # Format: "XREF_CH.MN_CH:vds" value
        parts = line.split()
        if len(parts) >= 2:
            param_name = parts[0].strip('"')
            try:
                value = float(parts[1])
                param_values[param_name] = value
            except (ValueError, IndexError):
                continue

# Extract parameters for each device
for device_name, device_desc in devices.items():
    device_params[device_name] = {}
    
    # Parameters to extract
    params = ['vds', 'vgs', 'vdsat', 'gm', 'gds', 'gmb', 'ids']
    
    for param in params:
        param_name = f"XREF_CH.{device_name}:{param}"
        if param_name in param_values:
            device_params[device_name][param] = param_values[param_name]
        else:
            device_params[device_name][param] = None

# Print results and check gm/gds
print("Device Operating Point Parameters:")
print("-" * 70)

issues = []
all_ok = True

for device_name, device_desc in devices.items():
    params = device_params[device_name]
    
    print(f"\n{device_name} ({device_desc}):")
    
    if params.get('vds') is not None:
        print(f"  VDS:    {params['vds']:.4f} V")
    if params.get('vgs') is not None:
        print(f"  VGS:    {params['vgs']:.4f} V")
    if params.get('vdsat') is not None:
        print(f"  VDSAT:  {params['vdsat']:.4f} V")
    if params.get('ids') is not None:
        print(f"  IDS:    {params['ids']*1e6:.2f} µA")
    if params.get('gm') is not None:
        print(f"  gm:     {params['gm']*1e3:.4f} mS")
    if params.get('gds') is not None:
        print(f"  gds:    {params['gds']*1e6:.4f} µS")
    if params.get('gmb') is not None:
        print(f"  gmb:    {params['gmb']*1e6:.4f} µS")
    
    # Check gm/gds ratio
    if params.get('gm') is not None and params.get('gds') is not None:
        if params['gds'] > 0:
            gm_gds_ratio = params['gm'] / params['gds']
            print(f"  gm/gds: {gm_gds_ratio:.2f}")
            
            if gm_gds_ratio < 10:
                print(f"  ⚠️  WARNING: gm/gds = {gm_gds_ratio:.2f} < 10 (biasing issue!)")
                all_ok = False
                
                # Check VDS vs VDSAT
                if params.get('vds') is not None and params.get('vdsat') is not None:
                    vds_margin = params['vds'] - params['vdsat']
                    print(f"  VDS - VDSAT = {vds_margin:.4f} V")
                    
                    if vds_margin < 0.1:
                        issues.append({
                            'device': device_name,
                            'issue': 'VDS too close to VDSAT',
                            'vds': params['vds'],
                            'vdsat': params['vdsat'],
                            'margin': vds_margin,
                            'gm_gds': gm_gds_ratio,
                            'fix': 'Increase VDS by increasing bias current or adjusting sizing'
                        })
                    else:
                        issues.append({
                            'device': device_name,
                            'issue': 'Low gm/gds ratio',
                            'gm_gds': gm_gds_ratio,
                            'vds': params['vds'],
                            'vdsat': params['vdsat'],
                            'fix': 'Increase VDS or device width to increase gm'
                        })
            else:
                print(f"  ✅ OK: gm/gds = {gm_gds_ratio:.2f} >= 10")
        else:
            print(f"  ⚠️  gds is zero or negative")
    else:
        print(f"  ⚠️  Could not extract gm or gds")

# Summary
print("\n" + "="*70)
print("Summary")
print("="*70)

if all_ok:
    print("✅ All devices have gm/gds > 10")
else:
    print("❌ Some devices have biasing issues:")
    for issue in issues:
        print(f"\n  {issue['device']}: {issue['issue']}")
        print(f"    gm/gds = {issue['gm_gds']:.2f}")
        if 'vds' in issue:
            print(f"    VDS = {issue['vds']:.4f} V, VDSAT = {issue['vdsat']:.4f} V")
        print(f"    Fix: {issue['fix']}")

# Save results
output_file = script_dir / "op_analysis.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer Operating Point Analysis\n")
    f.write("="*70 + "\n\n")
    
    for device_name, device_desc in devices.items():
        params = device_params[device_name]
        f.write(f"{device_name} ({device_desc}):\n")
        for param, value in params.items():
            if value is not None:
                if param == 'ids':
                    f.write(f"  {param}: {value*1e6:.2f} µA\n")
                elif param in ['gm', 'gds', 'gmb']:
                    if param == 'gm':
                        f.write(f"  {param}: {value*1e3:.4f} mS\n")
                    else:
                        f.write(f"  {param}: {value*1e6:.4f} µS\n")
                else:
                    f.write(f"  {param}: {value:.4f} V\n")
        
        if params.get('gm') and params.get('gds') and params['gds'] > 0:
            gm_gds = params['gm'] / params['gds']
            f.write(f"  gm/gds: {gm_gds:.2f}\n")
            if gm_gds < 10:
                f.write(f"  ⚠️  WARNING: gm/gds < 10\n")
        f.write("\n")
    
    if issues:
        f.write("\nIssues Found:\n")
        for issue in issues:
            f.write(f"  {issue['device']}: {issue['issue']}\n")
            f.write(f"    Fix: {issue['fix']}\n")

print(f"\nResults saved to: {output_file}")
