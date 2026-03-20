#!/usr/bin/env python3
"""
Sweep mid-range R_switch_on values for vcres SAR and summarize stability + quick verify.
"""

import re
import sys
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent

VM_HOST = "root@192.168.1.11"
VM_PASSWORD = "elc411"
SSH_OPTS = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"

TB = SYSTEM_DIR / "netlists" / "tb_sar_diff_vcres.scs"
SAR_VA = SYSTEM_DIR / "veriloga" / "sar_diff_phase.va"
CDAC = SYSTEM_DIR / "cdac_12bit_diff_vcres.cir"
RESULTS_ROOT = SYSTEM_DIR / "results" / "tb_sar_diff_vcres_sweep_mid"


def run(cmd, timeout=120):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)


def rewrite_tb_with_rswitch(tb_text, r_switch):
    out = re.sub(r"R_switch_on\s*=\s*[-+0-9.eE]+", f"R_switch_on={r_switch}", tb_text)
    out = out.replace('include "../cdac_12bit_diff_vcres.cir"', 'include "cdac_12bit_diff_vcres.cir"')
    out = out.replace('ahdl_include "../veriloga/sar_diff_phase.va"', 'ahdl_include "sar_diff_phase.va"')
    return out


def count_fail_cycles(verify_stdout):
    return len(re.findall(r"Cycle\s+\d+:\s+FAIL", verify_stdout))


def main():
    values = [1000, 700, 500, 350, 250, 180, 120]
    tb_text = TB.read_text()
    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)

    rows = []
    for r_switch in values:
        remote_dir = f"/tmp/sar_vcres_sweep_{r_switch}"
        local_case_dir = RESULTS_ROOT / f"rsw_{r_switch}"
        local_case_dir.mkdir(parents=True, exist_ok=True)

        local_tb = SCRIPT_DIR / f"_tb_vcres_rsw_{r_switch}.scs"
        local_tb.write_text(rewrite_tb_with_rswitch(tb_text, r_switch))

        run(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p {remote_dir}"', timeout=30)
        run(
            f'pscp -pw {VM_PASSWORD} {SSH_OPTS} '
            f'"{CDAC}" "{SAR_VA}" "{local_tb}" {VM_HOST}:{remote_dir}/',
            timeout=60
        )
        try:
            local_tb.unlink()
        except Exception:
            pass

        sim = run(
            f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} '
            f'"cd {remote_dir} && source /opt/cadence/setup.sh 2>/dev/null; '
            f'cadence && timeout 220 spectre -format psfascii {local_tb.name} > log 2>&1; tail -35 log"',
            timeout=260
        )
        sim_out = (sim.stdout or "") + "\n" + (sim.stderr or "")

        run(
            f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} '
            f'{VM_HOST}:{remote_dir}/tb_sar_diff_vcres.raw "{local_case_dir}"',
            timeout=120
        )

        stable = ("1 GV" not in sim_out and "terminated prematurely" not in sim_out and "fatal error" not in sim_out)

        verify_fail = None
        debug_line = ""
        raw_parent = local_case_dir
        raw_dir = raw_parent / "tb_sar_diff_vcres.raw"
        if (raw_dir / "tran.tran").exists():
            ver = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "verify_sar_ideal_switch.py"), str(raw_parent), "10"],
                capture_output=True, text=True, timeout=140, cwd=str(SCRIPT_DIR)
            )
            verify_fail = count_fail_cycles((ver.stdout or "") + "\n" + (ver.stderr or ""))

            dbg = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "debug_sar_one_cycle.py"), str(raw_parent), "1"],
                capture_output=True, text=True, timeout=120, cwd=str(SCRIPT_DIR)
            )
            for line in (dbg.stdout or "").splitlines():
                if "v_top at end of part 1:" in line:
                    debug_line = line.strip()
                    break

        rows.append((r_switch, stable, verify_fail, debug_line))
        print(f"R_switch_on={r_switch}: stable={stable}, verify_fail_10={verify_fail}")
        if debug_line:
            print(f"  {debug_line}")

    print("\n=== Sweep summary (mid scale) ===")
    print("R_switch_on | stable | fail_cycles(10) | sample_end")
    for r_switch, stable, verify_fail, debug_line in rows:
        print(f"{r_switch:10d} | {str(stable):6s} | {str(verify_fail):14s} | {debug_line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

