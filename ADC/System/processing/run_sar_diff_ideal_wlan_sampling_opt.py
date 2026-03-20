#!/usr/bin/env python3
"""Sweep minimum-length segmented NMOS sampling-switch sizing for a TI-SAR channel.

Target context:
- Total sampling rate: 1280 MS/s across 16 ADCs
- Per-channel sampling rate: 80 MS/s
- Analog input tone: coherent near 320 MHz and aliases to bin 1 at 80 MS/s
- Input amplitude: ~95% of full-scale differential
- Keep DAC/reference switching ideal, only sampling switch is non-ideal
- Use core NMOS sampler with multiplier-based sizing (avoid one very wide finger)
"""

from __future__ import annotations

import re
import subprocess
import sys
import shutil
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent
TB = SYSTEM_DIR / "netlists" / "tb_sar_diff_ideal_wlan_sampling_switch.scs"
VA_SAR = SYSTEM_DIR / "veriloga" / "sar_diff_phase_event_tg.va"
CDAC_ARRAY = SYSTEM_DIR / "cdac_12bit_diff_vcres.cir"
CDAC_MOS = SYSTEM_DIR / "cdac_12bit_diff_mos.cir"
BOOT_CELL = SYSTEM_DIR / "bootstrap_follow_switch.scs"
RESULTS_ROOT = SYSTEM_DIR / "results" / "tb_sar_diff_ideal_wlan_sampling_switch"

sys.path.insert(0, str(SYSTEM_DIR.parent / "scripts"))
try:
    from automate_ADC_simulation import run_command
except ImportError:
    def run_command(cmd, desc, timeout=60):
        print(f"  {desc}")
        r = subprocess.run(cmd, shell=True, timeout=timeout)
        return (r.returncode == 0, "")

sys.path.insert(0, str(SCRIPT_DIR))
from analyze_sar_fft_enob import compute_sinad_enob, parse_psf_ascii_tran

VM_HOST = "root@192.168.1.16"
VM_PASSWORD = "elc411"
VM_HOSTKEY = "f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS = f"-hostkey {VM_HOSTKEY}"

N_SAMPLES = 64
N_SETTLE = 16
BIN_IN = 1  # 255/64 * 80 MHz = 318.75 MHz, which aliases to bin 1 at 80 MHz


def sample_codes_from_results(results_dir: Path) -> tuple[list[int], float]:
    tran = results_dir / "tb_sar_diff_ideal_wlan_sampling_switch.raw" / "tran.tran"
    time_data, code_data, *_ = parse_psf_ascii_tran(tran)
    n_pts = min(len(time_data), len(code_data))
    time_data = time_data[:n_pts]
    code_data = code_data[:n_pts]
    t_arr = np.array(time_data)
    total_cycles = N_SAMPLES + N_SETTLE
    t_period = t_arr[-1] / total_cycles
    codes = []
    # Code updates at the cycle edge and then holds; sample late in-cycle.
    # Skip startup cycles and FFT only the settled portion.
    for n in range(N_SETTLE, N_SETTLE + N_SAMPLES):
        t_target = (n + 0.90) * t_period
        idx = int(np.searchsorted(t_arr, t_target))
        idx = min(max(idx, 0), len(code_data) - 1)
        code = int(round(float(code_data[idx]) * 4095.0))
        codes.append(max(0, min(4095, code)))
    return codes, t_period


def analyze_results(results_dir: Path) -> dict[str, float]:
    codes, t_period = sample_codes_from_results(results_dir)
    sinad_db, enob, _ = compute_sinad_enob(codes, len(codes), BIN_IN, apply_window=False)
    return {
        "sinad_db": float(sinad_db),
        "enob": float(enob),
        "code_min": float(min(codes)),
        "code_max": float(max(codes)),
        "fs_hz": float(1.0 / t_period),
    }


