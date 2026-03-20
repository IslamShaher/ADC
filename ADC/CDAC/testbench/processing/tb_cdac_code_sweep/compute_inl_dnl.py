#!/usr/bin/env python3
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def endpoint_fit(codes, v):
    # fit line through endpoints
    x0, x1 = float(codes[0]), float(codes[-1])
    y0, y1 = float(v[0]), float(v[-1])
    a = (y1 - y0) / (x1 - x0) if x1 != x0 else 0.0  # slope (mV/code)
    b = y0 - a * x0
    return a, b


def best_fit(codes, v):
    a, b = np.polyfit(codes, v, 1)  # slope, intercept
    return float(a), float(b)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) < 2:
        print("Usage: compute_inl_dnl.py <csv_path>")
        return 1
    csv_path = sys.argv[1]
    if not os.path.isabs(csv_path):
        csv_path = os.path.join(script_dir, csv_path)
    if not os.path.exists(csv_path):
        raise FileNotFoundError(csv_path)

    df = pd.read_csv(csv_path)
    df = df[df["Vout_Diff_Simulated_mV"].notna()].copy()
    df.sort_values("Code", inplace=True)

    codes = df["Code"].to_numpy(dtype=int)
    v = df["Vout_Diff_Simulated_mV"].to_numpy(dtype=float)

    # require consecutive codes for true DNL/INL
    dcode = np.diff(codes)
    if not np.all(dcode == dcode[0]) or dcode[0] != 1:
        print("Warning: codes are not consecutive step=1; DNL/INL are approximate.")

    dv = np.diff(v)  # mV per code step
    lsb_avg = float(np.mean(dv)) if len(dv) else float("nan")
    dnl = dv / lsb_avg - 1.0  # in LSB

    # INL: compare to fit line at each code and normalize by LSB
    a_ep, b_ep = endpoint_fit(codes, v)
    v_ep = a_ep * codes + b_ep
    inl_ep = (v - v_ep) / lsb_avg

    a_bf, b_bf = best_fit(codes, v)
    v_bf = a_bf * codes + b_bf
    inl_bf = (v - v_bf) / lsb_avg

    out_base = os.path.splitext(os.path.basename(csv_path))[0]
    out_csv = os.path.join(script_dir, f"{out_base}_inl_dnl.csv")
    out_png = os.path.join(script_dir, f"{out_base}_inl_dnl.png")

    out = pd.DataFrame({
        "Code": codes,
        "Vdiff_mV": v,
        "INL_endpoint_LSB": inl_ep,
        "INL_bestfit_LSB": inl_bf,
    })
    out.to_csv(out_csv, index=False)

    # Plot
    fig, axs = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    axs[0].plot(codes[1:], dnl, "o-", linewidth=1.2)
    axs[0].axhline(0, color="k", linewidth=0.8, alpha=0.6)
    axs[0].set_ylabel("DNL (LSB)")
    axs[0].grid(True, alpha=0.3)
    axs[0].set_title(f"DNL/INL (avg LSB={lsb_avg:.4f} mV/code)")

    axs[1].plot(codes, inl_ep, "o-", label="INL endpoint", linewidth=1.2)
    axs[1].plot(codes, inl_bf, "o-", label="INL best-fit", linewidth=1.2, alpha=0.8)
    axs[1].axhline(0, color="k", linewidth=0.8, alpha=0.6)
    axs[1].set_xlabel("Code")
    axs[1].set_ylabel("INL (LSB)")
    axs[1].grid(True, alpha=0.3)
    axs[1].legend()

    plt.tight_layout()
    plt.savefig(out_png, dpi=200)

    # Summary
    print(f"avg_lsb_mV_per_code: {lsb_avg:.6f}")
    print(f"dnl_peak_LSB: {float(np.nanmax(np.abs(dnl))):.6f}")
    print(f"inl_endpoint_peak_LSB: {float(np.nanmax(np.abs(inl_ep))):.6f}")
    print(f"inl_bestfit_peak_LSB: {float(np.nanmax(np.abs(inl_bf))):.6f}")
    print(out_csv)
    print(out_png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

