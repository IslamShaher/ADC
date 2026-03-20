#!/usr/bin/env python3
"""
Automated ADC Simulation and Measurement Extraction
- Copies netlist to VM
- Runs Spectre simulation on VM
- Copies results back to Windows
- Organizes results in block/testbench/results/
- Processing scripts in block/testbench/processing/
Based on automate_PA_simulation.py pattern
"""

import os
import subprocess
import sys
import re
from pathlib import Path
import json
import time

# Try to import psf_utils if available
try:
    from psf_utils import PSF
    HAS_PSF = True
except ImportError:
    HAS_PSF = False
    print("Warning: psf_utils not available. Measurement extraction disabled.")

# Configuration
# NOTE: VM IP updated from 192.168.1.10 to 192.168.1.12
VM_HOST = "root@192.168.1.12"
VM_PASSWORD = "elc411"
VM_HOSTKEY = "f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS = f"-hostkey {VM_HOSTKEY}"

# Default netlist (can be overridden)
DEFAULT_NETLIST = "ADC/CDAC/testbench/netlists/tb_cdac_settling.scs"

# region agent log
_DEBUG_LOG_PATH = r"C:\Users\Eslam\Desktop\circuit_agent\.cursor\debug.log"
_DEBUG_RUN_ID = os.environ.get("ADC_DEBUG_RUN_ID", "pre")
def _dbg(hypothesisId: str, location: str, message: str, data=None, runId: str = "pre"):
    try:
        payload = {
            "id": f"log_{int(time.time()*1000)}_{os.getpid()}",
            "timestamp": int(time.time()*1000),
            "runId": runId if runId != "pre" else _DEBUG_RUN_ID,
            "hypothesisId": hypothesisId,
            "location": location,
            "message": message,
            "data": data or {},
        }
        with open(_DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass
# endregion

def run_command(cmd, description, timeout=300):
    """Run a command and return success status"""
    print(f"\n[{description}]")
    print(f"  Command: {cmd[:100]}...")  # Truncate long commands
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        # Debug logging (limit volume): only log the critical simulation/status commands
        if description in {"Running Spectre simulation", "Reading sim_status", "Checking results"}:
            _dbg(
                hypothesisId="H3",
                location="automate_ADC_simulation.py:run_command",
                message="Command executed",
                data={"description": description, "returncode": result.returncode, "cmd_head": cmd[:160]},
            )
        if result.returncode == 0:
            print(f"  ✓ Success")
            if result.stdout:
                print(f"  Output: {result.stdout[-500:]}")
            return True, result.stdout
        else:
            print(f"  ✗ Failed: {result.stderr[:500]}")
            return False, result.stderr
    except subprocess.TimeoutExpired:
        print(f"  ✗ Timeout")
        return False, "Timeout"
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False, str(e)

def copy_to_vm(local_file, vm_file):
    """Copy file to VM using plink"""
    print("\n" + "="*70)
    print("STEP 1: Copying Netlist to VM")
    print("="*70)
    
    if not os.path.exists(local_file):
        print(f"✗ Error: {local_file} not found!")
        return False
    
    cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/ADC"'
    run_command(cmd, "Creating VM directory", timeout=30)
    
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_file}" {VM_HOST}:{vm_file}'
    success, _ = run_command(cmd, f"Copying {os.path.basename(local_file)} to VM", timeout=60)
    return success

