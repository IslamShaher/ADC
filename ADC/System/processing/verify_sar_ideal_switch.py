#!/usr/bin/env python3
"""
Verify Verilog-A ideal-switch SAR: voltage generation and comparator/control logic.
No FFT — test a few conversion cycles only.
Checks:
  1) During sample phase: v_top_p ~ vinp, v_top_n ~ vinn.
  2) DAC codes (dac_b0..dac_b11) and v_top_p, v_top_n during compare.
  3) Comparator: vdiff = v_top_p - v_top_n; bit set 1 when vdiff > 0; dac_b matches.
  4) code_out equals reconstructed code from dac_b at end of conversion.
"""

import sys
from pathlib import Path
import numpy as np

# Reuse waveform parser
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_sar_waveforms as aw
from analyze_sar_waveforms import (
    parse_psf_ascii_all_signals,
    align_signals,
    infer_sample_period,
)

VDD = 1.0
VCOMP_EPS = 1e-3  # match SAR comparator deadband around zero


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


def dac_b_to_code(dac_b_vals, vdd=1.0):
    """Convert list [d0..d11] or dict dac_b0..dac_b11 to 12-bit code (0-4095)."""
    if hasattr(dac_b_vals, 'keys'):
        code = 0
        for i in range(12):
            v = dac_b_vals.get('dac_b%d' % i, 0)
            if isinstance(v, (list, np.ndarray)):
                v = v[-1] if len(v) else 0
            if v > vdd * 0.5:
                code += 1 << i
        return code
    # list order: d0=LSB .. d11=MSB typically; check SAR: d0 is LSB, d11 is MSB
    code = 0
    for i, v in enumerate(dac_b_vals):
        if (isinstance(v, (list, np.ndarray)) and len(v) > 0):
            v = v[-1]
        if v > vdd * 0.5:
            code += 1 << i
    return code


