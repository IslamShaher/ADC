#!/usr/bin/env python3
"""
Run tb_vco_phase_noise (PSS + pnoise) on VM.
Target: L(100k)<=-105, L(1M)<=-115, L(10M)<=-130 dBc/Hz
"""
import subprocess
from pathlib import Path

VM = "192.168.1.16"
PW = "elc411"
U = "root"
OPT = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO"
ROOT = Path(__file__).resolve().parents[2]
VCO_ROOT = ROOT / "VCO"


def run_cmd(cmd, timeout=600):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode == 0, r.stdout or r.stderr


def main():
    schematic = VCO_ROOT / "schematic" / "VCO_schematic.scs"
    tb = VCO_ROOT / "testbench" / "netlists" / "tb_vco_phase_noise.scs"
    if not schematic.exists() or not tb.exists():
        print("Missing schematic or tb")
        return 1
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists"', 30)
    run_cmd(f'pscp -pw {PW} {OPT} "{schematic}" {U}@{VM}:{VM_DIR}/schematic/', 30)
    run_cmd(f'pscp -pw {PW} {OPT} "{tb}" {U}@{VM}:{VM_DIR}/testbench/netlists/', 30)
    ok, out = run_cmd(
        f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; timeout 900 spectre -format psfascii tb_vco_phase_noise.scs 2>&1 | tail -30"',
        1000,
    )
    results_dir = VCO_ROOT / "testbench" / "results" / "tb_vco_phase_noise"
    results_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_phase_noise.raw "{results_dir}/" 2>nul', 60)
    run_cmd(f'pscp -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_phase_noise.scs.log "{results_dir}/" 2>nul', 30)
    print("Done. Results:", results_dir)
    return 0 if ok else 1


if __name__ == "__main__":
    exit(main())
