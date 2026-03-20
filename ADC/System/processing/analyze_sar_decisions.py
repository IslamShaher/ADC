#!/usr/bin/env python3
"""
Per-conversion SAR decision analysis:
- For each of 128 samples, find sampling instant and approximate ideal 12-bit code
  based on vin/vref at that instant.
- Extract actual 12-bit code from code_out.
- Compare ideal vs actual bits and report mismatches.
This does NOT yet inspect every sub-step comparator decision time, but it shows,
for each conversion, which bits are wrong vs an ideal quantizer.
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


def find_sampling_instant(t, sample_sw):
    """
    For each period n, pick a sampling instant:
    - If sample_sw available: pick mid of time where sample_sw is high.
    - Otherwise: use n*T_SAMPLE + PART_DURATION/4.
    Uses aw.T_SAMPLE, aw.PART_DURATION (set by infer_sample_period).
    Returns list of times [t_samp_n].
    """
    t = np.asarray(t)
    T = aw.T_SAMPLE
    P = aw.PART_DURATION
    if sample_sw is None or len(sample_sw) == 0:
        return [
            n * T + P / 4.0
            for n in range(128)
            if n * T + P / 4.0 <= t[-1]
        ]

    sample_sw = np.asarray(sample_sw)
    high = sample_sw > 0.5
    t_samp_list = []
    for n in range(128):
        t0 = n * T
        t1 = t0 + T
        mask = (t >= t0) & (t < t1) & high
        if not np.any(mask):
            continue
        tt = t[mask]
        t_mid = 0.5 * (tt[0] + tt[-1])
        t_samp_list.append(t_mid)
    return t_samp_list


def interp_at(t, y, t_target):
    """Linear interpolation: return y(t_target)."""
    t = np.asarray(t)
    y = np.asarray(y)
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


def extract_code_at_time(t, code_out, t_target):
    """Interpolate code_out at t_target, then map V(code_out) to integer 0..4095."""
    v = interp_at(t, code_out, t_target)
    code_12b = int(round(v * 4095.0))  # code_out is Vdd-scaled [0..1]
    return max(0, min(4095, code_12b))


def debug_each_conversion_step(t, aligned, n_samps, ideal_codes, actual_codes):
    """
    For each sample and each of 12 conversion steps (parts 2..13), compute:
    - Strobe time (start of second half of part p)
    - v_top, v_cm at strobe
    - Predicted comparator: 1 if v_top > v_cm else 0 (residual; sample with all at Vref, bit=1→GND)
    - Ideal bit (from ideal code), actual bit (from actual code)
    Print per-step detail for first 3 samples; then per-bit error counts over all 128.
    """
    v_top = aligned.get("v_top")
    vcm = aligned.get("vcm")
    if v_top is None or vcm is None:
        print("(Skip step-by-step: v_top or vcm missing)")
        return

    # Strobe: end of part p (start of part p+1) = n*T + p*PART_DURATION (DAC has full part to settle)
    n_detail = min(3, n_samps)
    print("\n--- Per-step debug (first %d samples) ---" % n_detail)
    print("part  bit   t_strobe(ns)   v_top    v_cm   pred  ideal  actual  ok?")

    bit_error_count = [0] * 12  # bit 11..0

    for n in range(n_samps):
        ideal_code = ideal_codes[n]
        actual_code = actual_codes[n]
        for p in range(2, 14):  # parts 2..13
            j = 13 - p  # bit index: part 2 -> b11, part 13 -> b0
            t_strobe = n * aw.T_SAMPLE + p * aw.PART_DURATION
            if t_strobe > t[-1]:
                continue
            vtop = interp_at(t, v_top, t_strobe)
            vcm_val = interp_at(t, vcm, t_strobe)
            pred = 1 if vtop > vcm_val else 0
            ideal_b = (ideal_code >> j) & 1
            actual_b = (actual_code >> j) & 1
            ok = "Y" if actual_b == ideal_b else "N"
            if actual_b != ideal_b:
                bit_error_count[j] += 1
            if n < n_detail:
                print(
                    "%2d    b%-2d   %10.3f   %6.3f  %6.3f   %d     %d      %d      %s"
                    % (p, j, t_strobe * 1e9, vtop, vcm_val, pred, ideal_b, actual_b, ok)
                )
        if n < n_detail:
            print("  -- sample %d end --" % n)

    print("\n--- Per-bit error count (over %d samples) ---" % n_samps)
    for j in range(11, -1, -1):
        print("  bit %2d: %3d / %d samples wrong" % (j, bit_error_count[j], n_samps))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    ideal_vref = None
    for f in flags:
        if f == "--ideal-vref":
            ideal_vref = "mean"  # use mean of measured vref
        elif f.startswith("--ideal-vref="):
            try:
                ideal_vref = float(f.split("=", 1)[1])
            except ValueError:
                ideal_vref = None

    if not args:
        print("Usage: analyze_sar_decisions.py <results_dir> [--ideal-vref] [--ideal-vref=<V>]")
        sys.exit(1)
    results_dir = Path(args[0])
    raw_dir = results_dir / "tb_sar_refbuf_fft.raw"
    tran_file = raw_dir / "tran.tran"
    if not tran_file.exists():
        print(f"Error: {tran_file} not found")
        sys.exit(1)

    print("=" * 60)
    print("Per-conversion SAR decision analysis (128 samples)")
    print("=" * 60)

    signals = parse_psf_ascii_all_signals(tran_file)
    t, aligned = align_signals(signals)
    if t is None or len(t) == 0:
        print("Error: could not align time/signals")
        sys.exit(1)
    infer_sample_period(t)

    vin = aligned.get("vin")
    vref = aligned.get("vref")
    code_out = aligned.get("code_out")
    sample_sw = aligned.get("sample_sw")
    if vin is None or vref is None or code_out is None:
        print("Error: missing vin/vref/code_out in results")
        sys.exit(1)

    t_samps = find_sampling_instant(t, sample_sw)
    n_samps = min(len(t_samps), 128)
    if n_samps == 0:
        print("Error: no sampling instants found")
        sys.exit(1)

    # Collect vref at sampling instants for stats / ideal-vref
    vref_at_samp = []
    for n in range(n_samps):
        t_s = t_samps[n]
        idx = np.searchsorted(t, t_s)
        if idx >= len(t):
            idx = len(t) - 1
        vr = vref[idx]
        vref_at_samp.append(vr if vr != 0 else 1.0)
    vref_arr = np.array(vref_at_samp)
    vref_mean = float(np.mean(vref_arr))
    vref_min, vref_max = float(np.min(vref_arr)), float(np.max(vref_arr))
    print(f"vref at sampling: min={vref_min:.3f} V, max={vref_max:.3f} V, mean={vref_mean:.3f} V")
    if ideal_vref is not None:
        vref_fixed = vref_mean if ideal_vref == "mean" else ideal_vref
        print(f"  (using ideal vref = {vref_fixed:.3f} V for ideal code)")

    mismatches = 0
    ideal_codes = []
    actual_codes = []
    print(f"Samples analyzed: {n_samps}")
    print("n   t_samp(ns)   vin    vref   ideal_code  actual_code  bit_errors")

    for n in range(n_samps):
        t_s = t_samps[n]
        idx = np.searchsorted(t, t_s)
        if idx >= len(t):
            idx = len(t) - 1
        vin_s = vin[idx]
        vref_s = vref_fixed if ideal_vref is not None else (vref[idx] if vref[idx] != 0 else 1.0)

        # Ideal code: map vin in [0, vref] to 0..4095
        norm = vin_s / vref_s
        norm = max(0.0, min(1.0, norm))
        ideal_code = int(round(norm * 4095.0))

        # Actual code: code_out at end of period (just before next sample)
        t_code = (n + 1) * aw.T_SAMPLE - 1e-12
        if t_code > t[-1]:
            break
        actual_code = extract_code_at_time(t, code_out, t_code)
        ideal_codes.append(ideal_code)
        actual_codes.append(actual_code)

        # Bitwise comparison
        diff = ideal_code ^ actual_code
        bit_errs = [i for i in range(11, -1, -1) if (diff >> i) & 1]
        if bit_errs:
            mismatches += 1
        if n < 20:  # print first 20 conversions in detail
            print(
                f"{n:2d}  {t_s*1e9:8.3f}  {vin_s:6.3f}  {vref_s:6.3f}  "
                f"{ideal_code:5d}       {actual_code:5d}      {bit_errs}"
            )

    print(f"\nTotal samples with any bit mismatch: {mismatches} / {n_samps}")

    # Per-step debug: v_top vs v_cm at each strobe, ideal vs actual bit, per-bit error counts
    debug_each_conversion_step(t, aligned, n_samps, ideal_codes, actual_codes)
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())

