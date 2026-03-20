#!/usr/bin/env python3
"""
Run SAR ADC with reference buffer + CDAC simulation (128 samples).
fs set in testbench (e.g. 50 MS/s -> 2.56 us). Copies netlists to VM, runs Spectre, copies results.
"""

import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent
ADC_DIR = SYSTEM_DIR.parent
WORKSPACE_ROOT = ADC_DIR.parent
REFBUF_DIR = ADC_DIR / "ReferenceBuffer"

SCRIPTS_DIR = ADC_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
try:
    from automate_ADC_simulation import run_command
except ImportError:
    def run_command(cmd, desc, timeout=60):
        print(f"  {desc}")
        r = subprocess.run(cmd, shell=True, timeout=timeout)
        return (r.returncode == 0, "")

VM_HOST = "root@192.168.1.11"
VM_PASSWORD = "elc411"
VM_HOSTKEY = "f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS = f"-hostkey {VM_HOSTKEY}"

TB_SCS = SYSTEM_DIR / "netlists" / "tb_sar_refbuf_fft.scs"
FVF_CIR = REFBUF_DIR / "fvf_only.cir"
CDAC_CIR = SYSTEM_DIR / "cdac_12bit_se.cir"
VA_FILE = SYSTEM_DIR / "veriloga" / "sar_phase_and_logic.va"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_refbuf_fft"


def copy_to_vm(local_path, vm_path):
    if not local_path.exists():
        print(f"  Error: {local_path} not found")
        return False
    cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_fft"'
    run_command(cmd, "mkdir VM dir", timeout=30)
    cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_path}" {VM_HOST}:{vm_path}'
    return run_command(cmd, f"Copy {local_path.name}", timeout=30)


def main():
    print("=" * 70)
    print("SAR ADC + Ref Buffer + CDAC — FFT simulation (128 samples, fs from tb)")
    print("=" * 70)

    # Build VM-ready netlist with /tmp paths
    vm_scs = "/tmp/sar_fft/tb_sar_refbuf_fft.scs"
    content = (TB_SCS).read_text()
    content = content.replace(
        'include "../../ReferenceBuffer/fvf_only.cir"',
        'include "/tmp/sar_fft/fvf_only.cir"'
    )
    content = content.replace(
        'include "../cdac_12bit_se.cir"',
        'include "/tmp/sar_fft/cdac_12bit_se.cir"'
    )
    content = content.replace(
        'ahdl_include "../veriloga/sar_phase_and_logic.va"',
        'ahdl_include "/tmp/sar_fft/sar_phase_and_logic.va"'
    )

    # Write VM netlist to a temp file and copy
    local_vm_scs = SCRIPT_DIR / "_tb_sar_refbuf_fft_vm.scs"
    local_vm_scs.write_text(content)

    print("\n[Copying files to VM]")
    copy_to_vm(FVF_CIR, "/tmp/sar_fft/fvf_only.cir")
    copy_to_vm(CDAC_CIR, "/tmp/sar_fft/cdac_12bit_se.cir")
    copy_to_vm(VA_FILE, "/tmp/sar_fft/sar_phase_and_logic.va")
    copy_to_vm(local_vm_scs, vm_scs)
    try:
        local_vm_scs.unlink()
    except Exception:
        pass

    print("\n[Running Spectre]")
    log_file = "/tmp/sar_fft/tb_sar_refbuf_fft.scs.log"
    cmd = (
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_fft && '
        'source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true; '
        f'cadence && timeout 900 spectre -format psfascii tb_sar_refbuf_fft.scs > {log_file} 2>&1; '
        'echo $? > /tmp/sim_status.txt; tail -80 ' + log_file + '"'
    )
    success, output = run_command(cmd, "Spectre transient 1.28 us", timeout=920)

    if not success:
        print("  Simulation command failed")
        return False
    if "spectre completes" not in output.lower() and "completed" not in output.lower():
        print("  Warning: check log for completion")

    print("\n[Copying results]")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(
        f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_fft/tb_sar_refbuf_fft.raw "{RESULTS_DIR}"',
        "Copy .raw",
        timeout=120
    )
    run_command(
        f'pscp -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST}:{log_file} "{RESULTS_DIR}"',
        "Copy log",
        timeout=30
    )

    # Run waveform analysis first (debug phases, sample_sw, codes)
    raw_dir = RESULTS_DIR / "tb_sar_refbuf_fft.raw"
    analyze_wv = SCRIPT_DIR / "analyze_sar_waveforms.py"
    if raw_dir.exists() and analyze_wv.exists():
        print("\n[Waveform analysis / debug]")
        subprocess.run([sys.executable, str(analyze_wv), str(RESULTS_DIR), "--plot"], timeout=60)
    # Run FFT/ENOB analysis if results exist
    analyze_fft = SCRIPT_DIR / "analyze_sar_fft_enob.py"
    if raw_dir.exists() and analyze_fft.exists():
        print("\n[FFT/ENOB analysis]")
        subprocess.run([sys.executable, str(analyze_fft), str(RESULTS_DIR)], timeout=60)
    # Run per-conversion decision analysis (ideal vs actual bits)
    analyze_dec = SCRIPT_DIR / "analyze_sar_decisions.py"
    if raw_dir.exists() and analyze_dec.exists():
        print("\n[Decision analysis]")
        subprocess.run([sys.executable, str(analyze_dec), str(RESULTS_DIR)], timeout=60)

    print("\nDone.")
    return True


if __name__ == "__main__":
    main()
