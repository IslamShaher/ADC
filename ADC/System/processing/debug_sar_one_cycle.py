#!/usr/bin/env python3
"""
Debug a single SAR conversion cycle: sample phase, every CDAC/compare step, decisions, final code.
No ENOB/FFT — trace one sample only to verify SAR + CDAC behavior.
Usage: debug_sar_one_cycle.py <results_dir> [cycle_index]
  cycle_index defaults to 0.
"""

import sys
from pathlib import Path
import numpy as np

# Reuse waveform parser and verifier helpers
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_sar_waveforms as aw
from analyze_sar_waveforms import (
    parse_psf_ascii_all_signals,
    align_signals,
    infer_sample_period,
)

VDD = 1.0


def interp_at(t, y, t_target):
    t, y = np.asarray(t), np.asarray(y)
    if len(t) == 0:
        return np.nan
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


def dac_bits_at(t, aligned, t_query, vdd=VDD):
    """Return (code_int, list of 12 bits LSB..MSB)."""
    bits = []
    for i in range(12):
        key = "dac_b%d" % i
        v = interp_at(t, aligned[key], t_query) if key in aligned else 0.0
        bits.append(1 if v > vdd * 0.5 else 0)
    code = sum(b << i for i, b in enumerate(bits))
    return code, bits


