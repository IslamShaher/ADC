#!/usr/bin/env python3
"""
Plot SAR ADC transient waveforms only (no FFT, no verification).
Saves PNGs: differential inputs/outputs, sample_sw, code_out, DAC bits, vref.
Usage: plot_sar_transient_waveforms.py <results_dir> [--periods=N] [--one-cycle]
  --periods=N: plot first N conversion periods (default 5)
  --one-cycle: also save a zoomed plot of a single cycle (cycle 0)
"""

import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_sar_waveforms as aw
from analyze_sar_waveforms import parse_psf_ascii_all_signals, align_signals, infer_sample_period


def find_tran_file(results_dir):
    results_dir = Path(results_dir)
    for name in (
        "tb_sar_diff_ideal_wlan_sampling_switch.raw",
        "tb_sar_diff_vcres.raw",
        "tb_sar_diff_ideal_switch.raw",
        "tb_sar_diff_ideal_cdac_va.raw",
        "tb_sar_refbuf_fft.raw",
    ):
        raw_dir = results_dir / name
        if (raw_dir / "tran.tran").exists():
            return raw_dir / "tran.tran", results_dir
    if (results_dir / "tran.tran").exists():
        return results_dir / "tran.tran", results_dir
    return None, results_dir


def run(results_dir, n_periods=5, one_cycle_plot=False):
    tran_file, results_dir = find_tran_file(results_dir)
    if tran_file is None:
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

    n_periods_data = 80
    infer_sample_period(t, n_periods=n_periods_data)
    T = aw.T_SAMPLE
    t_ns = t * 1e9

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Error: matplotlib required for plotting")
        return 1

    # Time mask: first n_periods
    t_max = n_periods * T
    mask = t <= t_max
    tt = t_ns[mask]

    # Differential signals if present
    has_diff = "vinp" in aligned and "v_top_p" in aligned
    if has_diff:
        vdiff = np.asarray(aligned["v_top_p"]) - np.asarray(aligned["v_top_n"])
        vin_diff = np.asarray(aligned["vinp"]) - np.asarray(aligned["vinn"])
    else:
        vdiff = vin_diff = None

    # Figure: 2 columns for readability
    fig, axes = plt.subplots(5, 1, sharex=True, figsize=(12, 10))

    # Panel 0: Inputs and top-plate (differential or single-ended)
    ax = axes[0]
    if has_diff:
        ax.plot(tt, np.asarray(aligned["vinp"])[mask], label="vinp", alpha=0.8)
        ax.plot(tt, np.asarray(aligned["vinn"])[mask], label="vinn", alpha=0.8)
        ax.plot(tt, np.asarray(aligned["v_top_p"])[mask], label="v_top_p", linestyle="--", alpha=0.9)
        ax.plot(tt, np.asarray(aligned["v_top_n"])[mask], label="v_top_n", linestyle="--", alpha=0.9)
    else:
        for k in ["vin", "v_top"]:
            if aligned.get(k) is not None:
                ax.plot(tt, np.asarray(aligned[k])[mask], label=k)
    ax.set_ylabel("V")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Inputs & CDAC top plates (first %d periods)" % n_periods)
    ax.grid(True, alpha=0.3)

    # Panel 1: vdiff (differential) or leave blank
    ax = axes[1]
    if vdiff is not None:
        ax.plot(tt, vdiff[mask], color="purple", label="vdiff = v_top_p - v_top_n")
        ax.axhline(0, color="k", linestyle=":", alpha=0.5)
    if vin_diff is not None:
        ax.plot(tt, vin_diff[mask], color="gray", alpha=0.6, label="vinp - vinn")
    ax.set_ylabel("V")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Differential voltage")
    ax.grid(True, alpha=0.3)

    # Panel 2: sample_sw and clk
    ax = axes[2]
    if aligned.get("clk") is not None:
        ax.plot(tt, np.asarray(aligned["clk"])[mask], label="clk", alpha=0.8)
    if aligned.get("sample_sw") is not None:
        ax.plot(tt, np.asarray(aligned["sample_sw"])[mask], label="sample_sw", alpha=0.8)
    ax.set_ylabel("V")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Clock & sample switch")
    ax.grid(True, alpha=0.3)

    # Panel 3: code_out (as voltage and as 12b code)
    ax = axes[3]
    if aligned.get("code_out") is not None:
        code_v = np.asarray(aligned["code_out"])[mask]
        ax.plot(tt, code_v, label="code_out (V)", color="C0")
        code_12b = np.round(code_v / 1.0 * 4095.0).astype(int)
        code_12b = np.clip(code_12b, 0, 4095)
        ax2 = ax.twinx()
        ax2.plot(tt, code_12b, label="code (12b)", color="C1", alpha=0.7)
        ax2.set_ylabel("code (0–4095)", color="C1")
        ax2.legend(loc="upper left", fontsize=8)
    ax.set_ylabel("code_out (V)")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("ADC output code")
    ax.grid(True, alpha=0.3)

    # Panel 4: vref (and optional dac_b summary)
    ax = axes[4]
    if aligned.get("vref") is not None:
        ax.plot(tt, np.asarray(aligned["vref"])[mask], label="vref")
    ax.set_xlabel("Time (ns)")
    ax.set_ylabel("V")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Vref")
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    out_path = results_dir / "sar_transient_waveforms.png"
    fig.savefig(out_path, dpi=150)
    plt.close()
    print("Saved: %s" % out_path)

    # Optional: one-cycle zoom
    if one_cycle_plot and n_periods_data > 0:
        t0 = 0.0
        t1 = T
        mask1 = (t >= t0) & (t <= t1)
        tt1 = t_ns[mask1]
        fig1, ax1 = plt.subplots(4, 1, sharex=True, figsize=(11, 8))
        if has_diff:
            ax1[0].plot(tt1, np.asarray(aligned["vinp"])[mask1], label="vinp")
            ax1[0].plot(tt1, np.asarray(aligned["vinn"])[mask1], label="vinn")
            ax1[0].plot(tt1, np.asarray(aligned["v_top_p"])[mask1], label="v_top_p", linestyle="--")
            ax1[0].plot(tt1, np.asarray(aligned["v_top_n"])[mask1], label="v_top_n", linestyle="--")
        ax1[0].set_ylabel("V")
        ax1[0].legend(loc="upper right", fontsize=7)
        ax1[0].set_title("One cycle: inputs & top plates")
        ax1[0].grid(True, alpha=0.3)
        if vdiff is not None:
            ax1[1].plot(tt1, vdiff[mask1], color="purple", label="vdiff")
            ax1[1].axhline(0, color="k", linestyle=":", alpha=0.5)
        ax1[1].set_ylabel("vdiff (V)")
        ax1[1].legend(loc="upper right", fontsize=7)
        ax1[1].grid(True, alpha=0.3)
        if aligned.get("sample_sw") is not None:
            ax1[2].plot(tt1, np.asarray(aligned["sample_sw"])[mask1], label="sample_sw")
        if aligned.get("code_out") is not None:
            ax1[3].plot(tt1, np.asarray(aligned["code_out"])[mask1], label="code_out")
        ax1[3].set_xlabel("Time (ns)")
        ax1[3].set_ylabel("V")
        ax1[3].legend(loc="upper right", fontsize=7)
        ax1[3].grid(True, alpha=0.3)
        plt.tight_layout()
        out_path1 = results_dir / "sar_transient_one_cycle.png"
        fig1.savefig(out_path1, dpi=150)
        plt.close()
        print("Saved: %s" % out_path1)

    return 0


def main():
    if len(sys.argv) < 2:
        print("Usage: plot_sar_transient_waveforms.py <results_dir> [--periods=N] [--one-cycle]")
        print("  No FFT. Saves sar_transient_waveforms.png (and optionally sar_transient_one_cycle.png).")
        sys.exit(1)
    results_dir = Path(sys.argv[1])
    n_periods = 5
    one_cycle = "--one-cycle" in sys.argv
    for a in sys.argv[2:]:
        if a.startswith("--periods="):
            try:
                n_periods = int(a.split("=")[1])
            except ValueError:
                pass
            break
    sys.exit(run(results_dir, n_periods=n_periods, one_cycle_plot=one_cycle))


if __name__ == "__main__":
    main()
