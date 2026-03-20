#!/usr/bin/env python3
"""
Simple fix for M2 saturation - just update ibias and run once
Current: M2 margin = -0.0878 V (triode)
Fix: Increase ibias to increase VDS
"""

import re
from pathlib import Path

# Get workspace root (go up from script to workspace root)
SCRIPT_DIR = Path(__file__).parent  # tb_fvf_only
PROCESSING_DIR = SCRIPT_DIR.parent  # processing
TESTBENCH_DIR = PROCESSING_DIR.parent  # testbench
REFBUF_DIR = TESTBENCH_DIR.parent  # ReferenceBuffer
ADC_DIR = REFBUF_DIR.parent  # ADC
WORKSPACE_ROOT = ADC_DIR.parent  # circuit_agent

FVF_CIR = REFBUF_DIR / "fvf_only.cir"
TB_SCS = TESTBENCH_DIR / "netlists" / "tb_fvf_only.scs"

# Current: ibias=200u, M2 margin = -0.0485 V (still triode)
# Try: ibias=180u (reduce more)
NEW_IBIAS = "180u"

print("Fixing M2 saturation...")
print(f"Current ibias: 250u")
print(f"New ibias: {NEW_IBIAS}")

# Update fvf_only.cir
with open(FVF_CIR, 'r') as f:
    content = f.read()
content = re.sub(r'ibias=(\d+u)', f'ibias={NEW_IBIAS}', content)
with open(FVF_CIR, 'w') as f:
    f.write(content)

# Update testbench
with open(TB_SCS, 'r') as f:
    content = f.read()
content = re.sub(r'ibias=(\d+u)', f'ibias={NEW_IBIAS}', content)
with open(TB_SCS, 'w') as f:
    f.write(content)

print(f"✅ Updated ibias to {NEW_IBIAS}")
print("Run simulation to check M2 saturation")
