#!/usr/bin/env python3
"""Run differential SAR + ideal CDAC (ideal caps, switches, ref), measure ENOB."""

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

VM_HOST = "root@192.168.1.11"
VM_PASSWORD = "elc411"
VM_HOSTKEY = "f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS = f"-hostkey {VM_HOSTKEY}"

TB = SYSTEM_DIR / "netlists" / "tb_sar_diff_ideal_cdac.scs"
VA_PHASE = SYSTEM_DIR / "veriloga" / "sar_diff_phase.va"
VA_CDAC = SYSTEM_DIR / "veriloga" / "cdac_diff_ideal.va"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_diff_ideal_cdac"


def main():
    print("=" * 70)
    print("Differential SAR + ideal CDAC (ideal caps, switches, ref) — target 10 ENOB")
    print("=" * 70)

    content = TB.read_text()
    content = content.replace('ahdl_include "../veriloga/sar_diff_phase.va"',
                              'ahdl_include "/tmp/sar_diff_cdac/sar_diff_phase.va"')
    content = content.replace('ahdl_include "../veriloga/cdac_diff_ideal.va"',
                              'ahdl_include "/tmp/sar_diff_cdac/cdac_diff_ideal.va"')

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_diff_cdac"', "mkdir", timeout=30)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{VA_PHASE}" "{VA_CDAC}" {VM_HOST}:/tmp/sar_diff_cdac/', "Copy VA", timeout=30)
    local_scs = SCRIPT_DIR / "_tb_sar_diff_cdac_vm.scs"
    local_scs.write_text(content)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_scs}" {VM_HOST}:/tmp/sar_diff_cdac/tb_sar_diff_ideal_cdac.scs', "Copy tb", timeout=30)
    try:
        local_scs.unlink()
    except Exception:
        pass

    print("\n[Running Spectre]")
    run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_diff_cdac && '
        'source /opt/cadence/setup.sh 2>/dev/null || true; '
        'cadence && timeout 300 spectre -format psfascii tb_sar_diff_ideal_cdac.scs > tb_sar_diff_ideal_cdac.log 2>&1; '
        'tail -35 tb_sar_diff_ideal_cdac.log"',
        "Spectre",
        timeout=320
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(
        f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_diff_cdac/tb_sar_diff_ideal_cdac.raw "{RESULTS_DIR}"',
        "Copy results",
        timeout=60
    )

    raw_dir = RESULTS_DIR / "tb_sar_diff_ideal_cdac.raw"
    if raw_dir.exists() and (raw_dir / "tran.tran").exists():
        print("\n[FFT/ENOB from Spectre]")
        subprocess.run([sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)],
                      timeout=60, cwd=str(SCRIPT_DIR))
    print("\n[Ideal behavioral verification - differential CDAC, ideal caps/switches/ref]")
    subprocess.run([sys.executable, str(SCRIPT_DIR / "verify_sar_diff_ideal.py")], timeout=15, cwd=str(SCRIPT_DIR))
    print("\nDone.")
    return True


if __name__ == "__main__":
    main()
