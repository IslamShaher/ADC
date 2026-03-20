#!/usr/bin/env python3
"""
Analyze Cadence/Spectre transient waveforms for SAR ADC testbench.
Parses PSF ASCII tran.tran, runs sanity checks on phases/sampling/codes, and reports issues.
Optional: plot vin, v_top, sample_sw, code_out for first few periods.
"""

import sys
from pathlib import Path
import numpy as np

VDD = 1.0
FS = 100e6  # default; overridden from sim length
T_SAMPLE = 1.0 / FS
PART_DURATION = T_SAMPLE / 14.0  # 14 parts per cycle (1 sample + 12 bits)


def infer_sample_period(t, n_periods=128):
    """Set T_SAMPLE, PART_DURATION, FS, SAMPLING_END_T from sim length (128 periods)."""
    global T_SAMPLE, PART_DURATION, FS, SAMPLING_END_T
    if len(t) > 1 and t[-1] > 0:
        T_SAMPLE = t[-1] / n_periods
        PART_DURATION = T_SAMPLE / 14.0
        FS = 1.0 / T_SAMPLE
        SAMPLING_END_T = PART_DURATION / 2.0  # part 1 first half = sampling window
SAMPLING_END_T = PART_DURATION / 2.0  # default; overwritten by infer_sample_period


def parse_psf_ascii_all_signals(file_path):
    """
    Parse PSF ASCII VALUE section into a dict: signal_key -> list of floats.
    Signal names are normalized to lowercase keys: time, vin, v_top, vref, vcm, sample_sw, code_out, dac_b0..dac_b11.
    Handles both: one value per line ("name" val) and one line per signal with many values ("name" v1 v2 ...).
    """
    with open(file_path, 'r') as f:
        lines = f.readlines()

    in_value = False
    sweep_lines = []
    for line in lines:
        s = line.strip()
        if s == "VALUE":
            in_value = True
            continue
        if in_value and s == "END":
            break
        if in_value:
            sweep_lines.append(s)

    # Normalize name to key: strip quotes, take last part after '.' (e.g. XSAR.code_out -> code_out)
    def to_key(name):
        n = name.strip('"')
        if '.' in n:
            n = n.split('.')[-1]
        n = n.lower()
        # Spectre sometimes flattens hierarchy or uses different names
        if n == 'time' or n.startswith('time'):
            return 'time'
        return n

    signals = {}
    for line in sweep_lines:
        parts = line.split()
        if len(parts) < 2:
            continue
        name = parts[0]
        values = []
        for p in parts[1:]:
            try:
                values.append(float(p))
            except ValueError:
                break
        if not values:
            continue
        key = to_key(name)
        if key in signals:
            # Same signal again: assume one value per line format, append
            if len(values) == 1:
                signals[key].append(values[0])
            else:
                # Replace with new full vector (last occurrence wins for multi-value)
                signals[key] = values
        else:
            if len(values) == 1:
                signals[key] = [values[0]]
            else:
                signals[key] = values

    return signals


def align_signals(signals):
    """Return (t, dict of aligned arrays) with same length. Use 'time' length as reference."""
    if 'time' not in signals:
        return None, {}
    t = np.array(signals['time'])
    n = len(t)
    out = {'time': t}
    for k, v in signals.items():
        if k == 'time':
            continue
        v = np.array(v)
        if len(v) == n:
            out[k] = v
        elif len(v) > n:
            out[k] = v[:n]
        else:
            out[k] = np.resize(v, n)
    return t, out


def phase_at_t(t):
    """For time t (within a period), return part (1..14) and half (1 or 2)."""
    period_time = t - T_SAMPLE * np.floor(t / T_SAMPLE)
    part = 1 + int(period_time / PART_DURATION)
    if part > 14:
        part = 14
    half_duration = PART_DURATION / 2.0
    into_part = period_time - (part - 1) * PART_DURATION
    half = 1 if into_part < half_duration else 2
    return part, half


