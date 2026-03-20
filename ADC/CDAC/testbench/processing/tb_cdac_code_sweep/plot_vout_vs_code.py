#!/usr/bin/env python3
import os
import pandas as pd
import matplotlib.pyplot as plt


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, "cdac_code_sweep_full_results.csv")
    out_png = os.path.join(script_dir, "vout_vs_code.png")

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Missing CSV: {csv_path}")

    df = pd.read_csv(csv_path)
    # Keep rows with simulated Vdiff
    df = df[df["Vout_Diff_Simulated_mV"].notna()].copy()
    df.sort_values("Code", inplace=True)

    plt.figure(figsize=(10, 5))
    plt.plot(df["Code"], df["Vout_Diff_Simulated_mV"], "o-", label="Simulated Vdiff (mV)", linewidth=1.5)
    if "Vout_Diff_Expected_mV" in df.columns and df["Vout_Diff_Expected_mV"].notna().any():
        plt.plot(df["Code"], df["Vout_Diff_Expected_mV"], "k--", label="Expected ideal Vdiff (mV)", linewidth=1.0, alpha=0.7)

    plt.title("CDAC Vdiff vs Code")
    plt.xlabel("Code")
    plt.ylabel("Vdiff (mV)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png, dpi=200)
    print(out_png)


if __name__ == "__main__":
    main()

