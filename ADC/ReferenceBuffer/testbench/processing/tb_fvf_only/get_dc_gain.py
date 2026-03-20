#!/usr/bin/env python3
"""Quick script to extract DC gain"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from analyze_fvf_op_dc_ac import analyze_dc_op

results_dir = Path("ADC/ReferenceBuffer/testbench/results/tb_fvf_only/tb_fvf_only.raw")

if not results_dir.exists():
    print("Results directory not found")
    sys.exit(1)

all_ok, closest = analyze_dc_op(results_dir)

vout = closest.get('vout')
vin = closest.get('dc')

if vout is not None and vin is not None and vin > 0:
    dc_gain = vout / vin
    print(f"DC Gain: {dc_gain:.4f} V/V")
    print(f"VIN: {vin:.4f} V")
    print(f"VOUT: {vout:.4f} V")
else:
    print("Could not extract DC gain")
    print(f"VOUT: {vout}")
    print(f"VIN: {vin}")
