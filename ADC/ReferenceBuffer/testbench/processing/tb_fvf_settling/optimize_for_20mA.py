#!/usr/bin/env python3
"""
Optimize FVF to handle 20mA load for < 1 ns settling
Strategy: Significantly increase width and bias current
"""

import re
from pathlib import Path

# Get workspace root
SCRIPT_DIR = Path(__file__).parent
PROCESSING_DIR = SCRIPT_DIR.parent
TESTBENCH_DIR = PROCESSING_DIR.parent
REFBUF_DIR = TESTBENCH_DIR.parent
ADC_DIR = REFBUF_DIR.parent
WORKSPACE_ROOT = ADC_DIR.parent

FVF_CIR = REFBUF_DIR / "fvf_only.cir"
TB_SETTLING = TESTBENCH_DIR / "netlists" / "tb_fvf_settling.scs"

# Current: w=300u, l=2.0u, ib=400u (cannot handle 20mA)
# Target: w=600u, l=2.0u, ib=1.2m (can source 20mA)
NEW_W = "600u"
NEW_L = "2.0u"
NEW_IB = "1.2m"

print("Optimizing FVF to handle 20mA load")
print(f"Current: w=300u, l=2.0u, ib=400u (cannot handle 20mA)")
print(f"New: w={NEW_W}, l={NEW_L}, ib={NEW_IB}")
print("\nStrategy:")
print("  - Increase width: 300u → 600u (2× for higher current drive)")
print("  - Increase bias: 400u → 1.2m (3× for lower Rout)")
print("  - Keep length: 2.0u (maintains gm/gds)")
print("\nExpected:")
print("  - Can source 20mA load")
print("  - Lower Rout (~1-2 Ω)")
print("  - Faster settling (< 1 ns)")

# Update fvf_only.cir
with open(FVF_CIR, 'r') as f:
    content = f.read()
content = re.sub(r'w_pmos=[\d.]+[um]', f'w_pmos={NEW_W}', content)
content = re.sub(r'l_pmos=[\d.]+[um]', f'l_pmos={NEW_L}', content)
content = re.sub(r'ibias=[\d.]+[um]', f'ibias={NEW_IB}', content)
with open(FVF_CIR, 'w') as f:
    f.write(content)

# Update settling testbench
with open(TB_SETTLING, 'r') as f:
    content = f.read()
content = re.sub(r'w_pmos=[\d.]+[um]', f'w_pmos={NEW_W}', content)
content = re.sub(r'l_pmos=[\d.]+[um]', f'l_pmos={NEW_L}', content)
content = re.sub(r'ibias=[\d.]+[um]', f'ibias={NEW_IB}', content)
with open(TB_SETTLING, 'w') as f:
    f.write(content)

print(f"\n✅ Updated parameters:")
print(f"  fvf_only.cir: w={NEW_W}, l={NEW_L}, ib={NEW_IB}")
print(f"  tb_fvf_settling.scs: w={NEW_W}, l={NEW_L}, ib={NEW_IB}")
print("\nNext: Run settling simulation to verify < 1 ns")