def run_simulation(vm_netlist):
    """Run simulation on VM"""
    print("\n" + "="*70)
    print("STEP 2: Running Simulation on VM")
    print("="*70)
    
    netlist_name = os.path.basename(vm_netlist)
    log_file = f"/tmp/{netlist_name}.log"
    results_dir = f"/tmp/{netlist_name.replace('.scs', '.raw')}"
    
    print(f"  Starting simulation (this may take 1-5 minutes)...")
    # NOTE: write the *numeric* exit status of spectre to /tmp/sim_status.txt
    cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp && source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true && cadence && timeout 600 spectre -format psfascii {vm_netlist} > {log_file} 2>&1; echo $? > /tmp/sim_status.txt; tail -50 {log_file}"'
    
    success, output = run_command(cmd, "Running Spectre simulation", timeout=600)

    # Debug: plink success != spectre success. We must read sim_status + detect spectre errors in log tail.
    status_cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cat /tmp/sim_status.txt 2>/dev/null || echo MISSING"'
    status_ok, status_out = run_command(status_cmd, "Reading sim_status", timeout=30)
    sim_status = (status_out or "").strip().splitlines()[-1] if status_ok and status_out else None
    try:
        sim_status_code = int(sim_status) if sim_status is not None and sim_status.isdigit() else None
    except Exception:
        sim_status_code = None
    err_flags = {
        "has_error_found": ("error found by spectre" in (output or "").lower()),
        "has_fatal": ("fatal" in (output or "").lower()),
        "has_sfe": ("sfe-" in (output or "").lower()),
    }
    _dbg(
        hypothesisId="H3",
        location="automate_ADC_simulation.py:run_simulation",
        message="Spectre run summary (plink rc + sim_status + error flags)",
        data={
            "vm_netlist": vm_netlist,
            "plink_success": success,
            "sim_status_txt": sim_status,
            "sim_status_code": sim_status_code,
            "results_dir": results_dir,
            "log_file": log_file,
            "output_tail_len": len(output or ""),
            "err_flags": err_flags,
        },
    )
    
    if success:
        # If we can read the numeric status, require success
        if sim_status_code is not None and sim_status_code != 0:
            print(f"  ✗ Spectre exit status indicates failure: {sim_status_code}")
            return False

        # If the log tail indicates errors / premature termination, treat as failure
        out_l = (output or "").lower()
        if "terminated prematurely" in out_l:
            print("  ✗ Spectre terminated prematurely (fatal error)")
            return False
        m_err = re.search(r"spectre completes with\\s+(\\d+)\\s+error", out_l)
        if m_err and int(m_err.group(1)) > 0:
            print(f"  ✗ Spectre reports errors: {m_err.group(1)}")
            return False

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
    print("\n" + "="*70)
    print("STEP 3: Copying Results from VM")
    print("="*70)
    
    netlist_name = os.path.basename(vm_netlist)
    vm_results_dir = f"/tmp/{netlist_name.replace('.scs', '.raw')}"
    vm_log_file = f"/tmp/{netlist_name}.log"
    
    # Create results directory if it doesn't exist
    os.makedirs(results_dir, exist_ok=True)
    
    # Copy results directory
    cmd = f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:{vm_results_dir} "{results_dir}/"'
    success1, _ = run_command(cmd, "Copying simulation results", timeout=120)
    
    # Copy log file
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST}:{vm_log_file} "{results_dir}/"'
    success2, _ = run_command(cmd, "Copying simulation log", timeout=30)

    # Debug: confirm key result artifact exists locally
    netlist_name = os.path.basename(vm_netlist)
    local_raw_dir = os.path.join(results_dir, netlist_name.replace(".scs", ".raw"))
    local_tran = os.path.join(local_raw_dir, "tran.tran")
    _dbg(
        hypothesisId="H3",
        location="automate_ADC_simulation.py:copy_results_from_vm",
        message="Local artifact check after copy",
        data={
            "results_dir": results_dir,
            "local_raw_dir_exists": os.path.isdir(local_raw_dir),
            "local_tran_exists": os.path.exists(local_tran),
            "local_tran_size": os.path.getsize(local_tran) if os.path.exists(local_tran) else None,
        },
    )
    
    return success1 or success2

