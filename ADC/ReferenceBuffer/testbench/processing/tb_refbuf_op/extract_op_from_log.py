#!/usr/bin/env python3
"""
Extract operating point parameters from Spectre log file
Parse device parameters from the log output
"""

from pathlib import Path
import re

script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_op"
log_file = results_dir / "tb_refbuf_op.scs.log"

if not log_file.exists():
    print(f"Error: Log file not found: {log_file}")
    exit(1)

print("="*70)
print("Reference Buffer Operating Point Analysis (from Log)")
print("="*70)
print()

# Read log file
with open(log_file, 'r') as f:
    content = f.read()

# Devices to check
devices = {
    'MN_CH': 'Source Follower (Main buffer)',
    'MN_BIAS': 'Current Sink',
    'MN_BIAS_REF': 'Bias Reference (Diode-connected)'
}

device_params = {}

# Try to find device operating point information in log
# Spectre log format varies, try multiple patterns

for device_name, device_desc in devices.items():
    device_params[device_name] = {}
    
    # Pattern 1: Look for device name followed by parameters
    # Format might be: "MN_CH" or "XREF_CH.MN_CH" or similar
    
    # Try to find device section in log
    device_pattern = rf'(?:XREF_CH\.)?{device_name}[:\s]+(?:.*?\n)*?.*?vds[:\s=]+([-\d.eE+-]+)'
    
    # More flexible: look for any mention of device and parameters nearby
    patterns = {
        'vds': rf'{device_name}.*?vds[:\s=]+([-\d.eE+-]+)',
        'vgs': rf'{device_name}.*?vgs[:\s=]+([-\d.eE+-]+)',
        'vdsat': rf'{device_name}.*?vdsat[:\s=]+([-\d.eE+-]+)',
        'gm': rf'{device_name}.*?gm[:\s=]+([-\d.eE+-]+)',
        'gds': rf'{device_name}.*?gds[:\s=]+([-\d.eE+-]+)',
        'ids': rf'{device_name}.*?ids[:\s=]+([-\d.eE+-]+)',
    }
    
    for param, pattern in patterns.items():
        # Try case-insensitive search
        matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        for match in matches:
            try:
                value = float(match.group(1))
                # Convert to appropriate units
                if param == 'ids':
                    value = value  # Already in Amperes
                elif param in ['gm']:
                    value = value  # Already in Siemens
                elif param in ['gds', 'gmb']:
                    value = value  # Already in Siemens
                else:
                    value = value  # Voltage
                device_params[device_name][param] = value
                break
            except (ValueError, IndexError):
                continue

# Alternative: Parse from DC results file if available
dc_file = results_dir / "tb_refbuf_op.raw" / "dc.dc"
if dc_file.exists():
    print("Attempting to parse from DC results file...")
    # DC file might have device parameters if saved correctly

# Print results
print("Device Operating Point Parameters:")
print("-" * 70)

issues = []
all_ok = True

for device_name, device_desc in devices.items():
    params = device_params[device_name]
    
    print(f"\n{device_name} ({device_desc}):")
    
    if not params:
        print(f"  ⚠️  Could not extract parameters from log file")
        print(f"  Note: May need to check log file format or use different extraction method")
        continue
    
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

# Summary
print("\n" + "="*70)
print("Summary")
print("="*70)

if all_ok and device_params:
    print("✅ All devices have gm/gds > 10")
elif not device_params:
    print("⚠️  Could not extract device parameters from log file")
    print("   May need to check log file format or use DC results file")
else:
    print("❌ Some devices have biasing issues:")
    for issue in issues:
        print(f"\n  {issue['device']}: {issue['issue']}")
        print(f"    gm/gds = {issue['gm_gds']:.2f}")
        if 'vds' in issue:
            print(f"    VDS = {issue['vds']:.4f} V, VDSAT = {issue['vdsat']:.4f} V")
        print(f"    Fix: {issue['fix']}")

print(f"\nLog file: {log_file}")