def check_sample_sw(t, sample_sw):
    """sample_sw should be high only in part 1 first half (~ first 385 ps of each 10 ns)."""
    issues = []
    if sample_sw is None or len(sample_sw) == 0:
        issues.append("sample_sw signal missing")
        return issues
    high_thresh = VDD * 0.5
    n_periods = int(t[-1] / T_SAMPLE) + 1
    for p in range(min(n_periods, 5)):  # check first 5 periods
        t0 = p * T_SAMPLE
        t1 = (p + 1) * T_SAMPLE
        mask = (t >= t0) & (t < t1)
        if not np.any(mask):
            continue
        sw = sample_sw[mask]
        tt = t[mask]
        period_phase = tt - t0
        # Should be high only when period_phase < SAMPLING_END_T
        high_mask = sw > high_thresh
        if np.any(high_mask):
            high_t = period_phase[high_mask]
            if np.any(high_t > SAMPLING_END_T + 50e-12):  # 50 ps tolerance
                issues.append(
                    "sample_sw high outside sampling window (e.g. period %d: max high at %.1f ps, expect < %.1f ps)"
                    % (p, np.max(high_t) * 1e12, SAMPLING_END_T * 1e12)
                )
        # Should be high at least in first half of part 1
        early = period_phase < SAMPLING_END_T
        if np.any(early):
            sw_early = sw[early]
            if np.all(sw_early < high_thresh):
                issues.append("sample_sw never high during sampling half (period %d)" % p)
    return issues


def check_v_top_tracks_vin(t, vin, v_top, sample_sw):
    """When sample_sw is high, v_top should track vin closely."""
    issues = []
    if vin is None or v_top is None or sample_sw is None:
        return issues
    high_thresh = VDD * 0.5
    samp_mask = sample_sw > high_thresh
    if np.sum(samp_mask) < 10:
        issues.append("Too few points with sample_sw high to check v_top vs vin")
        return issues
    err = np.abs(v_top[samp_mask] - vin[samp_mask])
    max_err = np.max(err)
    if max_err > 0.01 * VDD:
        issues.append("v_top does not track vin during sampling: max |v_top-vin| = %.4f V" % max_err)
    return issues


def check_code_out_updates(t, code_out):
    """code_out should show step changes at end of each conversion (every 10 ns)."""
    issues = []
    if code_out is None or len(code_out) < 2:
        issues.append("code_out missing or too short")
        return issues
    # At each period boundary, code can change
    n_periods = min(128, int(t[-1] / T_SAMPLE))
    changes = 0
    for p in range(1, n_periods):
        t_bound = p * T_SAMPLE
        idx = np.searchsorted(t, t_bound)
        if idx >= len(t) or idx < 2:
            continue
        # Compare just before and after boundary
        c_before = code_out[idx - 1]
        c_after = code_out[min(idx, len(code_out) - 1)]
        if abs(c_after - c_before) > 0.001 * VDD:
            changes += 1
    if n_periods > 3 and changes == 0:
        issues.append("code_out does not change between periods (expected 128 different codes)")
    return issues


def check_dac_b_levels(t, signals):
    """dac_b0..dac_b11 should be near 0 or Vdd."""
    issues = []
    for i in range(12):
        key = 'dac_b%d' % i
        if key not in signals:
            continue
        v = signals[key]
        mid = (0 + VDD) / 2
        low = np.sum(v < mid)
        high = np.sum(v >= mid)
        if low + high < len(v) * 0.9:
            issues.append("%s has values not near 0/Vdd" % key)
    return issues


def extract_codes_at_periods(t, code_out, n_samples=128):
    """Return list of 12-bit codes at end of each sample period."""
    if code_out is None or len(code_out) == 0:
        return []
    codes = []
    for n in range(n_samples):
        t_target = (n + 1) * T_SAMPLE - 1e-12
        if t_target > t[-1]:
            break
        idx = np.searchsorted(t, t_target)
        if idx >= len(t):
            idx = len(t) - 1
        v = code_out[idx]
        code_12b = int(round(v / VDD * 4095.0))
        code_12b = max(0, min(4095, code_12b))
        codes.append(code_12b)
    return codes


