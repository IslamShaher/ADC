#!/usr/bin/env python3
"""
Debug script to verify parameters are actually being updated
"""

import re
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"

def check_current_params():
    """Check current parameters in files"""
    print("Current parameters in files:")
    print("-" * 70)
    
    # Check fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        content = f.read()
        match = re.search(r'parameters\s+w_pmos=([\d.]+u)\s+l_pmos=([\d.]+u)\s+ibias=([\d.]+u)', content)
        if match:
            print(f"fvf_only.cir: w={match.group(1)}, l={match.group(2)}, ib={match.group(3)}")
        else:
            print("fvf_only.cir: Pattern not found!")
            # Try alternative pattern
            match2 = re.search(r'parameters.*?w_pmos=([\d.]+u).*?l_pmos=([\d.]+u).*?ibias=([\d.]+u)', content, re.DOTALL)
            if match2:
                print(f"  (Alternative match): w={match2.group(1)}, l={match2.group(2)}, ib={match2.group(3)}")
    
    # Check testbench
    with open(TB_SCS, 'r') as f:
        content = f.read()
        match = re.search(r'parameters.*?w_pmos=([\d.]+u).*?l_pmos=([\d.]+u).*?ibias=([\d.]+u)', content, re.DOTALL)
        if match:
            print(f"tb_fvf_only.scs: w={match.group(1)}, l={match.group(2)}, ib={match.group(3)}")
        else:
            print("tb_fvf_only.scs: Pattern not found!")

def test_update(l, w, ib):
    """Test updating parameters"""
    print(f"\nTesting update: l={l}, w={w}, ib={ib}")
    print("-" * 70)
    
    # Update fvf_only.cir with more flexible regex
    with open(FVF_CIR, 'r') as f:
        content = f.read()
    
    # Try multiple patterns
    patterns = [
        (r'parameters\s+w_pmos=[\d.]+u\s+l_pmos=[\d.]+u\s+ibias=[\d.]+u', 
         f'parameters w_pmos={w} l_pmos={l} ibias={ib}'),
        (r'parameters\s+l_pmos=[\d.]+u\s+w_pmos=[\d.]+u\s+ibias=[\d.]+u',
         f'parameters l_pmos={l} w_pmos={w} ibias={ib}'),
        (r'w_pmos=[\d.]+u', f'w_pmos={w}'),
        (r'l_pmos=[\d.]+u', f'l_pmos={l}'),
        (r'ibias=[\d.]+u', f'ibias={ib}'),
    ]
    
    for pattern, replacement in patterns:
        if re.search(pattern, content):
            content = re.sub(pattern, replacement, content)
            print(f"  Matched pattern: {pattern}")
            break
    
    with open(FVF_CIR, 'w') as f:
        f.write(content)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        content = f.read()
    
    for pattern, replacement in patterns:
        if re.search(pattern, content):
            content = re.sub(pattern, replacement, content)
            break
    
    with open(TB_SCS, 'w') as f:
        f.write(content)
    
    # Verify
    check_current_params()

if __name__ == "__main__":
    print("="*70)
    print("Parameter Update Debug")
    print("="*70)
    
    check_current_params()
    
    # Test update
    test_update("1.5u", "200u", "250u")
    
    # Check again
    print("\nAfter update:")
    check_current_params()
