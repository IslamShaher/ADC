#!/usr/bin/env python3
"""Check VOUT at specific VIN value"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from find_vin_for_vout import parse_psf_ascii_dc

if len(sys.argv) < 3:
    print("Usage: check_vout_at_vin.py <results_dir> <vin_value>")
    sys.exit(1)

results_dir = Path(sys.argv[1])
target_vin = float(sys.argv[2])
dc_file = results_dir / "dc.dc"

sweep_points = parse_psf_ascii_dc(dc_file)
closest = None
min_diff = float('inf')

for p in sweep_points:
    vin = p.get('vin', p.get('dc', 0))
    vout = p.get('vout', 0)
    diff = abs(vin - target_vin)
    if diff < min_diff:
        min_diff = diff
        closest = (vin, vout)

if closest:
    print(f"At VIN = {closest[0]:.4f}V: VOUT = {closest[1]:.4f}V")
    print(f"Target: 0.7V ± 30mV (0.67V to 0.73V)")
    if 0.67 <= closest[1] <= 0.73:
        print("✅ VOUT within target range!")
    else:
        print(f"❌ VOUT outside range (error: {abs(closest[1] - 0.7)*1000:.1f} mV)")
