#!/usr/bin/env python3
"""Run Spectre: ideal diff CDAC with Ron=5, Roff=100K. Report ENOB."""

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

TB = SYSTEM_DIR / "netlists" / "tb_sar_diff_ideal_switch.scs"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_diff_ideal_switch"

def main():
    content = TB.read_text()
    content = content.replace('ahdl_include "../veriloga/sar_diff_phase.va"', 'ahdl_include "/tmp/sar_sw/sar_diff_phase.va"')
    content = content.replace('ahdl_include "../veriloga/cdac_diff_ideal_switch.va"', 'ahdl_include "/tmp/sar_sw/cdac_diff_ideal_switch.va"')

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_sw"', "mkdir", 30)
    va1 = SYSTEM_DIR / "veriloga" / "sar_diff_phase.va"
    va2 = SYSTEM_DIR / "veriloga" / "cdac_diff_ideal_switch.va"
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{va1}" "{va2}" {VM_HOST}:/tmp/sar_sw/', "Copy VA", 30)
    local_scs = SCRIPT_DIR / "_tb_sw.scs"
    local_scs.write_text(content)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_scs}" {VM_HOST}:/tmp/sar_sw/tb_sar_diff_ideal_switch.scs', "Copy tb", 30)
    try: local_scs.unlink()
    except: pass

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_sw && source /opt/cadence/setup.sh 2>/dev/null; cadence && timeout 300 spectre -format psfascii tb_sar_diff_ideal_switch.scs > log 2>&1; tail -30 log"', "Spectre", 320)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_sw/tb_sar_diff_ideal_switch.raw "{RESULTS_DIR}"', "Copy", 90)

    if (RESULTS_DIR / "tb_sar_diff_ideal_switch.raw" / "tran.tran").exists():
        subprocess.run([sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)], timeout=60, cwd=str(SCRIPT_DIR))
    return 0

if __name__ == "__main__":
    sys.exit(main())
