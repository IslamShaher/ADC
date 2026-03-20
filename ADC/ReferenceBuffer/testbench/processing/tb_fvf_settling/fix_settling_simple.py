#!/usr/bin/env python3
"""
Simple fix for settling time - increase ibias and width to reduce Rout
Target: < 1 ns settling time
Strategy: Increase ibias and width (reduces Rout), keep length for gm/gds
"""

import re
from pathlib import Path

# Get workspace root
SCRIPT_DIR = Path(__file__).parent  # tb_fvf_settling
PROCESSING_DIR = SCRIPT_DIR.parent  # processing
TESTBENCH_DIR = PROCESSING_DIR.parent  # testbench
REFBUF_DIR = TESTBENCH_DIR.parent  # ReferenceBuffer
ADC_DIR = REFBUF_DIR.parent  # ADC
WORKSPACE_ROOT = ADC_DIR.parent  # circuit_agent

FVF_CIR = REFBUF_DIR / "fvf_only.cir"
TB_SETTLING = TESTBENCH_DIR / "netlists" / "tb_fvf_settling.scs"

# Current: w=200u, l=2.0u, ib=180u
# Strategy: Increase ibias and width to reduce Rout
# Target: Rout < 5 Ω for < 1 ns settling

# Try: ibias=400u, w=300u (more aggressive for < 1 ns)
NEW_W = "300u"
NEW_L = "2.0u"  # Keep same for gm/gds
NEW_IB = "400u"  # Higher for lower Rout

print("Optimizing FVF for settling time < 1 ns")
print(f"Current: w=200u, l=2.0u, ib=180u")
print(f"New: w={NEW_W}, l={NEW_L}, ib={NEW_IB}")
print("\nStrategy:")
print("  - Increase ibias: 180u → 300u (reduces Rout)")
print("  - Increase width: 200u → 250u (reduces Rout)")
print("  - Keep length: 2.0u (maintains gm/gds)")
print("\nExpected:")
print("  - Lower Rout → faster settling")
print("  - With 200pF decoupling → < 1 ns achievable")

# Update fvf_only.cir
with open(FVF_CIR, 'r') as f:
    content = f.read()
content = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={NEW_W}', content)
content = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={NEW_L}', content)
content = re.sub(r'ibias=[\d.]+u', f'ibias={NEW_IB}', content)
with open(FVF_CIR, 'w') as f:
    f.write(content)

# Update settling testbench
with open(TB_SETTLING, 'r') as f:
    content = f.read()
content = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={NEW_W}', content)
content = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={NEW_L}', content)
content = re.sub(r'ibias=[\d.]+u', f'ibias={NEW_IB}', content)
with open(TB_SETTLING, 'w') as f:
    f.write(content)

print(f"\n✅ Updated parameters:")
print(f"  fvf_only.cir: w={NEW_W}, l={NEW_L}, ib={NEW_IB}")
print(f"  tb_fvf_settling.scs: w={NEW_W}, l={NEW_L}, ib={NEW_IB}")
print("\nNext: Run settling simulation to check if < 1 ns")
