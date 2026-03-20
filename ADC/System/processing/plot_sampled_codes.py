#!/usr/bin/env python3
"""
Plot sampled SAR codes (one code per conversion) from transient results.
"""

import sys
from pathlib import Path

import numpy as np

from analyze_sar_fft_enob import parse_psf_ascii_tran, extract_codes_at_samples


def main():
    if len(sys.argv) < 2:
        print("Usage: plot_sampled_codes.py <results_dir>")
        sys.exit(1)

    results_dir = Path(sys.argv[1])
    raw_dir = None
    for sub in ["tb_sar_diff_vcres.raw", "tb_sar_diff_ideal_switch.raw", "tb_sar_diff_ideal_cdac_va.raw"]:
        d = results_dir / sub
        if (d / "tran.tran").exists():
            raw_dir = d
            break
    if raw_dir is None:
        raw_dir = results_dir / "tb_sar_diff_vcres.raw"

    tran_file = raw_dir / "tran.tran"
    if not tran_file.exists():
        print(f"Error: {tran_file} not found")
        sys.exit(1)

    time_data, code_data = parse_psf_ascii_tran(tran_file)
    if not time_data or not code_data:
        print("Error: could not parse time/code_out from tran.tran")
        sys.exit(1)

    n_pts = min(len(time_data), len(code_data))
    time_data = time_data[:n_pts]
    code_data = code_data[:n_pts]

    t_arr = np.array(time_data)
    t_period = t_arr[-1] / 128.0 if t_arr[-1] > 0 else 20e-9
    codes = extract_codes_at_samples(time_data, code_data, 128, t_period)
    if len(codes) == 0:
        print("Error: no sampled codes extracted")
        sys.exit(1)

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:
        print(f"Error: matplotlib not available: {e}")
        sys.exit(1)

    x = np.arange(len(codes))
    fig, ax = plt.subplots(1, 1, figsize=(10, 4))
    ax.step(x, codes, where="post", linewidth=1.5)
    ax.set_title("Sampled SAR Codes (one per conversion)")
    ax.set_xlabel("Sample index")
    ax.set_ylabel("Code (0..4095)")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, max(1, len(codes) - 1))
    ax.set_ylim(-50, 4145)
    fig.tight_layout()

    out_path = results_dir / "sar_sampled_codes_waveform.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)

    print(f"Saved: {out_path}")
    print(f"Samples: {len(codes)}, code range: {min(codes)}..{max(codes)}")


if __name__ == "__main__":
    main()