def main():
    if len(sys.argv) < 2:
        print("Usage: analyze_sar_waveforms.py <results_dir> [--plot]")
        print("  results_dir should contain tb_sar_refbuf_fft.raw/tran.tran")
        print("  --plot: save waveform plots for first 2 periods")
        sys.exit(1)

    results_dir = Path(sys.argv[1])
    do_plot = "--plot" in sys.argv

    raw_dir = None
    for sub in ["tb_sar_refbuf_fft.raw", "tb_sar_ideal_ref.raw", "tb_sar_ideal_ref_ideal_cdac.raw", "tb_sar_ideal_full.raw"]:
        d = results_dir / sub
        if (d / "tran.tran").exists():
            raw_dir = d
            break
    if raw_dir is None:
        raw_dir = results_dir / "tb_sar_refbuf_fft.raw"
    tran_file = raw_dir / "tran.tran"
    if not tran_file.exists():
        print("Error: %s not found" % tran_file)
        sys.exit(1)

    print("=" * 60)
    print("SAR ADC waveform analysis (Cadence transient)")
    print("=" * 60)

    signals = parse_psf_ascii_all_signals(tran_file)
    if not signals:
        print("Error: no signals parsed from VALUE section")
        sys.exit(1)

    print("\nSignals found: %s" % ", ".join(sorted(signals.keys())))

    t, aligned = align_signals(signals)
    if t is None or len(t) == 0:
        print("Error: could not align time/signals")
        sys.exit(1)
    infer_sample_period(t)
    print("Time points: %d (%.3f ns to %.3f ns)" % (len(t), t[0] * 1e9, t[-1] * 1e9))

    # Sanity checks
    issues = []
    issues.extend(check_sample_sw(t, aligned.get('sample_sw')))
    issues.extend(check_v_top_tracks_vin(t, aligned.get('vin'), aligned.get('v_top'), aligned.get('sample_sw')))
    issues.extend(check_code_out_updates(t, aligned.get('code_out')))
    issues.extend(check_dac_b_levels(t, aligned))

    # Codes
    code_out = aligned.get('code_out')
    codes = extract_codes_at_periods(t, code_out, 128)
    print("\n12-bit codes extracted: %d (expected 128)" % len(codes))
    if len(codes) >= 4:
        print("  First 4 codes: %s" % codes[:4])
        print("  Code range: %d .. %d" % (min(codes), max(codes)))

    # Report
    print("\n--- Debug / issues ---")
    if not issues:
        print("No issues detected from waveform checks.")
    else:
        for i, issue in enumerate(issues, 1):
            print("  %d. %s" % (i, issue))

    # Optional plot
    if do_plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            t_ns = t * 1e9
            # 6 panels: vin/v_top, clk+sample_sw, code_out, MSB DAC, LSB DAC, vref
            fig, axes = plt.subplots(6, 1, sharex=True, figsize=(10, 12))
            # First N periods (set via --plot=N, default 5)
            n_plot = 5
            for a in sys.argv:
                if a.startswith("--plot="):
                    try:
                        n_plot = int(a.split("=")[1])
                    except ValueError:
                        pass
                    break
                elif a == "--plot":
                    n_plot = 5
            t_max_plot = n_plot * T_SAMPLE
            mask = t <= t_max_plot
            tt = t_ns[mask]

            # Panel 0: vin and v_top
            if aligned.get('vin') is not None:
                axes[0].plot(tt, aligned['vin'][mask], label='vin')
            if aligned.get('v_top') is not None:
                axes[0].plot(tt, aligned['v_top'][mask], label='v_top')
            axes[0].set_ylabel('V')
            axes[0].legend(loc='upper right')
            axes[0].set_title(f'vin, v_top (first {n_plot} periods)')
            axes[0].grid(True, alpha=0.3)

            # Panel 1: clk and sample_sw
            if aligned.get('clk') is not None:
                axes[1].plot(tt, aligned['clk'][mask], label='clk')
            if aligned.get('sample_sw') is not None:
                axes[1].plot(tt, aligned['sample_sw'][mask], label='sample_sw')
            axes[1].set_ylabel('clk / samp')
            axes[1].legend(loc='upper right')
            axes[1].grid(True, alpha=0.3)

            # Panel 2: code_out
            if code_out is not None:
                axes[2].plot(tt, aligned['code_out'][mask], label='code_out')
            axes[2].set_ylabel('code_out')
            axes[2].legend(loc='upper right')
            axes[2].grid(True, alpha=0.3)

            # Panel 3: MSB DAC controls (dac_b11..dac_b8)
            for i in range(11, 7, -1):
                key = f'dac_b{i}'
                if aligned.get(key) is not None:
                    axes[3].step(tt, aligned[key][mask], where='post', label=key)
            axes[3].set_ylabel('DAC MSBs')
            axes[3].legend(loc='upper right')
            axes[3].grid(True, alpha=0.3)

            # Panel 4: LSB DAC controls (dac_b7..dac_b0)
            for i in range(7, -1, -1):
                key = f'dac_b{i}'
                if aligned.get(key) is not None:
                    axes[4].step(tt, aligned[key][mask], where='post', label=key)
            axes[4].set_ylabel('DAC LSBs')
            axes[4].legend(loc='upper right')
            axes[4].grid(True, alpha=0.3)

            # Panel 5: vref
            if aligned.get('vref') is not None:
                axes[5].plot(tt, aligned['vref'][mask], label='vref')
            axes[5].set_xlabel('Time (ns)')
            axes[5].set_ylabel('vref')
            axes[5].legend(loc='upper right')
            axes[5].grid(True, alpha=0.3)

            plt.tight_layout()
            plot_path = results_dir / "sar_waveforms_first_periods.png"
            fig.savefig(plot_path, dpi=150)
            plt.close()
            print("\nPlot saved: %s" % plot_path)
        except Exception as e:
            print("Plot failed: %s" % e)

    print("\n" + "=" * 60)
    return 0 if not issues else 1


