#!/usr/bin/env python3
"""Run Spectre: differential SAR + CDAC using analogLib vcres (vccs type=vcr). Optionally verify SAR till end."""

import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent

sys_path = str(SYSTEM_DIR.parent / "scripts")
import sys
sys.path.insert(0, sys_path)
try:
    from automate_ADC_simulation import run_command
except ImportError:
    def run_command(cmd, desc, timeout=60):
        r = subprocess.run(cmd, shell=True, timeout=timeout)
        return r.returncode == 0

VM_HOST, VM_PASSWORD = "root@192.168.1.11", "elc411"
SSH_OPTS = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"

TB = SYSTEM_DIR / "netlists" / "tb_sar_diff_vcres.scs"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_diff_vcres"
REMOTE_DIR = "/tmp/sar_vcres"


def main():
    # Build netlist with VM-local paths (all files in same dir)
    content = TB.read_text()
    content = content.replace('include "../cdac_12bit_diff_vcres.cir"', 'include "cdac_12bit_diff_vcres.cir"')
    content = content.replace('ahdl_include "../veriloga/sar_diff_phase.va"', 'ahdl_include "sar_diff_phase.va"')
    content = content.replace('ahdl_include "../veriloga/diff_sine_source_va.va"', 'ahdl_include "diff_sine_source_va.va"')

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p {REMOTE_DIR}"', "mkdir", 30)
    run_command(
        f'pscp -pw {VM_PASSWORD} {SSH_OPTS} '
        f'"{SYSTEM_DIR / "cdac_12bit_diff_vcres.cir"}" '
        f'"{SYSTEM_DIR / "veriloga" / "sar_diff_phase.va"}" '
        f'"{SYSTEM_DIR / "veriloga" / "diff_sine_source_va.va"}" '
        f'{VM_HOST}:{REMOTE_DIR}/',
        "Copy CDAC + SAR + VIN VA", 30
    )
    local_scs = SCRIPT_DIR / "_tb_vcres.scs"
    local_scs.write_text(content)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_scs}" {VM_HOST}:{REMOTE_DIR}/tb_sar_diff_vcres.scs', "Copy tb", 30)
    try:
        local_scs.unlink()
    except Exception:
        pass

    run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} '
        f'"cd {REMOTE_DIR} && source /opt/cadence/setup.sh 2>/dev/null; cadence && timeout 300 spectre -format psfascii tb_sar_diff_vcres.scs > log 2>&1; tail -40 log"',
        "Spectre (vcres CDAC)", 320
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:{REMOTE_DIR}/tb_sar_diff_vcres.raw "{RESULTS_DIR}"', "Copy results", 90)

    # Verify SAR till end (all cycles) on vcres results
    raw_dir = RESULTS_DIR / "tb_sar_diff_vcres.raw"
    if (raw_dir / "tran.tran").exists():
        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "verify_sar_ideal_switch.py"), str(RESULTS_DIR), "all"],
            timeout=120,
            cwd=str(SCRIPT_DIR)
        )
        subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)],
            timeout=60,
            cwd=str(SCRIPT_DIR)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
