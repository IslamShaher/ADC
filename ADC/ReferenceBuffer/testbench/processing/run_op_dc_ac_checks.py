#!/usr/bin/env python3
"""
Run OP, DC, and AC analyses for reference buffer and check specifications
"""

import os
import subprocess
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "scripts"))
from automate_ADC_simulation import run_command, copy_to_vm, run_simulation, copy_results_from_vm, VM_HOST, VM_PASSWORD, SSH_OPTS

# Testbenches to run
TESTBENCHES = [
    {
        "name": "OP",
        "netlist": "ADC/ReferenceBuffer/testbench/netlists/tb_refbuf_op.scs",
        "processor": "ADC/ReferenceBuffer/testbench/processing/tb_refbuf_op/analyze_op_sweep.py",
        "description": "Operating Point Analysis"
    },
    {
        "name": "DC",
        "netlist": "ADC/ReferenceBuffer/testbench/netlists/tb_refbuf_gain_dc_ac.scs",
        "processor": "ADC/ReferenceBuffer/testbench/processing/tb_refbuf_gain_dc_ac/analyze_refbuf_gain.py",
        "description": "DC Transfer Analysis"
    },
    {
        "name": "AC",
        "netlist": "ADC/ReferenceBuffer/testbench/netlists/tb_refbuf_gain_dc_ac.scs",
        "processor": "ADC/ReferenceBuffer/testbench/processing/tb_refbuf_gain_dc_ac/analyze_ac_gain.py",
        "description": "AC Gain and Bandwidth Analysis"
    }
]

# Reference buffer subcircuits to copy
SUBCIRCUITS = [
    "ADC/ReferenceBuffer/refbuf_master.cir",
    "ADC/ReferenceBuffer/refbuf_channel.cir"
]

def main():
    print("="*70)
    print("Reference Buffer: OP, DC, and AC Analysis")
    print("="*70)
    
    # Copy subcircuits to VM
    print("\n[Copying subcircuits to VM]")
    for subcircuit in SUBCIRCUITS:
        local_path = Path(subcircuit)
        if not local_path.exists():
            print(f"  ✗ Error: {subcircuit} not found!")
            return False
        
        vm_path = f"/tmp/{local_path.name}"
        cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_path.absolute()}" {VM_HOST}:{vm_path}'
        success, _ = run_command(cmd, f"Copying {local_path.name}", timeout=60)
        if not success:
            print(f"  ✗ Failed to copy {local_path.name}")
            return False
    
    # Run each testbench
    results = {}
    for tb in TESTBENCHES:
        print("\n" + "="*70)
        print(f"Running {tb['name']}: {tb['description']}")
        print("="*70)
        
        # Copy netlist to VM
        local_netlist = Path(tb['netlist'])
        if not local_netlist.exists():
            print(f"  ✗ Error: {local_netlist} not found!")
            continue
        
        vm_netlist = f"/tmp/{local_netlist.name}"
        if not copy_to_vm(str(local_netlist.absolute()), vm_netlist):
            print(f"  ✗ Failed to copy netlist")
            continue
        
        # Run simulation
        if not run_simulation(vm_netlist):
            print(f"  ✗ Simulation failed")
            continue
        
        # Copy results back
        netlist_name = local_netlist.stem
        results_dir = Path(f"ADC/ReferenceBuffer/testbench/results/{netlist_name}")
        results_dir.mkdir(parents=True, exist_ok=True)
        
        if not copy_results_from_vm(vm_netlist, str(results_dir)):
            print(f"  ✗ Failed to copy results")
            continue
        
        # Find the raw results directory
        local_results_dir = results_dir / f"{netlist_name}.raw"
        if not local_results_dir.exists():
            # Try alternative location
            local_results_dir = results_dir / "raw"
        
        # Process results
        processor = Path(tb['processor'])
        if processor.exists():
            print(f"\n[Processing {tb['name']} results]")
            cmd = f'python "{processor.absolute()}" "{local_results_dir}"'
            success, output = run_command(cmd, f"Processing {tb['name']}", timeout=120)
            if success:
                print(f"  ✓ Results processed")
                results[tb['name']] = output
            else:
                print(f"  ✗ Processing failed: {output[:200]}")
        else:
            print(f"  ⚠ Processor script not found: {processor}")
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    for tb_name, output in results.items():
        print(f"\n{tb_name} Results:")
        print("-" * 70)
        if output:
            # Print last 30 lines of output
            lines = output.split('\n')
            for line in lines[-30:]:
                print(line)
    
    return True

if __name__ == "__main__":
    main()
