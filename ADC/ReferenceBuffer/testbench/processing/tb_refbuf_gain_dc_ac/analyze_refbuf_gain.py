#!/usr/bin/env python3
"""
Quick analysis of reference buffer DC and AC gain for tb_refbuf_gain_dc_ac.

Reads PSF ASCII files:
  - dc.dc : sweep of VREF_IN.dc vs vref_in, vref_master, vref_channel
  - ac.ac : AC small-signal (currently coming out zero on this Spectre version)

Outputs:
  - DC gain (slope) from vref_in to vref_channel via linear fit
  - Effective offset at vref_in = 0
"""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[3]  # .../ADC/ReferenceBuffer
RAW_DIR = ROOT / "testbench" / "results" / "tb_refbuf_gain_dc_ac" / "tb_refbuf_gain_dc_ac.raw"


def parse_dc(path: Path):
    vs_in = []
    vs_ch = []
    with path.open() as f:
        in_value_block = False
        current_dc = None
        for line in f:
            line = line.strip()
            if line == "VALUE":
                in_value_block = True
                continue
            if not in_value_block:
                continue
            if line == "END":
                break
            if line.startswith('"dc"'):
                # "dc" 0.400000
                parts = line.split()
                current_dc = float(parts[1])
            elif line.startswith('"vref_in"'):
                parts = line.split()
                vin = float(parts[1])
                vs_in.append(vin)
            elif line.startswith('"vref_channel"'):
                parts = line.split()
                vch = float(parts[1])
                vs_ch.append(vch)
    return vs_in, vs_ch


def linear_fit(x, y):
    n = len(x)
    sx = sum(x)
    sy = sum(y)
    sxx = sum(xi * xi for xi in x)
    sxy = sum(xi * yi for xi, yi in zip(x, y))
    denom = n * sxx - sx * sx
    if denom == 0:
        return 0.0, 0.0
    m = (n * sxy - sx * sy) / denom
    b = (sy - m * sx) / n
    return m, b


def main():
    dc_path = RAW_DIR / "dc.dc"
    if not dc_path.exists():
        print(f"DC file not found: {dc_path}")
        return

    vin, vch = parse_dc(dc_path)
    if not vin:
        print("No DC data parsed.")
        return

    m, b = linear_fit(vin, vch)
    print("DC transfer vref_channel ≈ m * vref_in + b")
    print(f"  m (gain)   = {m:.4f}")
    print(f"  b (offset) = {b:.4f} V")
    print(f"  Example: at vref_in = {vin[0]:.3f} V -> vref_channel = {vch[0]:.3f} V")
    print(f"           at vref_in = {vin[-1]:.3f} V -> vref_channel = {vch[-1]:.3f} V")


if __name__ == "__main__":
    main()

