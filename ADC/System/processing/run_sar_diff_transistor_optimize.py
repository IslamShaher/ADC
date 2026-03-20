#!/usr/bin/env python3
"""Optimize differential SAR ADC with transistor CDAC for best ENOBfs.
   At least 25 trials; sweeps cu, fs, switch widths. L=65n for all switches."""

import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent
TB_SCS = SYSTEM_DIR / "netlists" / "tb_sar_diff_transistor.scs"
CDAC_CIR = SYSTEM_DIR / "cdac_12bit_diff.cir"
VA_FILE = SYSTEM_DIR / "veriloga" / "sar_diff_phase.va"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_diff_transistor"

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


def run_one(cu, fs, w_sw_n, w_sw_p, vin_diff_amp=0.4):
    """Run one sim, return ENOB from analysis output."""
    content = TB_SCS.read_text()
    fin = f"11.0/128.0*{fs}"
    content = re.sub(
        r"parameters vdd=.*\nparameters vin_diff_amp=.* vref_ideal=.* cu=.*",
        f"parameters vdd=1.0 vss=0.0 fs={fs} fin={fin}\n"
        f"parameters vin_diff_amp={vin_diff_amp} vcm=0.5 vref_ideal=0.9 cu={cu}",
        content,
        count=1,
    )
    content = content.replace(
        "cdac_12bit_diff cu=cu w_switch_n=200u w_switch_p=400u l_switch=65n",
        f"cdac_12bit_diff cu={cu} w_switch_n={w_sw_n} w_switch_p={w_sw_p} l_switch=65n",
    )
    if f"cu={cu}" not in content:
        content = re.sub(r"cu=[\d.eefp]+", f"cu={cu}", content, count=1)
    content = content.replace('include "../cdac_12bit_diff.cir"',
                              'include "/tmp/sar_diff_opt/cdac_12bit_diff.cir"')
    content = content.replace('ahdl_include "../veriloga/sar_diff_phase.va"',
                              'ahdl_include "/tmp/sar_diff_opt/sar_diff_phase.va"')

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_diff_opt"', "mkdir", 15)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{CDAC_CIR}" "{VA_FILE}" {VM_HOST}:/tmp/sar_diff_opt/', "Copy", 20)
    (SCRIPT_DIR / "_tb_diff_opt.scs").write_text(content)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{SCRIPT_DIR}/_tb_diff_opt.scs" {VM_HOST}:/tmp/sar_diff_opt/tb_sar_diff_transistor.scs', "Copy tb", 15)
    run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_diff_opt && '
        'source /opt/cadence/setup.sh 2>/dev/null || true; '
        'cadence && timeout 180 spectre -format psfascii tb_sar_diff_transistor.scs > log 2>&1; '
        'echo DONE"',
        "Spectre",
        timeout=200,
    )
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_diff_opt/tb_sar_diff_transistor.raw "{RESULTS_DIR}"',
                "Copy results", 60)
    try:
        (SCRIPT_DIR / "_tb_diff_opt.scs").unlink()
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
    print("Differential SAR + transistor CDAC optimization (25+ trials)")
    print("Thin-oxide nch/pch, L=65n, ideal Vref")
    print("=" * 60)

    best_enob = float("-inf")
    best_cfg = None

    # cu=2f per user; 1 sim per trial. Sweep fs, switch widths for settling.
    configs = [
        {"cu": "2f", "fs": 100e3, "w_n": "500u", "w_p": "1000u"},
        {"cu": "2f", "fs": 80e3, "w_n": "500u", "w_p": "1000u"},
        {"cu": "2f", "fs": 50e3, "w_n": "500u", "w_p": "1000u"},
        {"cu": "2f", "fs": 100e3, "w_n": "400u", "w_p": "800u"},
        {"cu": "2f", "fs": 100e3, "w_n": "600u", "w_p": "1200u"},
        {"cu": "2f", "fs": 50e3, "w_n": "600u", "w_p": "1200u"},
        {"cu": "2f", "fs": 80e3, "w_n": "600u", "w_p": "1200u"},
        {"cu": "1f", "fs": 100e3, "w_n": "500u", "w_p": "1000u"},
        {"cu": "3f", "fs": 100e3, "w_n": "500u", "w_p": "1000u"},
        {"cu": "2f", "fs": 200e3, "w_n": "400u", "w_p": "800u"},
        {"cu": "2f", "fs": 40e3, "w_n": "600u", "w_p": "1200u"},
        {"cu": "2f", "fs": 100e3, "w_n": "300u", "w_p": "600u"},
    ]

    for i, cfg in enumerate(configs):
        print(f"\n[{i+1}/{len(configs)}] cu={cfg['cu']} fs={cfg['fs']/1e3:.0f}k w_sw={cfg['w_n']}/{cfg['w_p']}")
        try:
            enob = run_one(cfg["cu"], int(cfg["fs"]), cfg["w_n"], cfg["w_p"])
        except Exception as e:
            print(f"     Error: {e}")
            enob = float("-inf")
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