def extract_measurements(results_dir, processing_dir):
    """Extract measurements from simulation results"""
    if not HAS_PSF:
        print("\n[STEP 4: Measurement Extraction]")
        print("  ⚠ psf_utils not available. Skipping measurement extraction.")
        print("  Results available in: " + results_dir)
        return False
    
    print("\n" + "="*70)
    print("STEP 4: Extracting Measurements")
    print("="*70)
    
    # Find PSF file in results directory
    psf_files = list(Path(results_dir).glob("*.psf"))
    if not psf_files:
        print("  ⚠ No PSF files found. Results may be in different format.")
        return False
    
    psf_file = psf_files[0]
    print(f"  Found PSF file: {psf_file}")
    
    try:
        psf = PSF(str(psf_file))
        print("  ✓ PSF file loaded")
        
        # Extract available signals
        signals = psf.get_signals()
        print(f"  Available signals: {len(signals)}")
        
        # Create processing directory
        os.makedirs(processing_dir, exist_ok=True)
        
        # Save signal list
        with open(os.path.join(processing_dir, "signals.txt"), "w") as f:
            for sig in signals:
                f.write(f"{sig}\n")
        
        # Extract measurements (customize based on testbench)
        measurements = {}
        # Add measurement extraction logic here
        
        # Save measurements
        with open(os.path.join(processing_dir, "measurements.txt"), "w") as f:
            for key, value in measurements.items():
                f.write(f"{key}: {value}\n")
        
        print(f"  ✓ Measurements saved to {processing_dir}")
        return True
    except Exception as e:
        print(f"  ✗ Error extracting measurements: {e}")
        return False

def main():
    """Main function"""
    print("="*70)
    print("ADC Simulation Automation")
    print("="*70)
    
    # Get netlist file from command line or use default
    if len(sys.argv) > 1:
        netlist_file = sys.argv[1]
    else:
        netlist_file = DEFAULT_NETLIST
    
    if not os.path.exists(netlist_file):
        print(f"✗ Error: Netlist file not found: {netlist_file}")
        print(f"Usage: {sys.argv[0]} [netlist_file.scs]")
        sys.exit(1)
    
    print(f"Netlist: {netlist_file}")
    
    # Determine block and testbench names from path
    # Expected: ADC/[Block]/testbench/netlists/[testbench].scs
    path_parts = Path(netlist_file).parts
    if len(path_parts) >= 4 and path_parts[0] == "ADC":
        block_name = path_parts[1]
        testbench_name = Path(netlist_file).stem  # filename without extension
    else:
        # Fallback: try to extract from path
        block_name = "Unknown"
        testbench_name = Path(netlist_file).stem
    
    # Setup paths
    netlist_name = os.path.basename(netlist_file)
    vm_netlist = f"/tmp/{netlist_name}"
    
    # Results and processing directories
    testbench_dir = os.path.dirname(os.path.dirname(netlist_file))  # Go up from netlists/
    results_dir = os.path.join(testbench_dir, "results", testbench_name)
    processing_dir = os.path.join(testbench_dir, "processing", testbench_name)
    
    print(f"Block: {block_name}")
    print(f"Testbench: {testbench_name}")
    print(f"Results will be saved to: {results_dir}")
    print(f"Processing will be saved to: {processing_dir}")
    
    # Step 1: Copy to VM
    if not copy_to_vm(netlist_file, vm_netlist):
        print("\n✗ Failed to copy netlist to VM")
        sys.exit(1)
    
    # Step 2: Run simulation
    if not run_simulation(vm_netlist):
        print("\n✗ Simulation failed")
        sys.exit(1)
    
    # Step 3: Copy results
    if not copy_results_from_vm(vm_netlist, results_dir):
        print("\n⚠ Failed to copy some results, but simulation may have completed")
    
    # Step 4: Extract measurements
    if os.path.exists(results_dir):
        extract_measurements(results_dir, processing_dir)
    
    print("\n" + "="*70)
    print("✓ Simulation Complete!")
    print("="*70)
    print(f"Results in: {results_dir}")
    print(f"Processing in: {processing_dir}")
    print(f"  - {netlist_name.replace('.scs', '.raw')}/ (simulation results)")
    print(f"  - {netlist_name}.log (simulation log)")

if __name__ == "__main__":
    main()