def gen_synthetic_tran(results_dir):
    """Write a minimal PSF-style tran.tran for testing (2 periods, ideal behavior)."""
    raw_dir = results_dir / "tb_sar_refbuf_fft.raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    tran_file = raw_dir / "tran.tran"
    dt = 20e-12  # 20 ps step
    t_end = 2 * T_SAMPLE
    n = int(t_end / dt) + 1
    t = np.linspace(0, t_end, n)
    fin = 11.0 / 128.0 * FS
    vin = 0.5 + 0.4 * np.sin(2 * np.pi * fin * t)
    # sample_sw = 1 only in part 1 first half
    sample_sw = np.zeros_like(t)
    for i in range(len(t)):
        pt = t[i] - T_SAMPLE * np.floor(t[i] / T_SAMPLE)
        part = 1 + int(pt / PART_DURATION)
        half = 1 if (pt - (part - 1) * PART_DURATION) < PART_DURATION / 2 else 2
        if part == 1 and half == 1:
            sample_sw[i] = VDD
    v_top = vin * (sample_sw > 0.5) + 0.5 * (sample_sw <= 0.5)  # tracks vin when sampling
    code_out = (2047.5 / 4095.0) * VDD * np.ones_like(t)
    for i in range(1, len(t)):
        period = int(t[i] / T_SAMPLE)
        if period > 0 and t[i] - period * T_SAMPLE > T_SAMPLE - 100e-12:
            code_out[i] = (2000 + period * 5) / 4095.0 * VDD  # fake step per period
    vref = 0.85 * np.ones_like(t)
    vcm = 0.5 * np.ones_like(t)
    lines = ["VALUE", "END"]
    # One value per line format (common in Spectre)
    for i in range(n):
        lines.insert(-1, '"time" %s' % t[i])
        lines.insert(-1, '"vin" %s' % vin[i])
        lines.insert(-1, '"v_top" %s' % v_top[i])
        lines.insert(-1, '"vref" %s' % vref[i])
        lines.insert(-1, '"vcm" %s' % vcm[i])
        lines.insert(-1, '"sample_sw" %s' % sample_sw[i])
        lines.insert(-1, '"code_out" %s' % code_out[i])
    with open(tran_file, 'w') as f:
        f.write("\n".join(lines))
    print("Wrote synthetic %s (%d points)" % (tran_file, n))
    return tran_file


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--gen-synthetic":
        out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("ADC/System/results/tb_sar_refbuf_fft")
        out_dir.mkdir(parents=True, exist_ok=True)
        gen_synthetic_tran(out_dir)
        # Run analysis on it
        sys.argv = [sys.argv[0], str(out_dir), "--plot"]
        sys.exit(main())
    sys.exit(main())
