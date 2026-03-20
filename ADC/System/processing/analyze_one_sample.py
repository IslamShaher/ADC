#!/usr/bin/env python3
"""
Analyze ONE SAR sample: step-by-step error progression.
Shows if error increases or decreases from MSB to LSB.
Use with 1-sample or 128-sample results (analyzes sample 0).
"""

import sys
from pathlib import Path
import numpy as np

import analyze_sar_waveforms as aw
from analyze_sar_waveforms import (
    parse_psf_ascii_all_signals,
    align_signals,
    infer_sample_period,
)


def interp_at(t, y, t_target):
    t, y = np.asarray(t), np.asarray(y)
    idx = np.searchsorted(t, t_target)
    if idx <= 0:
        return float(y[0])
    if idx >= len(t):
        return float(y[-1])
    t0, t1 = t[idx - 1], t[idx]
    y0, y1 = y[idx - 1], y[idx]
    if t1 <= t0:
        return float(y1)
    f = (t_target - t0) / (t1 - t0)
    return float(y0 + f * (y1 - y0))


def main():
    if len(sys.argv) < 2:
        print("Usage: analyze_one_sample.py <results_dir>")
        print("  results_dir: tb_sar_refbuf_fft or tb_sar_one_sample.raw parent")
        sys.exit(1)

    results_dir = Path(sys.argv[1])
    tran_file = results_dir / "tb_sar_refbuf_fft.raw" / "tran.tran"
    if not tran_file.exists():
        tran_file = results_dir / "tb_sar_one_sample.raw" / "tran.tran"
    if not tran_file.exists():
        print(f"Error: tran.tran not found in {results_dir}")
        sys.exit(1)

    signals = parse_psf_ascii_all_signals(tran_file)
    t, aligned = align_signals(signals)
    if t is None or len(t) == 0:
        print("Error: could not align signals")
        sys.exit(1)

    # Infer n_periods: 1 period ~ 20ns, 128 periods ~ 2.56us
    n_periods = max(1, int(round(t[-1] / (20e-9))))
    infer_sample_period(t, n_periods=n_periods)

    vin = aligned.get("vin")
    vref = aligned.get("vref")
    v_top = aligned.get("v_top")
    vcm = aligned.get("vcm")
    code_out = aligned.get("code_out")
    sample_sw = aligned.get("sample_sw")
    if any(x is None for x in (vin, vref, code_out, v_top, vcm)):
        print("Error: missing vin/vref/code_out/v_top/vcm")
        sys.exit(1)

    # Sampling instant for sample 0
    if sample_sw is not None and len(sample_sw) > 0:
        high = np.array(sample_sw) > 0.5
        mask = (np.array(t) >= 0) & (np.array(t) < aw.T_SAMPLE) & high
        if np.any(mask):
            tt = np.array(t)[mask]
            t_samp = 0.5 * (tt[0] + tt[-1])
        else:
            t_samp = aw.PART_DURATION / 2.0
    else:
        t_samp = aw.PART_DURATION / 2.0

    idx = min(np.searchsorted(t, t_samp), len(vin) - 1)
    vin_s = float(vin[idx])
    vref_s = float(vref[idx]) if vref[idx] != 0 else 1.0
    norm = max(0.0, min(1.0, vin_s / vref_s))
    ideal_code = int(round(norm * 4095.0))
    t_code = aw.T_SAMPLE - 1e-12
    if t_code > t[-1]:
        t_code = t[-1] - 1e-12
    v_code = interp_at(t, code_out, t_code)
    actual_code = max(0, min(4095, int(round(v_code * 4095.0))))

    print("=" * 72)
    print("ONE SAMPLE - SAR step error progression (sample 0)")
    print("=" * 72)
    print(f"vin={vin_s:.4f} V, vref={vref_s:.4f} V")
    print(f"ideal_code={ideal_code}, actual_code={actual_code}, diff={actual_code - ideal_code}")
    print()
    print("step  bit   t(ns)    v_top   pred  ideal  actual  err  ideal_so_far  actual_so_far  code_err")
    print("-" * 72)

    first_err_step = None
    err_count = 0
    ideal_so_far = 0
    actual_so_far = 0

    for p in range(2, 14):
        j = 13 - p
        t_strobe = p * aw.PART_DURATION
        if t_strobe > t[-1]:
            continue
        vtop = interp_at(t, v_top, t_strobe)
        vcm_val = interp_at(t, vcm, t_strobe)
        pred = 1 if vtop > vcm_val else 0
        ideal_b = (ideal_code >> j) & 1
        actual_b = (actual_code >> j) & 1
        err = "N" if ideal_b != actual_b else "Y"
        if ideal_b != actual_b:
            err_count += 1
            if first_err_step is None:
                first_err_step = j

        ideal_so_far = (ideal_so_far << 1) | ideal_b
        actual_so_far = (actual_so_far << 1) | actual_b
        code_err = actual_so_far - ideal_so_far

        print(f" %2d   b%-2d  %6.2f   %6.3f    %d     %d      %d     %s    %5d         %5d        %+d" % (
            p - 1, j, t_strobe * 1e9, vtop, pred, ideal_b, actual_b, err,
            ideal_so_far, actual_so_far, code_err
        ))

    print("-" * 72)
    print(f"Total bit errors: {err_count} / 12")
    if first_err_step is not None:
        print(f"First error at step {first_err_step} (bit b{first_err_step})")
        if err_count >= 12 - first_err_step:
            print("  -> Error CASCADES: once wrong at b%d, most/all later bits also wrong" % first_err_step)
        else:
            print("  -> Some later steps correct (partial recovery)")
    print()
    print("Root causes to consider:")
    print("  - Vref variation (0.56-0.9V): affects ideal baseline")
    print("  - CDAC settling: v_top may not settle in part_duration")
    print("  - Comparator noise / metastability at small residuals")
    print("  - Strobe timing: analyzer strobe may not match Verilog-A exactly")
    print("=" * 72)


if __name__ == "__main__":
    main()