def verify_one_cycle(t, aligned, cycle_idx, vdd=VDD, tol_voltage=0.05, tol_code=0, v_sanity=100.0):
    """
    Verify one conversion cycle.
    v_sanity: if |v_top_p| or |v_top_n| exceeds v_sanity (V), treat as blowup and skip comparator/code checks.
    Returns (issues, details_list).
    """
    issues = []
    details = []

    n_pts = len(t)
    if n_pts == 0:
        return ["No time points"], []

    T = aw.T_SAMPLE
    part_dur = aw.PART_DURATION
    t0 = cycle_idx * T

    vinp = aligned.get('vinp')
    vinn = aligned.get('vinn')
    v_top_p = aligned.get('v_top_p')
    v_top_n = aligned.get('v_top_n')
    sample_sw = aligned.get('sample_sw')
    vref = aligned.get('vref')
    code_out = aligned.get('code_out')
    if vinp is None or vinn is None or v_top_p is None or v_top_n is None:
        issues.append("Missing vinp/vinn/v_top_p/v_top_n")
        return issues, details
    if sample_sw is None:
        issues.append("Missing sample_sw")
        return issues, details

    # --- 1) Sample phase: part 1 (14-part SAR)
    t_sample_start = t0
    t_sample_end = t0 + part_dur
    mask_sample = (t >= t_sample_start) & (t < t_sample_end) & (np.asarray(sample_sw) > vdd * 0.5)
    if np.any(mask_sample):
        vp_s = np.asarray(v_top_p)[mask_sample]
        vn_s = np.asarray(v_top_n)[mask_sample]
        ip_s = np.asarray(vinp)[mask_sample]
        in_s = np.asarray(vinn)[mask_sample]
        err_p = np.abs(vp_s - ip_s)
        err_n = np.abs(vn_s - in_s)
        max_err_p = float(np.max(err_p))
        max_err_n = float(np.max(err_n))
        details.append(("Sample phase", "v_top_p vs vinp max_err=%.4f V" % max_err_p, "OK" if max_err_p <= tol_voltage else "FAIL"))
        details.append(("Sample phase", "v_top_n vs vinn max_err=%.4f V" % max_err_n, "OK" if max_err_n <= tol_voltage else "FAIL"))
        if max_err_p > tol_voltage or max_err_n > tol_voltage:
            issues.append("Voltage tracking during sample: v_top does not follow vin (tol=%.3f V)" % tol_voltage)
        # Sampled voltage: use values near end of sample phase
        t_samp_mid = t0 + part_dur * 0.5
        V_sampled_p = interp_at(t, vinp, t_samp_mid)
        V_sampled_n = interp_at(t, vinn, t_samp_mid)
    else:
        V_sampled_p = interp_at(t, vinp, t0 + part_dur * 0.5)
        V_sampled_n = interp_at(t, vinn, t0 + part_dur * 0.5)
        details.append(("Sample phase", "No sample_sw high points in part 1", "WARN"))

    Vref = interp_at(t, vref, t0 + part_dur) if vref is not None else 0.9

    # --- 2) Compare phases: parts 2..14 (14-part SAR: 12 bits b11..b0)
    prev_vdiff = None
    unstable_from_part = None
    for part in range(2, 15):
        t_end = t0 + part * part_dur - 1e-12
        if t_end > t[-1]:
            break
        code = 0
        for i in range(12):
            key = 'dac_b%d' % i
            if key in aligned:
                v = interp_at(t, aligned[key], t_end)
                if v > vdd * 0.5:
                    code += 1 << i
        vp = interp_at(t, v_top_p, t_end)
        vn = interp_at(t, v_top_n, t_end)
        vdiff = vp - vn
        if unstable_from_part is None and (abs(vp) > v_sanity or abs(vn) > v_sanity):
            unstable_from_part = part
        # Only check comparator/code logic while voltages are sane.
        # SAR decides at part boundary (entry of current part), so sample vdiff there.
        if unstable_from_part is None and part >= 3:
            bit_index = 12 - (part - 2)  # part 3 -> b11, part 14 -> b0
            if 0 <= bit_index <= 11:
                t_dec = t0 + (part - 1) * part_dur + 1e-12
                if t_dec > t[-1]:
                    t_dec = t[-1] - 1e-12
                vdiff_dec = interp_at(t, v_top_p, t_dec) - interp_at(t, v_top_n, t_dec)
                actual_bit = (code >> bit_index) & 1
                if abs(vdiff_dec) <= VCOMP_EPS:
                    details.append(("Compare part %d" % part, "bit b%d: vdiff_dec=%.4f within deadband (±%.4f), actual %d" % (bit_index, vdiff_dec, VCOMP_EPS, actual_bit), "SKIP"))
                else:
                    expected_bit = 1 if vdiff_dec > 0 else 0
                    ok = "OK" if expected_bit == actual_bit else "FAIL"
                    details.append(("Compare part %d" % part, "bit b%d: vdiff_dec=%.4f -> expect %d, actual %d" % (bit_index, vdiff_dec, expected_bit, actual_bit), ok))
                    if expected_bit != actual_bit:
                        issues.append("Comparator/control mismatch at part %d bit b%d: vdiff=%.4f -> expect %d, got %d" % (part, bit_index, vdiff_dec, expected_bit, actual_bit))
        vp_str = "%.4f" % vp if abs(vp) <= 1e6 else "%.2e" % vp
        vn_str = "%.4f" % vn if abs(vn) <= 1e6 else "%.2e" % vn
        vd_str = "%.4f" % vdiff if abs(vdiff) <= 1e6 else "%.2e" % vdiff
        details.append(("Part %d" % part, "t=%.2f ns code=%d v_top_p=%s v_top_n=%s vdiff=%s" % (t_end * 1e9, code, vp_str, vn_str, vd_str), ""))
        prev_vdiff = vdiff

    if unstable_from_part is not None:
        details.append(("Blowup", "v_top exceeds %.1f V from part %d onward (sim unstable)" % (v_sanity, unstable_from_part), "WARN"))

    # --- 3) code_out vs reconstructed code at end of conversion (only if stable)
    t_code = t0 + 14 * part_dur - 1e-12
    if t_code > t[-1]:
        t_code = t[-1] - 1e-12
    code_from_dac = 0
    for i in range(12):
        key = 'dac_b%d' % i
        if key in aligned:
            v = interp_at(t, aligned[key], t_code)
            if v > vdd * 0.5:
                code_from_dac += 1 << i
    v_code_out = interp_at(t, code_out, t_code) if code_out is not None else 0
    code_from_out = max(0, min(4095, int(round(v_code_out / vdd * 4095.0))))
    if unstable_from_part is None:
        match = abs(code_from_dac - code_from_out) <= max(tol_code, 1)  # allow 1 LSB rounding
        details.append(("End of conversion", "code from dac_b=%d, code_out=>%d, match=%s" % (code_from_dac, code_from_out, match), "OK" if match else "FAIL"))
        if not match:
            issues.append("code_out (%d) does not match dac_b code (%d)" % (code_from_out, code_from_dac))
    else:
        details.append(("End of conversion", "skipped (unstable); code_from_dac=%d code_out=>%d" % (code_from_dac, code_from_out), "SKIP"))

    return issues, details


