#!/usr/bin/env python3
"""
Run CP/LF simulation on VM - same flow as ADC (automate_ADC_simulation.py).
Copies netlist + circuit files to VM, runs Spectre, copies results back.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ADC" / "scripts"))
import automate_ADC_simulation as adc_mod
adc_mod.VM_HOST = "root@192.168.1.16"
from automate_ADC_simulation import (
    copy_to_vm,
    run_simulation,
    copy_results_from_vm,
    extract_measurements,
)
adc_mod.VM_HOST = "root@192.168.1.16"

# Circuit files to copy when testbench uses include (stem -> circuit paths)
# Files are copied to /tmp/ alongside the netlist so include "filename.scs" works
CIRCUIT_FILES = {
    "tb_lf_kvco_sensitivity": ["PLL/LoopFilter/circuit/lf_passive.scs"],
    "tb_cplf_integrated": ["PLL/LoopFilter/circuit/lf_passive.scs"],
}

DEFAULT_NETLIST = "PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs"


def main():
    netlist_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_NETLIST
    netlist_path = Path(netlist_file)
    if not netlist_path.is_absolute():
        netlist_path = ROOT / netlist_file

    if not netlist_path.exists():
        print(f"Error: {netlist_path} not found")
        print("Usage: python run_cplf_simulation.py [netlist.scs]")
        sys.exit(1)

    testbench_name = netlist_path.stem
    testbench_dir = netlist_path.parent.parent
    results_dir = testbench_dir / "results" / testbench_name
    processing_dir = testbench_dir / "processing" / testbench_name
    vm_netlist = f"/tmp/{netlist_path.name}"

    print("=" * 70)
    print("PLL CP/LF Simulation")
    print("=" * 70)
    print(f"Netlist: {netlist_path}")
    print(f"Results: {results_dir}")
    print()

    if not copy_to_vm(str(netlist_path), vm_netlist):
        sys.exit(1)

    # Copy circuit files if this testbench uses them
    from automate_ADC_simulation import run_command
    circuits = CIRCUIT_FILES.get(testbench_name, [])
    for circ in circuits:
        cp = ROOT / circ
        if cp.exists():
            run_command(
                f'pscp -pw {adc_mod.VM_PASSWORD} {adc_mod.SSH_OPTS} "{cp}" {adc_mod.VM_HOST}:/tmp/',
                f"Copy {cp.name}",
                timeout=30,
            )
        else:
            print(f"  Warning: circuit {circ} not found, include may fail")

    if not run_simulation(vm_netlist):
        sys.exit(1)
    copy_results_from_vm(vm_netlist, str(results_dir))
    extract_measurements(str(results_dir), str(processing_dir))

    print()
    print("=" * 70)
    print("Done")
    print("=" * 70)
    print(f"Results: {results_dir}")


if __name__ == "__main__":
    main()
