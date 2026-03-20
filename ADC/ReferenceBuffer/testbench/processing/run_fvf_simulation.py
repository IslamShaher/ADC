#!/usr/bin/env python3
"""
Run FVF simulation: DC OP and AC analysis
"""

import os
import subprocess
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "scripts"))
from automate_ADC_simulation import run_command

# VM Configuration - Updated IP
VM_HOST = "root@192.168.1.5"
VM_PASSWORD = "elc411"
VM_HOSTKEY = "f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS = f"-hostkey {VM_HOSTKEY}"

def copy_to_vm(local_file, vm_file):
    """Copy file to VM using plink"""
    if not os.path.exists(local_file):
        print(f"✗ Error: {local_file} not found!")
        return False
    
    cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/ADC"'
    run_command(cmd, "Creating VM directory", timeout=30)
    
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_file}" {VM_HOST}:{vm_file}'
    success, _ = run_command(cmd, f"Copying {os.path.basename(local_file)} to VM", timeout=60)
    return success

def run_simulation(vm_netlist):
    """Run simulation on VM with updated IP"""
    netlist_name = os.path.basename(vm_netlist)
    log_file = f"/tmp/{netlist_name}.log"
    results_dir = f"/tmp/{netlist_name.replace('.scs', '.raw')}"
    
    print(f"  Starting simulation (this may take 1-5 minutes)...")
    cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp && source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true && cadence && timeout 600 spectre -format psfascii {vm_netlist} > {log_file} 2>&1; echo $? > /tmp/sim_status.txt; tail -50 {log_file}"'
    
    success, output = run_command(cmd, "Running Spectre simulation", timeout=600)
    
    if success:
        # Check if simulation completed
        if "spectre completes" in output.lower() or "completed" in output.lower():
            print("  ✓ Simulation appears to have completed")
            return True
        else:
            # Check if results directory exists
            check_cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "ls -ld {results_dir} 2>/dev/null"'
            check_success, check_output = run_command(check_cmd, "Checking results", timeout=30)
            if check_success and os.path.basename(results_dir) in check_output:
                print("  ✓ Results directory exists")
                return True
    
    return False

def copy_results_from_vm(vm_netlist, results_dir):
    """Copy results from VM to local results directory"""
    netlist_name = os.path.basename(vm_netlist)
    vm_results_dir = f"/tmp/{netlist_name.replace('.scs', '.raw')}"
    vm_log_file = f"/tmp/{netlist_name}.log"
    
    os.makedirs(results_dir, exist_ok=True)
    
    # Copy results directory
    cmd = f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:{vm_results_dir} "{results_dir}/"'
    success1, _ = run_command(cmd, "Copying simulation results", timeout=120)
    
    # Copy log file
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST}:{vm_log_file} "{results_dir}/"'
    success2, _ = run_command(cmd, "Copying simulation log", timeout=30)
    
    return success1 or success2

def main():
    print("="*70)
    print("FVF Simulation: DC OP and AC Analysis")
    print("="*70)
    
    # Copy subcircuit to VM
    subcircuit = Path("ADC/ReferenceBuffer/fvf_only.cir")
    if not subcircuit.exists():
        print(f"✗ Error: {subcircuit} not found!")
        return False
    
    print("\n[Copying subcircuit to VM]")
    vm_subcircuit = f"/tmp/{subcircuit.name}"
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{subcircuit.absolute()}" {VM_HOST}:{vm_subcircuit}'
    success, _ = run_command(cmd, f"Copying {subcircuit.name}", timeout=60)
    if not success:
        print(f"✗ Failed to copy subcircuit")
        return False
    if not success:
        print(f"✗ Failed to copy subcircuit")
        return False
    
    # Copy testbench to VM
    testbench = Path("ADC/ReferenceBuffer/testbench/netlists/tb_fvf_only.scs")
    if not testbench.exists():
        print(f"✗ Error: {testbench} not found!")
        return False
    
    print("\n[Copying testbench to VM]")
    vm_testbench = f"/tmp/{testbench.name}"
    if not copy_to_vm(str(testbench.absolute()), vm_testbench):
        print(f"✗ Failed to copy testbench")
        return False
    
    # Run simulation
    print("\n[Running simulation]")
    if not run_simulation(vm_testbench):
        print(f"✗ Simulation failed")
        return False
    
    # Copy results back
    print("\n[Copying results]")
    results_dir = Path("ADC/ReferenceBuffer/testbench/results/tb_fvf_only")
    results_dir.mkdir(parents=True, exist_ok=True)
    
    if not copy_results_from_vm(vm_testbench, str(results_dir)):
        print(f"✗ Failed to copy results")
        return False
    
    # Process results
    print("\n[Processing results]")
    processor = Path("ADC/ReferenceBuffer/testbench/processing/tb_fvf_only/analyze_fvf_op_dc_ac.py")
    if processor.exists():
        raw_dir = results_dir / f"{testbench.stem}.raw"
        if not raw_dir.exists():
            raw_dir = results_dir / "raw"
        
        cmd = f'python "{processor.absolute()}" "{raw_dir}"'
        success, output = run_command(cmd, "Processing FVF results", timeout=120)
        if success:
            print(f"✓ Results processed")
            if output:
                print("\n" + output[-500:])  # Print last 500 chars
        else:
            print(f"✗ Processing failed: {output[:200]}")
    else:
        print(f"⚠ Processor script not found: {processor}")
    
    return True

if __name__ == "__main__":
    main()
