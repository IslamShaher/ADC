#!/usr/bin/env python3
"""Run differential SAR ADC (ideal behavioral, no transistors), then measure ENOB."""

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent

sys.path.insert(0, str(SYSTEM_DIR.parent / "scripts"))
try:
    from automate_ADC_simulation import run_command
except ImportError:
    def run_command(cmd, desc, timeout=60):
        print(f"  {desc}")
        r = subprocess.run(cmd, shell=True, timeout=timeout)
        return (r.returncode == 0, "")

VM_HOST = "root@192.168.1.16"
VM_PASSWORD = "elc411"
VM_HOSTKEY = "f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS = f"-hostkey {VM_HOSTKEY}"

TB_DIFF = SYSTEM_DIR / "netlists" / "tb_sar_diff_ideal.scs"
VA_DIFF = SYSTEM_DIR / "veriloga" / "sar_diff_ideal.va"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_diff_ideal"


def main():
    print("=" * 70)
    print("Differential SAR ADC (ideal, no transistors) — vdiff, compare with 0")
    print("=" * 70)

    content = TB_DIFF.read_text()
    content = content.replace('ahdl_include "../veriloga/sar_diff_ideal.va"',
                              'ahdl_include "/tmp/sar_diff/sar_diff_ideal.va"')

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_diff"', "mkdir", timeout=30)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{VA_DIFF}" {VM_HOST}:/tmp/sar_diff/', "Copy VA", timeout=30)
    # Write modified tb
    local_scs = SCRIPT_DIR / "_tb_sar_diff_vm.scs"
    local_scs.write_text(content)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_scs}" {VM_HOST}:/tmp/sar_diff/tb_sar_diff_ideal.scs', "Copy tb", timeout=30)
    try:
        local_scs.unlink()
    except Exception:
        pass

    print("\n[Running Spectre]")
    run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_diff && '
        'source /opt/cadence/setup.sh 2>/dev/null || true; '
        'cadence && timeout 300 spectre -format psfascii tb_sar_diff_ideal.scs > tb_sar_diff_ideal.log 2>&1; '
        'tail -25 tb_sar_diff_ideal.log"',
        "Spectre",
        timeout=320
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(
        f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_diff/tb_sar_diff_ideal.raw "{RESULTS_DIR}"',
        "Copy results",
        timeout=60
    )

    raw_dir = RESULTS_DIR / "tb_sar_diff_ideal.raw"
    if raw_dir.exists() and (raw_dir / "tran.tran").exists():
        print("\n[FFT/ENOB from Spectre]")
        subprocess.run([sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)],
                      timeout=60, cwd=str(SCRIPT_DIR))
    print("\n[Python behavioral verification - ideal diff SAR, no transistors]")
    subprocess.run([sys.executable, str(SCRIPT_DIR / "verify_sar_diff_ideal.py")], timeout=10, cwd=str(SCRIPT_DIR))
    print("\nDone.")
    return True


if __name__ == "__main__":
    main()