def run(results_dir, cycle_idx=0):
    results_dir = Path(results_dir)
    for name in ("tb_sar_diff_ideal_wlan_sampling_switch.raw", "tb_sar_diff_vcres.raw", "tb_sar_diff_ideal_switch.raw", "tb_sar_diff_transistor.raw"):
        raw_dir = results_dir / name
        if (raw_dir / "tran.tran").exists():
            break
    else:
        raw_dir = results_dir
    tran_file = raw_dir / "tran.tran"
    if not tran_file.exists():
        print("Error: tran.tran not found under %s" % results_dir)
        return 1

    signals = parse_psf_ascii_all_signals(tran_file)
    if not signals:
        print("Error: no signals parsed")
        return 1

    t, aligned = align_signals(signals)
    if t is None or len(t) == 0:
        print("Error: could not align time/signals")
        return 1

    n_periods = 80
    infer_sample_period(t, n_periods=n_periods)
    T = aw.T_SAMPLE
    part_dur = aw.PART_DURATION

    if cycle_idx < 0 or cycle_idx >= n_periods:
        print("Error: cycle_index %d out of range [0, %d)" % (cycle_idx, n_periods))
        return 1

    t0 = cycle_idx * T

    # ----- Header -----
    print("=" * 80)
    print("SAR single-cycle debug — cycle %d of %d" % (cycle_idx, n_periods))
    print("tran: %s" % tran_file)
    print("T_SAMPLE = %.3f ns, PART_DURATION = %.3f ns" % (T * 1e9, part_dur * 1e9))
    print("Cycle window: t = %.3f ns .. %.3f ns" % (t0 * 1e9, (t0 + T) * 1e9))
    print("=" * 80)

    # ----- 1) Sample phase (part 1) -----
    print("\n--- SAMPLE PHASE (part 1) ---")
    t_start = t0
    t_mid = t0 + part_dur * 0.5
    t_end = t0 + part_dur

    for label, tq in [("start", t_start), ("mid", t_mid), ("end", t_end)]:
        vinp = interp_at(t, aligned["vinp"], tq) if "vinp" in aligned else np.nan
        vinn = interp_at(t, aligned["vinn"], tq) if "vinn" in aligned else np.nan
        vp = interp_at(t, aligned["v_top_p"], tq) if "v_top_p" in aligned else np.nan
        vn = interp_at(t, aligned["v_top_n"], tq) if "v_top_n" in aligned else np.nan
        sw = interp_at(t, aligned["sample_sw"], tq) if "sample_sw" in aligned else np.nan
        print("  t=%8.3f ns (%5s): vinp=%.4f vinn=%.4f  v_top_p=%.4f v_top_n=%.4f  vdiff=%.4f  sample_sw=%.3f" % (
            tq * 1e9, label, vinp, vinn, vp, vn, vp - vn, sw))

    V_sampled_p = interp_at(t, aligned["vinp"], t_mid)
    V_sampled_n = interp_at(t, aligned["vinn"], t_mid)
    V_top_p_end = interp_at(t, aligned["v_top_p"], t_end)
    V_top_n_end = interp_at(t, aligned["v_top_n"], t_end)
    print("  -> Sampled diff (vin): %.4f V" % (V_sampled_p - V_sampled_n))
    print("  -> v_top at end of part 1: v_top_p=%.4f v_top_n=%.4f vdiff=%.4f" % (V_top_p_end, V_top_n_end, V_top_p_end - V_top_n_end))

    # ----- 2) Conversion steps (parts 2..14) -----
    print("\n--- CONVERSION (parts 2..14): DAC steps & comparator decisions ---")
    print("  %3s  %6s  %-22s  %12s %10s %10s %10s  %s" % (
        "Part", "code", "label", "v_top_p", "v_top_n", "vdiff", "dac_b11..b0", "decision"))
    print("  " + "-" * 95)

    prev_vdiff = None
    for part in range(2, 15):
        t_end_part = t0 + part * part_dur - 1e-12
        if t_end_part > t[-1]:
            break

        code, bits = dac_bits_at(t, aligned, t_end_part)
        vp = interp_at(t, aligned["v_top_p"], t_end_part)
        vn = interp_at(t, aligned["v_top_n"], t_end_part)
        vdiff = vp - vn

        bit_ix = 12 - (part - 2)  # part 3 -> b11, part 14 -> b0
        bits_str = "".join(str(b) for b in reversed(bits))  # b11..b0

        if part == 2:
            label = "trial MSB (b11)"
            dec_str = "vdiff -> b11"
        elif part >= 3 and prev_vdiff is not None:
            dec = 1 if prev_vdiff > 0 else 0
            actual_bit = bits[bit_ix]
            label = "after decision b%d" % bit_ix
            dec_str = "vdiff_prev=%.4f -> b%d=%d" % (prev_vdiff, bit_ix, dec)
            if actual_bit != dec:
                dec_str += " [MISMATCH: dac_b%d=%d]" % (bit_ix, actual_bit)
        else:
            label = "part %d" % part
            dec_str = ""

        vp_s = "%.4f" % vp if abs(vp) < 1e6 else "%.2e" % vp
        vn_s = "%.4f" % vn if abs(vn) < 1e6 else "%.2e" % vn
        vd_s = "%.4f" % vdiff if abs(vdiff) < 1e6 else "%.2e" % vdiff
        print("  %3d  %6d  %-22s  %12s %10s %10s  %s  %s" % (
            part, code, label, vp_s, vn_s, vd_s, bits_str, dec_str))

        prev_vdiff = vdiff

    # ----- 3) Final code -----
    t_code = t0 + 14 * part_dur - 1e-12
    if t_code > t[-1]:
        t_code = t[-1] - 1e-12
    code_from_dac, bits_final = dac_bits_at(t, aligned, t_code)
    v_code_out = interp_at(t, aligned["code_out"], t_code) if "code_out" in aligned else 0.0
    code_from_out = max(0, min(4095, int(round(v_code_out / VDD * 4095.0))))

    print("  " + "-" * 95)
    print("\n--- FINAL ---")
    print("  t_code = %.3f ns" % (t_code * 1e9))
    print("  DAC code (from dac_b0..dac_b11): %d  (binary b11..b0: %s)" % (code_from_dac, "".join(str(b) for b in reversed(bits_final))))
    print("  code_out (V => 12b): %.4f V => %d" % (v_code_out, code_from_out))
    print("  Match: %s" % ("YES" if code_from_dac == code_from_out else "NO (delta=%d)" % abs(code_from_dac - code_from_out)))
    print("=" * 80)
    return 0


def main():
    if len(sys.argv) < 2:
        print("Usage: debug_sar_one_cycle.py <results_dir> [cycle_index]")
        print("  Debug one conversion cycle: sample phase, every CDAC/compare step, decisions, final code.")
        print("  cycle_index defaults to 0.")
        sys.exit(1)
    results_dir = sys.argv[1]
    cycle_idx = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    sys.exit(run(results_dir, cycle_idx))


if __name__ == "__main__":
    main()