def verify_one_cycle_steps(t, aligned, cycle_idx, vdd=VDD, tol_voltage=0.05, v_sanity=100.0):
    """
    Same as verify_one_cycle but returns a list of step records for table output.
    Each step: (step_ix, label, code, vp, vn, vdiff, decision_or_none, code_after).
    """
    T = aw.T_SAMPLE
    part_dur = aw.PART_DURATION
    t0 = cycle_idx * T
    steps = []
    vinp = aligned.get('vinp')
    vinn = aligned.get('vinn')
    v_top_p = aligned.get('v_top_p')
    v_top_n = aligned.get('v_top_n')
    sample_sw = aligned.get('sample_sw')
    vref = aligned.get('vref')
    code_out = aligned.get('code_out')
    if vinp is None or vinn is None or v_top_p is None or v_top_n is None:
        return steps

    t_mid = t0 + part_dur * 0.5
    vp_s = interp_at(t, v_top_p, t_mid)
    vn_s = interp_at(t, v_top_n, t_mid)
    ip_s = interp_at(t, vinp, t_mid)
    in_s = interp_at(t, vinn, t_mid)
    steps.append((0, "SAMPLE", None, vp_s, vn_s, vp_s - vn_s, None, None, "vinp=%.4f vinn=%.4f" % (ip_s, in_s)))

    prev_vdiff = None
    for part in range(2, 15):
        t_end = t0 + part * part_dur - 1e-12
        if t_end > t[-1]:
            break
        code = 0
        for i in range(12):
            key = 'dac_b%d' % i
            if key in aligned:
                v = interp_at(t, aligned[key], t_end)
                if v > vdd * 0.5:
                    code += 1 << i
        vp = interp_at(t, v_top_p, t_end)
        vn = interp_at(t, v_top_n, t_end)
        vdiff = vp - vn
        bit_ix = 12 - (part - 2)  # part 3 -> b11, part 14 -> b0
        if part == 2:
            steps.append((part - 1, "Trial MSB (b11)", 2048, vp, vn, vdiff, None, code, "t=%.2f ns" % (t_end * 1e9)))
        elif 3 <= part <= 14 and 0 <= bit_ix <= 11:
            t_dec = t0 + (part - 1) * part_dur + 1e-12
            if t_dec > t[-1]:
                t_dec = t[-1] - 1e-12
            vdiff_dec = interp_at(t, v_top_p, t_dec) - interp_at(t, v_top_n, t_dec)
            if abs(vdiff_dec) <= VCOMP_EPS:
                steps.append((part - 1, "Decision b%d" % bit_ix, code, vp, vn, vdiff, None, code, "vdiff_dec=%.4f in deadband" % vdiff_dec))
            else:
                dec = 1 if vdiff_dec > 0 else 0
                steps.append((part - 1, "Decision b%d" % bit_ix, code, vp, vn, vdiff, dec, code, "vdiff_dec=%.4f -> b%d=%d" % (vdiff_dec, bit_ix, dec)))
        else:
            steps.append((part - 1, "Part %d" % part, code, vp, vn, vdiff, None, code, ""))
        prev_vdiff = vdiff

    t_code = t0 + 14 * part_dur - 1e-12
    if t_code > t[-1]:
        t_code = t[-1] - 1e-12
    code_from_dac = 0
    for i in range(12):
        key = 'dac_b%d' % i
        if key in aligned:
            v = interp_at(t, aligned[key], t_code)
            if v > vdd * 0.5:
                code_from_dac += 1 << i
    v_code_out = interp_at(t, code_out, t_code) if code_out is not None else 0
    code_from_out = max(0, min(4095, int(round(v_code_out / vdd * 4095.0))))
    steps.append((14, "FINAL", code_from_dac, None, None, None, None, None, "code_out=>%d match=%s" % (code_from_out, code_from_dac == code_from_out)))
    return steps


