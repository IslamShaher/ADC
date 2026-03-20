#!/usr/bin/env python3
"""
Run FVF settling simulation with realistic CDAC switching
"""

import os
import subprocess
import sys
from pathlib import Path

# Add scripts directory to path
SCRIPT_DIR = Path(__file__).parent
PROCESSING_DIR = SCRIPT_DIR.parent
TESTBENCH_DIR = PROCESSING_DIR.parent
REFBUF_DIR = TESTBENCH_DIR.parent
ADC_DIR = REFBUF_DIR.parent
SCRIPTS_DIR = ADC_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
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
    return run_command(cmd, f"Copying {Path(local_file).name}", timeout=30)

def main():
    print("="*70)
    print("FVF Settling Simulation: Realistic CDAC Switching")
    print("="*70)
    
    # Paths - get workspace root
    SCRIPT_DIR = Path(__file__).parent
    PROCESSING_DIR = SCRIPT_DIR.parent
    TESTBENCH_DIR = PROCESSING_DIR.parent
    REFBUF_DIR = TESTBENCH_DIR.parent
    ADC_DIR = REFBUF_DIR.parent
    WORKSPACE_ROOT = ADC_DIR.parent
    
    FVF_CIR = REFBUF_DIR / "fvf_only.cir"
    TB_CDAC = TESTBENCH_DIR / "netlists" / "tb_fvf_settling_cdac.scs"
    RESULTS_DIR = TESTBENCH_DIR / "results" / "tb_fvf_settling_cdac"
    
    # Copy files to VM
    print("\n[Copying files to VM]")
    copy_to_vm(str(FVF_CIR), "/tmp/fvf_only.cir")
    copy_to_vm(str(TB_CDAC), "/tmp/tb_fvf_settling_cdac.scs")
    
    # Run simulation
    print("\n[Running simulation]")
    print("  Starting simulation (this may take 1-5 minutes)...")
    
    # Use same approach as run_fvf_simulation.py
    log_file = "/tmp/tb_fvf_settling_cdac.scs.log"
    cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp && source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true && cadence && timeout 600 spectre -format psfascii tb_fvf_settling_cdac.scs > {log_file} 2>&1; echo $? > /tmp/sim_status.txt; tail -50 {log_file}"'
    success, output = run_command(cmd, "Running Spectre simulation", timeout=600)
    
    if success:
        if "spectre completes" in output.lower() or "completed" in output.lower():
            print("  ✓ Simulation appears to have completed")
            result = True
        else:
            print("  ⚠️  Simulation may have issues, check log")
            result = False
    else:
        result = False
    
    if not result:
        print("✗ Simulation failed or incomplete")
        return False
    
    # Copy results
    print("\n[Copying results]")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    
    cmd = f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/tb_fvf_settling_cdac.raw "{RESULTS_DIR}"'
    run_command(cmd, "Copying simulation results", timeout=60)
    
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST}:/tmp/tb_fvf_settling_cdac.scs.log "{RESULTS_DIR}"'
    run_command(cmd, "Copying simulation log", timeout=30)
    
    print("\n[Processing results]")
    ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_settling.py"
    RAW_DIR = RESULTS_DIR / "tb_fvf_settling_cdac.raw"
    
    if RAW_DIR.exists():
        result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RAW_DIR)],
                              capture_output=True, text=True, timeout=60)
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
    
    print("\n✓ Simulation complete")
    return True

if __name__ == "__main__":
    main()
