#!/usr/bin/env python3
"""
Show G, D, S voltages for NMOS and PMOS devices
Calculated from vgs, vds and node voltages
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
print("Device Terminal Voltages: Gate (G), Drain (D), Source (S)")
print("="*70)
print("At vref_in = 0.75V (typical operating point)\n")

# Parse DC file
with open(dc_file, 'r') as f:
    content = f.read()

# Find the VALUE section
value_start = content.find("VALUE")
if value_start == -1:
    print("Error: VALUE section not found")
    exit(1)

value_section = content[value_start:]

# Extract data for vref_in = 0.75V (closest point)
# Find all sweep points
sweep_pattern = r'"dc"\s+([\d.]+)'
matches = list(re.finditer(sweep_pattern, value_section))

# Find closest to 0.75V
target_vref = 0.75
closest_match = None
closest_diff = float('inf')

for match in matches:
    vref_val = float(match.group(1))
    diff = abs(vref_val - target_vref)
    if diff < closest_diff:
        closest_diff = diff
        closest_match = match

if not closest_match:
    print("Error: Could not find sweep point")
    exit(1)

# Extract data after this point
start_pos = closest_match.end()
# Find next "dc" or end of section
next_dc = value_section.find('"dc"', start_pos)
if next_dc == -1:
    end_pos = value_section.find("END", start_pos)
else:
    end_pos = next_dc

data_block = value_section[start_pos:end_pos]

# Extract device parameters
def extract_param(pattern, text):
    match = re.search(pattern, text)
    if match:
        try:
            return float(match.group(1))
        except:
            return None
    return None

# Extract node voltages
vref_in = extract_param(r'"vref_in"\s+([\d.e+-]+)', data_block)
vref_master = extract_param(r'"vref_master"\s+([\d.e+-]+)', data_block)
vref_channel = extract_param(r'"vref_channel"\s+([\d.e+-]+)', data_block)

# Extract device parameters
mn_vgs = extract_param(r'"XREF_CH\.MN_CH:vgs"\s+([\d.e+-]+)', data_block)
mn_vds = extract_param(r'"XREF_CH\.MN_CH:vds"\s+([\d.e+-]+)', data_block)

mp_bias_vgs = extract_param(r'"XREF_CH\.MP_BIAS:vgs"\s+([\d.e+-]+)', data_block)
mp_bias_vds = extract_param(r'"XREF_CH\.MP_BIAS:vds"\s+([\d.e+-]+)', data_block)

mp_ref_vgs = extract_param(r'"XREF_CH\.MP_BIAS_REF:vgs"\s+([\d.e+-]+)', data_block)
mp_ref_vds = extract_param(r'"XREF_CH\.MP_BIAS_REF:vds"\s+([\d.e+-]+)', data_block)

print(f"Node Voltages (at vref_in = {vref_in:.3f}V):")
print(f"  vref_in     = {vref_in:.4f} V")
print(f"  vref_master = {vref_master:.4f} V")
print(f"  vref_channel = {vref_channel:.4f} V")
print()

# Calculate G, D, S for each device
print("="*70)
print("MN_CH (NMOS Source Follower):")
print("="*70)
print("Connections:")
print("  Gate (G)  = vref_master")
print("  Drain (D) = VDD = 1.0V")
print("  Source (S) = vref_channel")
print("  Bulk (B)  = VSS = 0.0V")
print()
if mn_vgs is not None and mn_vds is not None and vref_channel is not None:
    # For NMOS: vgs = vg - vs, vds = vd - vs
    # vg = vref_master, vs = vref_channel, vd = VDD
    vg_mn = vref_master
    vs_mn = vref_channel
    vd_mn = 1.0  # VDD
    vb_mn = 0.0  # VSS
    
    print(f"Terminal Voltages:")
    print(f"  VG (Gate)  = {vg_mn:.4f} V  (vref_master)")
    print(f"  VD (Drain) = {vd_mn:.4f} V  (VDD)")
    print(f"  VS (Source) = {vs_mn:.4f} V  (vref_channel)")
    print(f"  VB (Bulk)  = {vb_mn:.4f} V  (VSS)")
    print()
    print(f"Voltages (from simulation):")
    print(f"  VGS = {mn_vgs:.4f} V  (VG - VS = {vg_mn:.4f} - {vs_mn:.4f} = {vg_mn - vs_mn:.4f} V)")
    print(f"  VDS = {mn_vds:.4f} V  (VD - VS = {vd_mn:.4f} - {vs_mn:.4f} = {vd_mn - vs_mn:.4f} V)")
    print()
    print(f"⚠️  Problem: VDS = {mn_vds:.4f}V is VERY SMALL!")
    print(f"   Device is in triode region (needs VDS > VDSAT ≈ 0.05V)")

print()
print("="*70)
print("MP_BIAS (PMOS Current Source):")
print("="*70)
print("Connections:")
print("  Gate (G)  = vbias_p")
print("  Source (S) = VDD = 1.0V")
print("  Drain (D) = vref_channel")
print("  Bulk (B)  = VDD = 1.0V")
print()
if mp_bias_vgs is not None and mp_bias_vds is not None and vref_channel is not None:
    # For PMOS: vgs = vg - vs, vds = vd - vs
    # vs = VDD, vd = vref_channel
    # But for PMOS, we think in terms of VSD = VS - VD
    vs_mp = 1.0  # VDD
    vd_mp = vref_channel
    # vgs = vg - vs, so vg = vgs + vs
    vg_mp = mp_bias_vgs + vs_mp
    vb_mp = 1.0  # VDD
    
    print(f"Terminal Voltages:")
    print(f"  VG (Gate)  = {vg_mp:.4f} V  (vbias_p)")
    print(f"  VS (Source) = {vs_mp:.4f} V  (VDD)")
    print(f"  VD (Drain) = {vd_mp:.4f} V  (vref_channel)")
    print(f"  VB (Bulk)  = {vb_mp:.4f} V  (VDD)")
    print()
    print(f"Voltages (from simulation):")
    print(f"  VGS = {mp_bias_vgs:.4f} V  (VG - VS = {vg_mp:.4f} - {vs_mp:.4f} = {vg_mp - vs_mp:.4f} V)")
    print(f"  VDS = {mp_bias_vds:.4f} V  (VD - VS = {vd_mp:.4f} - {vs_mp:.4f} = {vd_mp - vs_mp:.4f} V)")
    print(f"  VSD = {vs_mp - vd_mp:.4f} V  (VS - VD, positive for PMOS)")
    print()
    if mp_bias_vds < 0:
        print(f"⚠️  Problem: VDS is negative ({mp_bias_vds:.4f}V)")
        print(f"   This means VD > VS, which is wrong for PMOS current source")
        print(f"   PMOS should have VS > VD (VSD > 0)")

print()
print("="*70)
print("MP_BIAS_REF (PMOS Diode-Connected):")
print("="*70)
print("Connections:")
print("  Gate (G)  = vbias_p (connected to drain)")
print("  Source (S) = VDD = 1.0V")
print("  Drain (D) = vbias_p (connected to gate)")
print("  Bulk (B)  = VDD = 1.0V")
print()
if mp_ref_vgs is not None and mp_ref_vds is not None:
    # Diode-connected: gate = drain = vbias_p
    vs_ref = 1.0  # VDD
    vd_ref = mp_ref_vgs + vs_ref  # vbias_p = vgs + vs
    vg_ref = vd_ref  # Diode-connected
    vb_ref = 1.0  # VDD
    
    print(f"Terminal Voltages:")
    print(f"  VG (Gate)  = {vg_ref:.4f} V  (vbias_p, diode-connected)")
    print(f"  VS (Source) = {vs_ref:.4f} V  (VDD)")
    print(f"  VD (Drain) = {vd_ref:.4f} V  (vbias_p, diode-connected)")
    print(f"  VB (Bulk)  = {vb_ref:.4f} V  (VDD)")
    print()
    print(f"Voltages (from simulation):")
    print(f"  VGS = {mp_ref_vgs:.4f} V  (VG - VS)")
    print(f"  VDS = {mp_ref_vds:.4f} V  (VD - VS)")
    print(f"  VSD = {vs_ref - vd_ref:.4f} V  (VS - VD)")

print()
print("="*70)
print("Summary")
print("="*70)
print("Key Issues:")
print("1. MN_CH: VDS = 0.0015V << VDSAT (device in triode)")
print("2. MP_BIAS: VDS is negative (wrong connection or biasing)")
print("3. Output (vref_channel) is stuck at ~0.999V (near VDD)")
print()
print("Root Cause: PMOS current source is pulling output to VDD,")
print("but NMOS source follower cannot pull it down (in triode).")