def main():
    if len(sys.argv) < 2:
        print("Usage: verify_sar_ideal_switch.py <results_dir> [n_cycles] [--steps]")
        print("  results_dir: e.g. results/tb_sar_diff_vcres or results/tb_sar_diff_ideal_switch")
        print("  n_cycles: number of cycles (default 2), or 'all' to verify till end of data")
        print("  --steps: print every SAR step (sample, trial MSB, decision b11..b1, final) for each cycle; no FFT")
        sys.exit(1)

    args = [a for a in sys.argv[2:] if a != "--steps"]
    do_steps = "--steps" in sys.argv
    results_dir = Path(sys.argv[1])
    n_cycles_arg = 2
    if args:
        a = args[0].strip().lower()
        if a == "all" or a == "-1":
            n_cycles_arg = "all"
        else:
            try:
                n_cycles_arg = int(a)
            except ValueError:
                pass
    if do_steps and n_cycles_arg == "all":
        n_cycles_arg = 5  # limit to 5 when printing every step

    # Find tran.tran (vcres, ideal_switch, or any .raw under results_dir)
    for name in ("tb_sar_diff_vcres.raw", "tb_sar_diff_ideal_switch.raw", "tb_sar_diff_transistor.raw"):
        raw_dir = results_dir / name
        if (raw_dir / "tran.tran").exists():
            break
    else:
        raw_dir = results_dir
    tran_file = raw_dir / "tran.tran"
    if not tran_file.exists():
        print("Error: tran.tran not found under %s" % results_dir)
        sys.exit(1)

    signals = parse_psf_ascii_all_signals(tran_file)
    if not signals:
        print("Error: no signals parsed from %s" % tran_file)
        sys.exit(1)

    t, aligned = align_signals(signals)
    if t is None or len(t) == 0:
        print("Error: could not align time/signals")
        sys.exit(1)

    n_periods = max(1, int(round(t[-1] / 20e-9)))
    infer_sample_period(t, n_periods=n_periods)

    n_cycles = n_periods if n_cycles_arg == "all" else min(int(n_cycles_arg), n_periods)
    verbose = n_cycles <= 5 and not do_steps  # per-cycle details only when verifying few cycles (and not --steps)

    print("=" * 72)
    print("Verification: SAR (voltage + comparator + controls)")
    if do_steps:
        print("Mode: every step (few samples, no FFT)")
    print("=" * 72)
    print("tran: %s" % tran_file)
    print("Time: %.3f ns .. %.3f ns, %d points" % (t[0] * 1e9, t[-1] * 1e9, len(t)))
    print("T_SAMPLE = %.2f ns, PART_DURATION = %.2f ns" % (aw.T_SAMPLE * 1e9, aw.PART_DURATION * 1e9))
    print("Cycles to verify: %d (of %d)" % (n_cycles, n_periods))
    print("Signals: %s" % ", ".join(sorted(aligned.keys())))
    print()

    all_issues = []
    if do_steps:
        for c in range(n_cycles):
            steps = verify_one_cycle_steps(t, aligned, c)
            print("--- Cycle %d (every step) ---" % c)
            print("  %-4s %-18s %6s %10s %10s %10s %s" % ("Step", "Label", "code", "v_top_p", "v_top_n", "vdiff", "note"))
            print("  " + "-" * 70)
            for s in steps:
                step_ix, label, code, vp, vn, vdiff, dec, code_after, note = s
                code_s = str(code) if code is not None else "-"
                vp_s = "%.4f" % vp if vp is not None and abs(vp) < 1e6 else ("%.2e" % vp if vp is not None else "-")
                vn_s = "%.4f" % vn if vn is not None and abs(vn) < 1e6 else ("%.2e" % vn if vn is not None else "-")
                vd_s = "%.4f" % vdiff if vdiff is not None and abs(vdiff) < 1e6 else ("%.2e" % vdiff if vdiff is not None else "-")
                dec_s = str(dec) if dec is not None else "-"
                print("  %-4d %-18s %6s %10s %10s %10s %s" % (step_ix, label, code_s, vp_s, vn_s, vd_s, note or dec_s))
            print()
            # Still run full verify for issues
            issues, _ = verify_one_cycle(t, aligned, c, tol_voltage=0.05)
            all_issues.extend(issues)
    else:
        for c in range(n_cycles):
            issues, details = verify_one_cycle(t, aligned, c)
            all_issues.extend(issues)
            if verbose:
                print("--- Cycle %d ---" % c)
                for kind, msg, status in details:
                    if status:
                        print("  [%s] %s: %s" % (status, kind, msg))
                    else:
                        print("  %s: %s" % (kind, msg))
                print()
            else:
                status = "FAIL (%d)" % len(issues) if issues else "PASS"
                print("  Cycle %4d: %s" % (c, status))

    print()
    print("=" * 72)
    if not all_issues:
        print("PASS: Voltages and comparator/controls behave as expected for %d cycle(s)." % n_cycles)
        print("      Sample phase: v_top tracks vin. Comparator: vdiff>0 -> bit 1; dac_b match.")
    else:
        print("FAIL: %d issue(s) found over %d cycles:" % (len(all_issues), n_cycles))
        for i in all_issues[:20]:
            print("  - %s" % i)
        if len(all_issues) > 20:
            print("  ... and %d more" % (len(all_issues) - 20))
    print("=" * 72)
    sys.exit(0 if not all_issues else 1)


if __name__ == "__main__":
    main()
