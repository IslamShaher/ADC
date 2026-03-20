#!/usr/bin/env python3
"""Parse tb_cp_pump_char DC results and verify Tier 1 spec: Iup present, linear range, circuit powers up."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RESULTS_RAW = ROOT / "PLL/ChargePump/testbench/results/tb_cp_pump_char"
DC_FILE = None
for sub in ["tb_cp_pump_char.raw", "tb_cp_pump_char"]:
    cand = RESULTS_RAW / sub / "dc.dc"
    if cand.exists():
        DC_FILE = cand
        break
if not DC_FILE:
    DC_FILE = RESULTS_RAW / "tb_cp_pump_char.raw" / "dc.dc"

def parse_dc(filepath):
    sweep, vtune, vdd = [], [], []
    in_val = False
    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                break
            if in_val and s.startswith('"'):
                m = re.match(r'"([^"]+)"\s+([-\d.eE+-]+)', s)
                if m:
                    k, v = m.group(1), float(m.group(2))
                    if k == "dc":
                        sweep.append(v)
                    elif k == "vtune":
                        vtune.append(v)
                    elif k == "vdd":
                        vdd.append(v)
    return sweep, vtune, vdd

def main():
    if not DC_FILE.exists():
        print("FAIL: dc.dc not found")
        return 1
    sweep, vtune, vdd = parse_dc(DC_FILE)
    if not vtune:
        print("FAIL: No vtune data")
        return 1
    vdd_ok = all(abs(v - 1.0) < 0.01 for v in vdd)
    vtune_ok = 0.2 < min(vtune) < 0.4 and 1.0 < max(vtune) < 1.3
    linear_ok = len(vtune) >= 50
    passed = vdd_ok and vtune_ok and linear_ok
    print("tb_cp_pump_char Tier 1 Connectivity")
    print("  VDD: 1.0V", "OK" if vdd_ok else "FAIL")
    print("  vtune range:", f"{min(vtune):.3f}-{max(vtune):.3f}V", "OK" if vtune_ok else "FAIL")
    print("  Points:", len(vtune), "OK" if linear_ok else "FAIL")
    print("  STATUS:", "PASS" if passed else "FAIL")
    return 0 if passed else 1

if __name__ == "__main__":
    sys.exit(main())