def run_one(
    width_unit: str,
    m_samp: int,
    vcm: str = "0.45",
    sampler_kind: str = "nmos",
    cdac_kind: str = "vcres",
    ron_samp: str = "5",
    roff_samp: str = "100e3",
    vgate_boot: str = "1.6",
    c_boot: str = "150f",
    spectre_args: str = "+mt=3",
) -> dict[str, float]:
    tb_text = TB.read_text()
    tb_text = re.sub(r"w_samp_unit=[^ ]+", f"w_samp_unit={width_unit}", tb_text, count=1)
    tb_text = re.sub(r"m_samp=[^ ]+", f"m_samp={m_samp}", tb_text, count=1)
    tb_text = re.sub(r"vcm=[^ ]+", f"vcm={vcm}", tb_text, count=1)
    tb_text = re.sub(r"ron_samp=[^ ]+", f"ron_samp={ron_samp}", tb_text, count=1)
    tb_text = re.sub(r"roff_samp=[^ ]+", f"roff_samp={roff_samp}", tb_text, count=1)
    tb_text = re.sub(r"vgate_boot=[^ ]+", f"vgate_boot={vgate_boot}", tb_text, count=1)
    tb_text = re.sub(r"fin=[^\s]+", r"fin=255.0/64.0*(1280e6/16)", tb_text, count=1)
    tb_text = re.sub(r"n_fft_cycles=[^\s]+", f"n_fft_cycles={N_SAMPLES}", tb_text, count=1)
    tb_text = re.sub(r"n_settle_cycles=[^\s]+", f"n_settle_cycles={N_SETTLE}", tb_text, count=1)
    tb_text = tb_text.replace(
        'include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_lvt\ninclude "../cdac_12bit_diff_vcres.cir"',
        'include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_lvt\ninclude "../cdac_12bit_diff_vcres.cir"',
    )
    if cdac_kind == "mos":
        tb_text = tb_text.replace(
            'include "../cdac_12bit_diff_vcres.cir"',
            'include "/tmp/sar_wlan_sw/cdac_12bit_diff_mos.cir"',
        )
        tb_text = tb_text.replace(
            "cdac_12bit_diff_vcres cu=cu ron=ron_bp roff=roff_bp",
            "cdac_12bit_diff_mos cu=cu l_switch=60n w_unit=1u",
        )
    else:
        tb_text = tb_text.replace(
            'include "../cdac_12bit_diff_vcres.cir"',
            'include "/tmp/sar_wlan_sw/cdac_12bit_diff_vcres.cir"',
        )
    tb_text = tb_text.replace(
        'ahdl_include "../veriloga/sar_diff_phase_event_tg.va"',
        'ahdl_include "/tmp/sar_wlan_sw/sar_diff_phase_event_tg.va"',
    )
    if sampler_kind == "vcres":
        tb_text = tb_text.replace(
            "MN_SAMP_P (v_top_p sample_sw vinp vss) nch l=l_samp w=w_samp_unit m=m_samp\nMN_SAMP_N (v_top_n sample_sw vinn vss) nch l=l_samp w=w_samp_unit m=m_samp",
            "GSP (v_top_p vinp vdd sample_sw) vccs type=vcr gm=100k min=ron_samp max=roff_samp m=1\nGSN (v_top_n vinn vdd sample_sw) vccs type=vcr gm=100k min=ron_samp max=roff_samp m=1",
        )
    elif sampler_kind == "bootstrap_follow":
        cdac_inc = 'include "/tmp/sar_wlan_sw/cdac_12bit_diff_mos.cir"' if cdac_kind == "mos" else 'include "/tmp/sar_wlan_sw/cdac_12bit_diff_vcres.cir"'
        tb_text = tb_text.replace(
            cdac_inc,
            cdac_inc + '\ninclude "/tmp/sar_wlan_sw/bootstrap_follow_switch.scs"',
        )
        tb_text = tb_text.replace(
            "MN_SAMP_P (v_top_p sample_sw vinp vss) nch l=l_samp w=w_samp_unit m=m_samp\nMN_SAMP_N (v_top_n sample_sw vinn vss) nch l=l_samp w=w_samp_unit m=m_samp",
            f"XSWP (vinp v_top_p sample_sw sample_sw_bar vdd vss) boot_sw_follow w_sw={width_unit} l_sw=l_samp m_sw={m_samp} c_boot={c_boot}\nXSWN (vinn v_top_n sample_sw sample_sw_bar vdd vss) boot_sw_follow w_sw={width_unit} l_sw=l_samp m_sw={m_samp} c_boot={c_boot}",
        )
        tb_text = tb_text.replace(
            "save dac_b_bar0 dac_b_bar1 dac_b_bar2 dac_b_bar3 dac_b_bar4 dac_b_bar5 dac_b_bar6 dac_b_bar7 dac_b_bar8 dac_b_bar9 dac_b_bar10 dac_b_bar11",
            "save dac_b_bar0 dac_b_bar1 dac_b_bar2 dac_b_bar3 dac_b_bar4 dac_b_bar5 dac_b_bar6 dac_b_bar7 dac_b_bar8 dac_b_bar9 dac_b_bar10 dac_b_bar11\nsave XSWP:vgate XSWN:vgate XSWP.Msw:vgs XSWP.Msw:vds XSWN.Msw:vgs XSWN.Msw:vds",
        )

    ok, _ = run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p /tmp/sar_wlan_sw"', "mkdir VM dir", 20)
    if not ok:
        raise RuntimeError("Failed to create VM work directory")
    ok, _ = run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "rm -rf /tmp/sar_wlan_sw/tb_sar_diff_ideal_wlan_sampling_switch.raw /tmp/sar_wlan_sw/log"',
        "Clear previous remote raw/log",
        20,
    )
    if not ok:
        raise RuntimeError("Failed to clear previous remote raw/log")
    cdac_file = CDAC_MOS if cdac_kind == "mos" else CDAC_ARRAY
    ok, _ = run_command(
        f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{VA_SAR}" "{cdac_file}" "{BOOT_CELL}" {VM_HOST}:/tmp/sar_wlan_sw/',
        "Copy SAR/CDAC files",
        30,
    )
    if not ok:
        raise RuntimeError("Failed to copy SAR/CDAC files")

    local_tb = SCRIPT_DIR / "_tb_sar_diff_ideal_wlan_sampling_switch.scs"
    local_tb.write_text(tb_text)
    ok, _ = run_command(
        f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_tb}" {VM_HOST}:/tmp/sar_wlan_sw/tb_sar_diff_ideal_wlan_sampling_switch.scs',
        "Copy testbench",
        20,
    )
    if not ok:
        raise RuntimeError("Failed to copy testbench")

    spectre_cmd = f"spectre {spectre_args} -format psfascii tb_sar_diff_ideal_wlan_sampling_switch.scs".strip()
    ok, _ = run_command(
        f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp/sar_wlan_sw && '
        'source /opt/cadence/setup.sh 2>/dev/null || true; '
        f'cadence && timeout 700 {spectre_cmd} > log 2>&1; '
        'while ps -ef | grep tb_sar_diff_ideal_wlan_sampling_switch.scs | grep spectre | grep -v grep >/dev/null; do sleep 5; done; '
        'tail -30 log"',
        "Run Spectre",
        740,
    )
    if not ok:
        raise RuntimeError("Spectre run failed")

    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)
    local_raw = RESULTS_ROOT / "tb_sar_diff_ideal_wlan_sampling_switch.raw"
    if local_raw.exists():
        shutil.rmtree(local_raw, ignore_errors=True)
    ok, _ = run_command(
        f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:/tmp/sar_wlan_sw/tb_sar_diff_ideal_wlan_sampling_switch.raw "{RESULTS_ROOT}"',
        "Copy raw results",
        180,
    )
    if not ok:
        raise FileNotFoundError("Failed to copy raw results from VM")
    ok, _ = run_command(
        f'pscp -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST}:/tmp/sar_wlan_sw/log "{RESULTS_ROOT}"',
        "Copy Spectre log",
        20,
    )
    if not ok:
        raise RuntimeError("Failed to copy Spectre log")

    try:
        local_tb.unlink()
    except Exception:
        pass

    tran = RESULTS_ROOT / "tb_sar_diff_ideal_wlan_sampling_switch.raw" / "tran.tran"
    if not tran.exists():
        raise FileNotFoundError(f"Missing Spectre raw output: {tran}")
    return analyze_results(RESULTS_ROOT)


