#!/usr/bin/env python3
"""
Fix VDS biasing issues in FVF circuit
Analyze current operating point and suggest fixes
"""

import sys
from pathlib import Path

def analyze_and_fix():
    """Analyze current biasing and suggest parameter changes"""
    
    print("="*70)
    print("FVF VDS Biasing Analysis and Fix")
    print("="*70)
    
    print("\nCurrent Issues:")
    print("-" * 70)
    print("M2 (PMOS Source Follower):")
    print("  - VDS = -0.0242 V (too small!)")
    print("  - VDSAT = -0.1279 V")
    print("  - Margin = 0.1037 V (barely in saturation)")
    print("  - gm/gds = 0.25 (should be > 10)")
    print("  - gds = 741.60 μS (very high!)")
    print("\n  Problem: M2 has insufficient VDS, causing high gds and low gain")
    
    print("\nM3 (PMOS Device):")
    print("  - VDS = -0.3072 V (OK)")
    print("  - VDSAT = -0.0804 V")
    print("  - Margin = 0.2268 V (good)")
    print("  - gm/gds = 62.41 (good)")
    print("  - M3 is properly biased ✓")
    
    print("\n" + "="*70)
    print("Root Cause Analysis")
    print("="*70)
    print("""
The FVF circuit has M2 as a PMOS source follower:
- M2: Gate=VIN, Source=VOUT, Drain=node Y
- IBIAS: Pulls node Y down to VSS
- M3: Provides feedback from node Y to VOUT

Current problem:
- VOUT ≈ 1.19V (too high, close to VDD=1.5V)
- VY (M2 drain) ≈ VOUT - VDS ≈ 1.19 - 0.024 = 1.166V
- M2 has very small VDS (only 0.024V), causing high gds

To fix:
1. Increase bias current (ibias) - this will:
   - Increase voltage drop across M2
   - Increase VDS for M2
   - Reduce gds
   - Improve gm/gds ratio

2. Adjust device sizes if needed
""")
    
    print("="*70)
    print("Recommended Fixes")
    print("="*70)
    
    print("\nOption 1: Increase Bias Current (Recommended)")
    print("-" * 70)
    print("Current: ibias = 20 μA")
    print("Try: ibias = 100 μA (5× increase)")
    print("\nExpected improvements:")
    print("  - M2 VDS will increase (more voltage drop)")
    print("  - M2 gds will decrease")
    print("  - M2 gm/gds ratio will improve (> 10)")
    print("  - AC gain will improve (closer to 1.0)")
    
    print("\nOption 2: Increase M2 Width")
    print("-" * 70)
    print("Current: w_pmos = 45u")
    print("Try: w_pmos = 90u (2× increase)")
    print("\nThis will:")
    print("  - Increase M2's current drive")
    print("  - May help with VDS distribution")
    
    print("\nOption 3: Combined Approach")
    print("-" * 70)
    print("  - ibias = 100 μA (5×)")
    print("  - w_pmos = 90u (2×)")
    print("\nThis provides maximum improvement")
    
    print("\n" + "="*70)
    print("Implementation")
    print("="*70)
    print("\nUpdating fvf_only.cir and tb_fvf_only.scs with:")
    print("  - ibias: 20u → 100u")
    print("  - w_pmos: 45u → 90u (optional, try ibias first)")
    
    return {
        'ibias_new': 100e-6,  # 100 μA
        'w_pmos_new': 90e-6,   # 90 μm (optional)
        'l_pmos': 0.6e-6       # Keep same
    }

if __name__ == "__main__":
    fixes = analyze_and_fix()
    print(f"\n\nNew parameters: {fixes}")
