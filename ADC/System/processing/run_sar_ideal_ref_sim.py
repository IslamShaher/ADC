#!/usr/bin/env python3
"""Run SAR ADC with IDEAL reference (0.9V), then show waveforms in Photos."""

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

TB_SCS = SYSTEM_DIR / "netlists" / "tb_sar_ideal_ref.scs"
TB_IDEAL_CDAC = SYSTEM_DIR / "netlists" / "tb_sar_ideal_ref_ideal_cdac.scs"
TB_IDEAL_FULL = SYSTEM_DIR / "netlists" / "tb_sar_ideal_full.scs"
CDAC_CIR = SYSTEM_DIR / "cdac_12bit_se.cir"
VA_FILE = SYSTEM_DIR / "veriloga" / "sar_phase_and_logic.va"
VA_CDAC = SYSTEM_DIR / "veriloga" / "cdac_ideal.va"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_sar_ideal_ref"


def main():
    use_ideal_cdac = "--ideal-cdac" in sys.argv
    use_ideal_full = "--ideal-full" in sys.argv
    tb = TB_IDEAL_FULL if use_ideal_full else (TB_IDEAL_CDAC if use_ideal_cdac else TB_SCS)
    print("=" * 70)
    mode = "IDEAL full (no CDAC)" if use_ideal_full else ("IDEAL ref + CDAC" if use_ideal_cdac else "IDEAL ref")
    print("SAR ADC + " + mode + " — run sim")
    print("=" * 70)

    content = tb.read_text()
    if use_ideal_full:
        content = content.replace('ahdl_include "../veriloga/sar_ideal_full.va"', 'ahdl_include "/tmp/sar_ideal/sar_ideal_full.va"')
    elif use_ideal_cdac:
        content = content.replace('ahdl_include "../veriloga/sar_phase_and_logic.va"', 'ahdl_include "/tmp/sar_ideal/sar_phase_and_logic.va"')
        content = content.replace('ahdl_include "../veriloga/cdac_ideal.va"', 'ahdl_include "/tmp/sar_ideal/cdac_ideal.va"')
    else:
        content = content.replace('include "../cdac_12bit_se.cir"', 'include "/tmp/sar_ideal/cdac_12bit_se.cir"')
        content = content.replace('ahdl_include "../veriloga/sar_phase_and_logic.va"', 'ahdl_include "/tmp/sar_ideal/sar_phase_and_logic.va"')

    scs_name = "tb_sar_ideal_full.scs" if use_ideal_full else ("tb_sar_ideal_ref_ideal_cdac.scs" if use_ideal_cdac else "tb_sar_ideal_ref.scs")
    local_scs = SCRIPT_DIR / "_tb_sar_ideal_vm.scs"
    local_scs.write_text(content)

    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_ideal"', "mkdir", timeout=30)
    if not use_ideal_cdac and not use_ideal_full:
        run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{CDAC_CIR}" {VM_HOST}:/tmp/sar_ideal/', "Copy CDAC", timeout=30)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{VA_FILE}" {VM_HOST}:/tmp/sar_ideal/', "Copy VA", timeout=30)
    if use_ideal_cdac:
        run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{VA_CDAC}" {VM_HOST}:/tmp/sar_ideal/', "Copy ideal CDAC VA", timeout=30)
    if use_ideal_full:
        run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{SYSTEM_DIR}/veriloga/sar_ideal_full.va" {VM_HOST}:/tmp/sar_ideal/', "Copy ideal full VA", timeout=30)
    run_command(f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_scs}" {VM_HOST}:/tmp/sar_ideal/{scs_name}', "Copy tb", timeout=30)
    try:
        local_scs.unlink()
    except Exception:
        pass

    print("\n[Running Spectre]")
    log_file = f"/tmp/sar_ideal/{scs_name}.log"
    run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_ideal && '
        'source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true; '
        f'cadence && timeout 900 spectre -format psfascii {scs_name} > {log_file} 2>&1; '
        f'tail -30 {log_file}"',
        "Spectre",
        timeout=920
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_name = "tb_sar_ideal_full.raw" if use_ideal_full else ("tb_sar_ideal_ref_ideal_cdac.raw" if use_ideal_cdac else "tb_sar_ideal_ref.raw")
    run_command(
        f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_ideal/{raw_name} "{RESULTS_DIR}"',
        "Copy results",
        timeout=120
    )

    raw_dir = RESULTS_DIR / raw_name
    if raw_dir.exists():
        print("\n[Waveform analysis]")
        subprocess.run([sys.executable, str(SCRIPT_DIR / "analyze_sar_waveforms.py"), str(RESULTS_DIR), "--plot"], timeout=60, cwd=str(SCRIPT_DIR))
        print("\n[FFT/ENOB analysis]")
        subprocess.run([sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)], timeout=60, cwd=str(SCRIPT_DIR))
        if "--show-target" in sys.argv:
            print("\n[9+ ENOB target - ideal codes]")
            subprocess.run([sys.executable, str(SCRIPT_DIR / "analyze_sar_fft_enob.py"), str(RESULTS_DIR), "--ideal-codes"], timeout=30, cwd=str(SCRIPT_DIR))
        plot_path = RESULTS_DIR / "sar_waveforms_first_periods.png"
        if plot_path.exists():
            subprocess.run(["powershell", "-Command", f'Invoke-Item "{plot_path}"'], timeout=5)
            print(f"Opened: {plot_path}")
    print("\nDone.")
    return True


if __name__ == "__main__":
    main()
