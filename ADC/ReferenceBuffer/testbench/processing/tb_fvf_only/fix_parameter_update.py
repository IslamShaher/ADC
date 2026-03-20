#!/usr/bin/env python3
"""
Fix parameter update issue - use more robust replacement
"""

import re
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"

def update_params_robust(l, w, ib):
    """Update parameters using multiple strategies"""
    
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and ('w_pmos' in line or 'l_pmos' in line or 'ibias' in line):
            # Replace entire parameters line
            new_lines.append(f"    parameters w_pmos={w} l_pmos={l} ibias={ib}\n")
        else:
            new_lines.append(line)
    
    with open(FVF_CIR, 'w') as f:
        f.writelines(new_lines)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and 'w_pmos' in line and 'l_pmos' in line and 'ibias' in line:
            # Replace entire parameters line
            new_lines.append(f"parameters w_pmos={w} l_pmos={l} ibias={ib}\n")
        else:
            new_lines.append(line)
    
    with open(TB_SCS, 'w') as f:
        f.writelines(new_lines)
    
    print(f"Updated: l={l}, w={w}, ib={ib}")

def verify_params():
    """Verify parameters in files"""
    print("\nVerifying parameters:")
    print("-" * 70)
    
    # Check fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        for line in f:
            if 'parameters' in line and 'w_pmos' in line:
                print(f"fvf_only.cir: {line.strip()}")
                break
    
    # Check testbench
    with open(TB_SCS, 'r') as f:
        for line in f:
            if 'parameters' in line and 'w_pmos' in line and 'l_pmos' in line:
                print(f"tb_fvf_only.scs: {line.strip()}")
                break

if __name__ == "__main__":
    # Test with different values
    test_cases = [
        ("0.9u", "180u", "200u"),
        ("1.5u", "150u", "250u"),
        ("2.0u", "120u", "300u"),
    ]
    
    for l, w, ib in test_cases:
        print(f"\n{'='*70}")
        print(f"Testing: l={l}, w={w}, ib={ib}")
        update_params_robust(l, w, ib)
        verify_params()
