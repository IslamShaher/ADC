#!/usr/bin/env python3
"""
Resimulate all CP/LF testbenches, even if specs are achieved.
Run on VM via run_cplf_simulation.py. Use this script to iterate over all netlists.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# (netlist_path, results_block) - block used for results path logic in run script
CPLF_NETLISTS = [
    ("PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs", "ChargePump"),
    ("PLL/LoopFilter/testbench/netlists/tb_lf_transfer.scs", "LoopFilter"),
    ("PLL/ChargePump/testbench/netlists/tb_cp_output_impedance.scs", "ChargePump"),
    ("PLL/ChargePump/testbench/netlists/tb_cp_current_match.scs", "ChargePump"),
    ("PLL/ChargePump/testbench/netlists/tb_cp_deadzone.scs", "ChargePump"),
    ("PLL/ChargePump/testbench/netlists/tb_cp_noise.scs", "ChargePump"),
    ("PLL/LoopFilter/testbench/netlists/tb_lf_noise.scs", "LoopFilter"),
    ("PLL/LoopFilter/testbench/netlists/tb_lf_kvco_sensitivity.scs", "LoopFilter"),
    ("PLL/testbench/netlists/tb_cplf_integrated.scs", "PLL"),
]


def main():
    dry_run = "--dry-run" in sys.argv
    if dry_run:
        print("DRY RUN - will not execute simulations")
        print()
    for netlist_rel, block in CPLF_NETLISTS:
        netlist = ROOT / netlist_rel
        if not netlist.exists():
            print(f"SKIP {netlist_rel} (not found)")
            continue
        print("=" * 60)
        print(f"Resimulate: {netlist.name}")
        print("=" * 60)
        if dry_run:
            print(f"  Would run: python run_cplf_simulation.py {netlist_rel}")
            continue
        ret = subprocess.call(
            [sys.executable, str(ROOT / "PLL/scripts/run_cplf_simulation.py"), str(netlist_rel)],
            cwd=str(ROOT),
        )
        if ret != 0:
            print(f"FAILED {netlist.name} (exit {ret})")
            if "--stop-on-fail" in sys.argv:
                return ret
        else:
            print(f"OK {netlist.name}")
        print()
    print("Resimulation complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
