#!/usr/bin/env python3
"""Optimize SAR ADC with transistor CDAC for best ENOBfs.
   Sweeps cu, fs, switch sizing; runs Spectre and reports ENOBfs."""

import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent
TB_SCS = SYSTEM_DIR / "netlists" / "tb_sar_ideal_ref.scs"
CDAC_CIR = SYSTEM_DIR / "cdac_12bit_se.cir"
VA_FILE = SYSTEM_DIR / "veriloga" / "sar_phase_and_logic.va"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_ideal_ref"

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


def run_one(cu, fs, w_sw_n, w_sw_p, vin_amp=0.45):
    """Run one sim, return ENOB from analysis output."""
    content = TB_SCS.read_text()
    fin = f"11.0/128.0*{fs}"
    content = re.sub(
        r"parameters vdd=.*\nparameters vin_amp=.* cu=.* vcm=.* vref_ideal=0.9",
        f"parameters vdd=1.0 vss=0.0 fs={fs} fin={fin}\n"
        f"parameters vin_amp={vin_amp} vin_dc=0.5 cu={cu} vcm=0.0 vref_ideal=0.9",
        content,
        count=1,
    )
    content = content.replace(
        "cdac_12bit_se cu=cu w_switch_n=200u w_switch_p=400u",
        f"cdac_12bit_se cu={cu} w_switch_n={w_sw_n} w_switch_p={w_sw_p}",
    )
    # Ensure parameters line has cu
    if f"cu={cu}" not in content:
        content = re.sub(r"cu=[\d.eefp]+", f"cu={cu}", content, count=1)
    content = content.replace('include "../cdac_12bit_se.cir"', 'include "/tmp/sar_opt/cdac_12bit_se.cir"')
    content = content.replace('ahdl_include "../veriloga/sar_phase_and_logic.va"',
                              'ahdl_include "/tmp/sar_opt/sar_phase_and_logic.va"')

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_opt"', "mkdir", timeout=15)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{CDAC_CIR}" "{VA_FILE}" {VM_HOST}:/tmp/sar_opt/', "Copy", timeout=20)
    (SCRIPT_DIR / "_tb_opt.scs").write_text(content)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{SCRIPT_DIR}/_tb_opt.scs" {VM_HOST}:/tmp/sar_opt/tb_sar_ideal_ref.scs', "Copy tb", 15)
    run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_opt && '
        'source /opt/cadence/setup.sh 2>/dev/null || true; '
        'cadence && timeout 120 spectre -format psfascii tb_sar_ideal_ref.scs > log 2>&1; '
        'echo DONE"',
        "Spectre",
        timeout=130,
    )
    run_command(f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_opt/tb_sar_ideal_ref.raw "{RESULTS_DIR}"',
                "Copy results", 60)
    try:
        (SCRIPT_DIR / "_tb_opt.scs").unlink()
    except Exception:
        pass

    r = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(SCRIPT_DIR),
    )
    m = re.search(r"ENOB:\s*([-\d.]+)\s*bits", r.stdout)
    return float(m.group(1)) if m else float("-inf")


def main():
    print("=" * 60)
    print("Current ENOB/ENOBfs (ideal differential):")
    subprocess.run([sys.executable, str(SCRIPT_DIR / "verify_sar_diff_ideal.py")], timeout=15, cwd=str(SCRIPT_DIR))
    print()
    print("=" * 60)
    print("Transistor CDAC optimization (single-ended, full-scale)")
    print("Sweeping: cu, fs, switch size")
    print("=" * 60)

    best_enob = float("-inf")
    best_cfg = None
    configs = [
        {"cu": "500f", "fs": 500e3, "w_n": "200u", "w_p": "400u"},
        {"cu": "1p", "fs": 500e3, "w_n": "200u", "w_p": "400u"},
        {"cu": "1p", "fs": 200e3, "w_n": "200u", "w_p": "400u"},
        {"cu": "2p", "fs": 200e3, "w_n": "200u", "w_p": "400u"},
        {"cu": "1p", "fs": 100e3, "w_n": "200u", "w_p": "400u"},
        {"cu": "2p", "fs": 100e3, "w_n": "300u", "w_p": "600u"},
    ]
    for i, cfg in enumerate(configs):
        print(f"\n[{i+1}/{len(configs)}] cu={cfg['cu']} fs={cfg['fs']/1e3:.0f}k w_sw={cfg['w_n']}/{cfg['w_p']}")
        enob = run_one(cfg["cu"], int(cfg["fs"]), cfg["w_n"], cfg["w_p"])
        print(f"     ENOBfs = {enob:.2f} bits")
        if enob > best_enob:
            best_enob = enob
            best_cfg = cfg
    print()
    print("=" * 60)
    print(f"Best ENOBfs: {best_enob:.2f} bits")
    print(f"Config: {best_cfg}")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
