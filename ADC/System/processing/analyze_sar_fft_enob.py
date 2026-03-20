#!/usr/bin/env python3
"""
Extract 128 12-bit SAR ADC codes from transient results, run FFT, compute SINAD and ENOB.
Assumes fs=100e6, 128 samples, f_in = 11/128*100e6 (bin 11), coherent sampling.
"""

import sys
from pathlib import Path
import numpy as np

VDD = 1.0
N_SAMPLES = 128
BIN_IN = 11  # coherent: f_in = BIN_IN/N_SAMPLES * FS
# T_SAMPLE and FS set from sim length (infer_sample_period)
T_SAMPLE = 1.0 / 100e6  # default; overwritten
FS = 100e6


def parse_psf_ascii_tran(file_path):
    """Parse PSF ASCII: return time_data, code_out_data, conv_done_data, conv_edge_data.
    Handles: 'time', 'code_out', 'conv_done', and 'conv_edge' (hierarchical names allowed).
    Handles both one value per line and one line per signal with many values.
    """
    with open(file_path, 'r') as f:
        lines = f.readlines()

    in_value = False
    sweep_data = []
    for line in lines:
        s = line.strip()
        if s == "VALUE":
            in_value = True
            continue
        if in_value and s == "END":
            break
        if in_value:
            sweep_data.append(s)

    time_data = []
    code_data = []
    conv_done_data = []
    conv_edge_data = []
    for line in sweep_data:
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
        # time: exact or starts with "time"
        if name == '"time"' or (name.startswith('"') and 'time' in name.lower() and name.endswith('"')):
            if len(values) == 1:
                time_data.append(values[0])
            else:
                time_data = values
            continue
        # code_out: hierarchical or plain
        if 'code_out' in name:
            if len(values) == 1:
                code_data.append(values[0])
            else:
                code_data = values
            continue
        # conv_done anchor: hierarchical or plain
        if 'conv_done' in name:
            if len(values) == 1:
                conv_done_data.append(values[0])
            else:
                conv_done_data = values
            continue
        # conv_edge anchor: hierarchical or plain
        if 'conv_edge' in name:
            if len(values) == 1:
                conv_edge_data.append(values[0])
            else:
                conv_edge_data = values
            continue

    return time_data, code_data, conv_done_data, conv_edge_data


def extract_codes_deterministic(time_data, code_data, anchor_data, anchor_name, n_samples, t_period):
    """Deterministic extraction using code_out transition timing per conversion window.

    Event per window:
      - Primary: anchor rising edge in [n*T, (n+1)*T), then sample code_out at edge.
      - Fallback: if no edge, sample at end of window.
    """
    t = np.array(time_data, dtype=float)
    c = np.array(code_data, dtype=float)
    if len(t) == 0 or len(c) == 0:
        return [], {"edge_windows": 0, "fallback_windows": 0}
    n_pts = min(len(t), len(c))
    t = t[:n_pts]
    c = c[:n_pts]

    anchor_arr = None
    if anchor_data:
        anchor_arr = np.array(anchor_data, dtype=float)[:n_pts]
    vth = 0.5 * VDD
    codes = []
    anchor_windows = 0
    fallback_windows = 0
    anchor_phases = []

    for n in range(n_samples):
        t0 = n * t_period
        t1 = (n + 1) * t_period
        if t0 >= t[-1]:
            break
        if n == n_samples - 1:
            mask = (t >= t0) & (t <= t1)
        else:
            mask = (t >= t0) & (t < t1)
        idxs = np.where(mask)[0]
        if len(idxs) == 0:
            continue

        if anchor_arr is not None:
            win_anchor = anchor_arr[idxs]
            rise_rel = np.where((win_anchor[:-1] < vth) & (win_anchor[1:] >= vth))[0]
        else:
            rise_rel = np.array([], dtype=int)

        if len(rise_rel) > 0:
            # sample right after first anchor rising edge in the window
            rel_pick = min(rise_rel[0] + 1, len(idxs) - 1)
            pick_idx = idxs[rel_pick]
            anchor_windows += 1
            anchor_phases.append((t[pick_idx] - t0) / t_period)
        else:
            # deterministic fallback: end-of-window hold value
            pick_idx = idxs[-1]
            fallback_windows += 1

        code_12b = int(round(c[pick_idx] / VDD * 4095.0))
        code_12b = max(0, min(4095, code_12b))
        codes.append(code_12b)

    meta = {
        "anchor": f"{anchor_name}_rising_edge" if anchor_arr is not None else "window_end_fallback_only",
        "anchor_windows": anchor_windows,
        "fallback_windows": fallback_windows,
        "mean_anchor_phase": float(np.mean(anchor_phases)) if anchor_phases else None,
    }
    return codes, meta


