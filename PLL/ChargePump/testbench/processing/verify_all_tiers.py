#!/usr/bin/env python3
"""Run all Tier 1–4 CP/LF spec verification scripts and report overall status."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

def run(name, script):
    proc = subprocess.run([sys.executable, str(ROOT / script)], capture_output=True, text=True, cwd=ROOT)
    print(proc.stdout)
    return proc.returncode == 0

def main():
    results = []
    results.append(("Tier 1", run("Tier 1", "ChargePump/testbench/processing/verify_tier1_specs.py")))
    results.append(("Tier 2", run("Tier 2", "ChargePump/testbench/processing/verify_tier2_specs.py")))
    results.append(("Tier 3", run("Tier 3", "ChargePump/testbench/processing/verify_tier3_specs.py")))
    results.append(("Tier 4", run("Tier 4", "ChargePump/testbench/processing/verify_tier4_specs.py")))
    results.append(("Freq slopes & poles/zeros", run("Freq", "ChargePump/testbench/processing/verify_freq_response_slopes.py")))

    print("=" * 60)
    print("CP/LF All Tiers Summary")
    print("=" * 60)
    for tier, ok in results:
        print(f"  {tier}: {'PASS' if ok else 'FAIL'}")
    all_ok = all(r[1] for r in results)
    print("=" * 60)
    print("Overall:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())