def main() -> int:
    print("=" * 72)
    print("TI-SAR channel + segmented NMOS sampling-switch optimization")
    print("Target: 16-way interleaving, 80 MS/s per ADC, 318.75 MHz input (alias bin 1), ~95% FS")
    print("=" * 72)

    sweep = [
        ("1u", 16, "0.45"),
        ("1u", 16, "0.43"),
        ("1u", 16, "0.41"),
        ("1u", 16, "0.39"),
        ("2u", 16, "0.45"),
        ("2u", 16, "0.43"),
        ("2u", 16, "0.41"),
        ("2u", 16, "0.39"),
        ("2u", 32, "0.45"),
        ("2u", 32, "0.43"),
        ("2u", 32, "0.41"),
        ("2u", 32, "0.39"),
    ]

    best = None
    rows = []
    for idx, (w_unit, mult, vcm) in enumerate(sweep, start=1):
        print(f"\n[{idx}/{len(sweep)}] Sweep w_unit={w_unit}, m={mult}, vcm={vcm}, l=65n")
        metrics = run_one(w_unit, mult, vcm=vcm)
        row = {"w_unit": w_unit, "m_samp": mult, "vcm": vcm, **metrics}
        rows.append(row)
        print(
            f"  ENOB={metrics['enob']:.2f} bits, SINAD={metrics['sinad_db']:.2f} dB, "
            f"code_range={int(metrics['code_min'])}..{int(metrics['code_max'])}"
        )
        if best is None or metrics["enob"] > best["enob"]:
            best = row
        if metrics["enob"] >= 11.8:
            print("  Target ENOB reached; stopping sweep.")
            break

    print("\nBest result:")
    print(best)
    out_csv = RESULTS_ROOT / "wlan_sampling_switch_sweep.csv"
    out_csv.write_text(
        "w_unit,m_samp,vcm,enob,sinad_db,code_min,code_max,fs_hz\n"
        + "\n".join(
            f"{r['w_unit']},{r['m_samp']},{r['vcm']},{r['enob']:.4f},{r['sinad_db']:.4f},{int(r['code_min'])},{int(r['code_max'])},{r['fs_hz']:.3f}"
            for r in rows
        )
    )
    print(f"Saved sweep summary: {out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