def compute_sinad_enob(codes, n_fft, bin_signal, apply_window=True):
    """
    codes: integer codes 0-4095. Normalize: x = (code - 2047.5) / 2047.5 (AC-centered).
    SINAD = P_signal / (P_noise + P_distortion). Exclude DC (bin 0) from noise.
    ENOB = (SINAD_dB - 1.76) / 6.02
    """
    x = np.array(codes, dtype=float)
    x = (x - 2047.5) / 2047.5  # full-scale normalized, zero-centered
    if apply_window:
        x = x * np.hanning(len(x))
    n = len(x)
    if n != n_fft:
        x = np.resize(x, n_fft)
    fft = np.fft.fft(x)
    fft_mag_sq = np.abs(fft) ** 2
    # Real FFT: fundamental at bin_signal and n_fft - bin_signal
    bin_neg = n_fft - bin_signal if bin_signal > 0 else 0
    P_signal = fft_mag_sq[bin_signal] + (fft_mag_sq[bin_neg] if bin_neg != bin_signal else 0)
    # Noise+distortion: all bins except fundamental AND DC (per standard practice)
    P_noise_distortion = np.sum(fft_mag_sq) - P_signal - fft_mag_sq[0]
    if P_noise_distortion <= 0:
        P_noise_distortion = 1e-30
    SINAD_dB = 10.0 * np.log10(P_signal / P_noise_distortion + 1e-30)
    ENOB = (SINAD_dB - 1.76) / 6.02
    return SINAD_dB, ENOB, fft_mag_sq


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    use_ideal = "--ideal-codes" in sys.argv
    if not args and not use_ideal:
        print("Usage: analyze_sar_fft_enob.py <results_dir> [--ideal-codes]")
        print("  --ideal-codes: use synthetic ideal 12-bit coherent sine (9+ ENOB)")
        sys.exit(1)
    results_dir = Path(args[0]) if args else Path(".")
    raw_dir = None
    for sub in ["tb_sar_diff_vcres.raw", "tb_sar_diff_ideal_switch.raw", "tb_sar_diff_ideal_cdac_va.raw", "tb_sar_diff_transistor.raw", "tb_sar_diff_ideal_cdac.raw", "tb_sar_diff_ideal.raw", "tb_sar_refbuf_fft.raw", "tb_sar_ideal_ref.raw", "tb_sar_ideal_ref_ideal_cdac.raw", "tb_sar_ideal_full.raw"]:
        d = results_dir / sub
        if (d / "tran.tran").exists():
            raw_dir = d
            break
    if raw_dir is None:
        raw_dir = results_dir / "tb_sar_refbuf_fft.raw"
    tran_file = raw_dir / "tran.tran"
    if not use_ideal and not tran_file.exists():
        print(f"Error: {tran_file} not found")
        sys.exit(1)

    print("=" * 60)
    print("SAR ADC FFT / ENOB Analysis (128 samples, coherent)" + (" [IDEAL CODES]" if use_ideal else ""))
    print("=" * 60)

    if use_ideal:
        n = N_SAMPLES
        ideal = 2047.5 + 1800 * np.sin(2 * np.pi * BIN_IN / n * np.arange(n))
        codes = np.clip(np.round(ideal), 0, 4095).astype(int)
        T_SAMPLE = 1.0 / 50e6
        FS = 50e6
    else:
        time_data, code_data, conv_done_data, conv_edge_data = parse_psf_ascii_tran(tran_file)
        if not time_data or not code_data:
            print("Error: could not parse time or code_out from tran.tran")
            sys.exit(1)
        n_pts = min(len(time_data), len(code_data))
        if n_pts == 0:
            sys.exit(1)
        if len(time_data) != len(code_data):
            print(f"Note: time has {len(time_data)} points, code_out has {len(code_data)}")
        time_data = time_data[:n_pts]
        code_data = code_data[:n_pts]
        t_arr = np.array(time_data)
        if t_arr[-1] > 0:
            T_SAMPLE = t_arr[-1] / N_SAMPLES
            FS = 1.0 / T_SAMPLE
        conv_done_data = conv_done_data[:n_pts]
        conv_edge_data = conv_edge_data[:n_pts]
        if conv_edge_data:
            anchor_data = conv_edge_data
            anchor_name = "conv_edge"
        else:
            anchor_data = conv_done_data
            anchor_name = "conv_done"
        codes, extract_meta = extract_codes_deterministic(time_data, code_data, anchor_data, anchor_name, N_SAMPLES, T_SAMPLE)
    print(f"T_SAMPLE = {T_SAMPLE*1e9:.2f} ns, FS = {FS/1e6:.2f} MS/s")
    if not use_ideal:
        print(
            f"Extraction anchor: {extract_meta['anchor']}; "
            f"fallback=end-of-window. anchor_windows={extract_meta['anchor_windows']}, "
            f"fallback_windows={extract_meta['fallback_windows']}"
        )
        if extract_meta.get("mean_anchor_phase") is not None:
            print(f"Mean anchor phase in window: {extract_meta['mean_anchor_phase']:.4f} * T_SAMPLE")
    if len(codes) < N_SAMPLES:
        print(f"Warning: got {len(codes)} codes, expected {N_SAMPLES}")

    n_fft = min(len(codes), N_SAMPLES)
    codes = codes[:n_fft]

    # No window for coherent sampling (11 cycles in 128 pts); window would spread signal
    SINAD_dB, ENOB, fft_mag_sq = compute_sinad_enob(codes, n_fft, BIN_IN, apply_window=False)

    print(f"\nSamples used: {n_fft}")
    print(f"Code range: {min(codes)} .. {max(codes)}")
    print(f"SINAD: {SINAD_dB:.2f} dB")
    print(f"ENOB: {ENOB:.2f} bits")
    print(f"  (ENOB = (SINAD - 1.76) / 6.02; ENOBfs if input is full-scale)")

    # Bin table (first 65 bins = DC + Nyquist)
    freqs_hz = np.fft.rfftfreq(n_fft, 1.0 / FS)
    mag_sq_half = fft_mag_sq[: n_fft // 2 + 1]
    P_fullscale = (n_fft / 2) ** 2
    mag_dBFS = 10 * np.log10(mag_sq_half / P_fullscale + 1e-60)
    print("\n--- FFT bin table (magnitude^2, dBFS) ---")
    print("bin    freq(MHz)    mag_sq       dBFS        note")
    table_lines = []
    for k in range(n_fft // 2 + 1):
        note = "DC" if k == 0 else "fundamental" if k == BIN_IN else ""
        line = f"{k:3d}   {freqs_hz[k]/1e6:10.4f}   {mag_sq_half[k]:12.2f}   {mag_dBFS[k]:7.2f}   {note}"
        print(line)
        table_lines.append(f"{k},{freqs_hz[k]/1e6:.6f},{mag_sq_half[k]:.4f},{mag_dBFS[k]:.2f},{note}")
    table_file = results_dir / "sar_fft_bin_table.csv"
    try:
        with open(table_file, "w") as f:
            f.write("bin,freq_MHz,mag_sq,dBFS,note\n")
            f.write("\n".join(table_lines))
        print(f"\nFull table saved: {table_file}")
    except (PermissionError, OSError):
        pass

    # SFDR (largest spur excluding fundamental)
    freqs = np.fft.fftfreq(n_fft)
    mag_sq = fft_mag_sq[: n_fft // 2 + 1]
    mag_sq[0] = 0
    mag_sq[BIN_IN] = 0
    if np.max(mag_sq) > 0:
        spur_bin = np.argmax(mag_sq)
        P_spur = fft_mag_sq[spur_bin]
        P_sig = fft_mag_sq[BIN_IN]
        SFDR_dB = 10.0 * np.log10(P_sig / P_spur + 1e-30)
        print(f"SFDR: {SFDR_dB:.2f} dB (vs bin {spur_bin})")

    # Save codes for debugging
    codes_file = results_dir / "sar_128_codes.txt"
    with open(codes_file, "w") as f:
        f.write("\n".join(str(c) for c in codes))
    print(f"\nCodes saved to {codes_file}")

    # Spectrum plot (dBFS, mark fundamental, exclude DC for display)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 1, figsize=(10, 5))
        freqs_hz = np.fft.rfftfreq(n_fft, 1.0 / FS) / 1e6
        mag_sq_half = fft_mag_sq[: n_fft // 2 + 1].copy()
        P_fullscale = (n_fft / 2) ** 2  # full-scale sine FFT power
        mag_dBFS = 10 * np.log10(mag_sq_half / P_fullscale + 1e-60)
        mag_dBFS[0] = np.nan  # hide DC (often huge)
        ax.plot(freqs_hz, mag_dBFS, "b-", linewidth=1)
        ax.axvline(freqs_hz[BIN_IN], color="g", linestyle="--", alpha=0.7, label=f"fundamental bin {BIN_IN}")
        ax.set_xlabel("Frequency (MHz)")
        ax.set_ylabel("Magnitude (dBFS)")
        ax.set_title(f"FFT spectrum (128 pts, fs={FS/1e6:.1f} MS/s) — SINAD={SINAD_dB:.2f} dB, ENOB={ENOB:.2f} b")
        ax.legend()
        ax.grid(True, alpha=0.5)
        ax.set_xlim(0, FS / 2e6)
        plot_path = results_dir / "sar_fft_spectrum.png"
        fig.savefig(plot_path, dpi=150)
        plt.close()
        print(f"Spectrum plot: {plot_path}")
    except Exception as e:
        print(f"(Plot skipped: {e})")

    print("\n" + "=" * 60)
    return 0


def run_self_test():
    """Run FFT/ENOB on synthetic 128 codes (sine + small noise) to verify pipeline."""
    np.random.seed(42)
    n = 128
    # Ideal sine: 11 cycles, center 2047.5, amplitude ~1500 (coherent)
    ideal = 2047.5 + 1500 * np.sin(2 * np.pi * BIN_IN / n * np.arange(n))
    codes = np.clip(np.round(ideal + np.random.randn(n) * 2), 0, 4095).astype(int)
    SINAD_dB, ENOB, _ = compute_sinad_enob(list(codes), n, BIN_IN, apply_window=False)
    assert ENOB > 8, f"Expected ENOB > 8 for near-ideal coherent sine, got {ENOB}"
    print("Self-test OK: synthetic 128 codes -> SINAD = {:.1f} dB, ENOB = {:.2f} bits".format(SINAD_dB, ENOB))
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        sys.exit(run_self_test())
    sys.exit(main())
