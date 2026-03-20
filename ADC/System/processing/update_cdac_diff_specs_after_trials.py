#!/usr/bin/env python3
"""
Update docs/CDAC_DIFF_SPECS_HANDOFF.csv with achieved values after trials.
Call after run_sar_diff_transistor_optimize.py completes.
Reads best ENOB from last run (or pass --best-enob X) and updates tb_sar_diff_transistor row.
"""

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CSV_PATH = ROOT / "docs" / "CDAC_DIFF_SPECS_HANDOFF.csv"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results" / "tb_sar_diff_transistor"


def extract_enob_from_analysis():
    """Run analyze_sar_fft_enob and parse ENOB."""
    import subprocess
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).parent / "analyze_sar_fft_enob.py"), str(RESULTS_DIR)],
        capture_output=True, text=True, timeout=30, cwd=str(Path(__file__).parent),
    )
    m = re.search(r"ENOB:\s*([-\d.]+)\s*bits", proc.stdout or "")
    return float(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--best-enob", type=float, help="Best ENOB from optimization (overrides analysis)")
    ap.add_argument("--best-config", type=str, default="", help="Best config string e.g. cu=5p fs=100k")
    args = ap.parse_args()

    enob = args.best_enob
    if enob is None:
        enob = extract_enob_from_analysis()

    if not CSV_PATH.exists():
        print(f"Missing {CSV_PATH}")
        return 1

    rows = []
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        rows = list(reader)

    # Find tb_sar_diff_transistor row
    for i, r in enumerate(rows):
        if len(r) > 2 and r[2] == "tb_sar_diff_transistor":
            achieved = "Achieved" if (enob is not None and enob >= 10) else "Not Achieved"
            val = f"{enob:.2f} bits" if enob is not None else rows[i][10]
            if args.best_config:
                val = f"{val} ({args.best_config})"
            rows[i][8] = "Run"
            rows[i][9] = achieved
            rows[i][10] = val
            rows[i][11] = "ADC/System/cdac_12bit_diff.cir"
            break

    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)

    print(f"Updated {CSV_PATH}: ENOB={enob}, Achieved={achieved}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
