#!/usr/bin/env python3
"""
Extract DC Gate, Drain, Source voltages for NMOS and PMOS devices
from OP analysis results
"""

import sys
from pathlib import Path
import re

def parse_psf_ascii_dc(file_path):
    """Parse PSF ASCII format DC results"""
    voltages = {}
    
    try:
        with open(file_path, 'r') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"Error reading file: {e}")
        return None
    
    # Find the data section
    in_data = False
    header_found = False
    signal_names = []
    data_points = []
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        # Look for header
        if 'VALUES' in line or 'HEADER' in line:
            header_found = True
            continue
        
        # Look for signal names
        if header_found and line.startswith('"') or line.startswith("'"):
            # Extract signal name
            match = re.search(r'["\']([^"\']+)["\']', line)
            if match:
                signal_names.append(match.group(1))
            continue
        
        # Look for data section
        if 'BEGIN' in line and 'VALUES' in line:
            in_data = True
            continue
        
        if 'END' in line and 'VALUES' in line:
            break
        
        # Parse data lines
        if in_data and line and not line.startswith('#'):
            try:
                values = line.split()
                if len(values) >= len(signal_names):
                    data_points.append([float(v) for v in values[:len(signal_names)]])
            except:
                continue
    
    # Organize by signal name
    if signal_names and data_points:
        for idx, sig_name in enumerate(signal_names):
            voltages[sig_name] = [pt[idx] for pt in data_points] if data_points else []
    
    return voltages, signal_names

def extract_device_voltages(results_dir):
    """Extract G, D, S voltages for all devices"""
    
    dc_file = Path(results_dir) / "dc.dc"
    if not dc_file.exists():
        # Try alternative location
        dc_file = Path(results_dir) / "raw" / "dc.dc"
    if not dc_file.exists():
        print(f"Error: dc.dc file not found in {results_dir}")
        return None
    
    print("="*70)
    print("Device Terminal Voltages (G, D, S) - DC Analysis")
    print("="*70)
    
    voltages, signal_names = parse_psf_ascii_dc(dc_file)
    
    if not voltages:
        print("Could not parse DC results. Trying alternative method...")
        # Try reading as simple text
        try:
            with open(dc_file, 'r') as f:
                content = f.read()
            
            # Look for device voltage patterns
            print("\nSearching for device voltages in file...")
            print(f"File size: {len(content)} bytes")
            print(f"First 500 chars:\n{content[:500]}")
            
            # Try to find vref_in sweep values
            vref_in_pattern = r'vref_in.*?(\d+\.\d+)'
            matches = re.findall(vref_in_pattern, content, re.IGNORECASE)
            if matches:
                print(f"\nFound vref_in values: {matches[:5]}...")
        except Exception as e:
            print(f"Error: {e}")
        return None
    
    # Extract device terminal voltages
    devices = {
        "MN_CH": {
            "type": "NMOS",
            "gate": "XREF_CH.MN_CH:vg",
            "drain": "XREF_CH.MN_CH:vd", 
            "source": "XREF_CH.MN_CH:vs",
            "bulk": "XREF_CH.MN_CH:vb"
        },
        "MP_BIAS": {
            "type": "PMOS",
            "gate": "XREF_CH.MP_BIAS:vg",
            "drain": "XREF_CH.MP_BIAS:vd",
            "source": "XREF_CH.MP_BIAS:vs", 
            "bulk": "XREF_CH.MP_BIAS:vb"
        },
        "MP_BIAS_REF": {
            "type": "PMOS",
            "gate": "XREF_CH.MP_BIAS_REF:vg",
            "drain": "XREF_CH.MP_BIAS_REF:vd",
            "source": "XREF_CH.MP_BIAS_REF:vs",
            "bulk": "XREF_CH.MP_BIAS_REF:vb"
        }
    }
    
    # Also get node voltages
    node_voltages = {
        "vref_in": "vref_in",
        "vref_master": "vref_master",
        "vref_channel": "vref_channel",
        "vbias_p": "XREF_CH.vbias_p"  # May need to check actual name
    }
    
    print(f"\nAvailable signals ({len(signal_names)}):")
    for sig in signal_names[:20]:  # Show first 20
        print(f"  - {sig}")
    if len(signal_names) > 20:
        print(f"  ... and {len(signal_names) - 20} more")
    
    # Try to find device voltages
    print("\n" + "="*70)
    print("Device Terminal Voltages")
    print("="*70)
    
    for dev_name, dev_info in devices.items():
        print(f"\n{dev_name} ({dev_info['type']}):")
        print("-" * 70)
        
        found = False
        for terminal, pattern in [("Gate", dev_info["gate"]), 
                                   ("Drain", dev_info["drain"]),
                                   ("Source", dev_info["source"]),
                                   ("Bulk", dev_info["bulk"])]:
            # Try exact match first
            if pattern in voltages:
                vals = voltages[pattern]
                if vals:
                    print(f"  {terminal:8s}: {vals[0]:8.4f} V (at vref_in = {get_vref_in_value(voltages, 0):.3f}V)")
                    if len(vals) > 1:
                        print(f"            : {vals[-1]:8.4f} V (at vref_in = {get_vref_in_value(voltages, -1):.3f}V)")
                    found = True
                continue
            
            # Try partial match
            for sig in signal_names:
                if pattern.split(':')[-1].lower() in sig.lower() and dev_name.split('_')[0] in sig:
                    if sig in voltages:
                        vals = voltages[sig]
                        if vals:
                            print(f"  {terminal:8s}: {vals[0]:8.4f} V (found as '{sig}')")
                            found = True
                            break
        
        if not found:
            print("  ⚠ Could not find terminal voltages in results")
    
    # Print node voltages
    print("\n" + "="*70)
    print("Node Voltages")
    print("="*70)
    for node_name, pattern in node_voltages.items():
        if pattern in voltages:
            vals = voltages[pattern]
            if vals:
                print(f"{node_name:15s}: {vals[0]:8.4f} V → {vals[-1]:8.4f} V (vref_in sweep)")
        else:
            # Try to find similar
            for sig in signal_names:
                if node_name.lower() in sig.lower():
                    if sig in voltages:
                        vals = voltages[sig]
                        if vals:
                            print(f"{node_name:15s}: {vals[0]:8.4f} V → {vals[-1]:8.4f} V (found as '{sig}')")
                    break
    
    return voltages

def get_vref_in_value(voltages, index):
    """Get vref_in value at given index"""
    for key in voltages:
        if 'vref_in' in key.lower() and not ':' in key:
            vals = voltages[key]
            if vals and abs(index) <= len(vals):
                return vals[index] if index >= 0 else vals[len(vals) + index]
    return 0.0

def main():
    if len(sys.argv) < 2:
        print("Usage: python extract_gds_voltages.py <results_dir>")
        print("Example: python extract_gds_voltages.py ../results/tb_refbuf_op/tb_refbuf_op.raw")
        sys.exit(1)
    
    results_dir = sys.argv[1]
    extract_device_voltages(results_dir)

if __name__ == "__main__":
    main()
