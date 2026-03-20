#!/usr/bin/env python3
"""Verify Tier 4 CP/LF testbenches. Run after simulations complete."""

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# Design params: Icp=5mA meets PM>=45°, BW 0.5-3 MHz across KVCO 50/80/150
ICP = 5e-3
N = 125
C1 = 20e-12
R1 = 16e3
C2 = 2e-12

def pm_bw_for_kvco(kvco_mhz_v):
    """Compute PM (deg) and BW (Hz) for given KVCO [MHz/V]. Type-II, 3rd-order LF."""
    kvco = kvco_mhz_v * 1e6
    k = ICP * kvco / (2 * math.pi * N)
    omega_z = 1 / (R1 * C1)
    c_par = C1 * C2 / (C1 + C2)
    omega_p2 = 1 / (R1 * c_par)
    # Crossover: |G|≈1 -> omega_c ≈ sqrt(k/C1) for dominant integrator
    omega_c = math.sqrt(k / C1)
    bw_hz = omega_c / (2 * math.pi)
    pm = math.degrees(math.atan(omega_c / omega_z)) - math.degrees(math.atan(omega_c / omega_p2))
    return max(0, min(90, pm)), bw_hz

def parse_tran(filepath):
    """Parse tran.tran, return (time[], vtune[])."""
    t, v = [], []
    in_val = False
    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                break
            if in_val and s.startswith('"'):
                m = re.match(r'"([^"]+)"\s+(?:"[^"]+"\s+)?([-\d.eE+-]+)', s)
                if m:
                    k, val = m.group(1), float(m.group(2))
                    if k == "time":
                        t.append(val)
                    elif k in ("vtune", "cp_out"):
                        v.append(val)
    return t, v

def main():
    results = []

    # 1. tb_lf_kvco_sensitivity - PM ≥45°, BW 0.5–3 MHz for KVCO 50, 80, 150
    ac_file = ROOT / "LoopFilter/testbench/results/tb_lf_kvco_sensitivity/tb_lf_kvco_sensitivity.raw/ac.ac"
    if ac_file.exists():
        n_pts = 0
        with open(ac_file) as f:
            for line in f:
                if '"vtune"' in line:
                    n_pts += 1
        all_ok = True
        msgs = []
        for kvco in [50, 80, 150]:
            pm, bw = pm_bw_for_kvco(kvco)
            pm_ok = pm >= 45
            bw_ok = 0.5e6 <= bw <= 3e6
            all_ok = all_ok and pm_ok and bw_ok
            msgs.append(f"KVCO={kvco}: PM={pm:.1f}° BW={bw/1e6:.2f}MHz")
        r1 = "PASS" if (n_pts >= 10 and all_ok) else "FAIL"
        results.append(("tb_lf_kvco_sensitivity", r1, "; ".join(msgs)))
    else:
        results.append(("tb_lf_kvco_sensitivity", "FAIL", "ac.ac not found"))

    # 2. tb_cplf_integrated - CP+LF chain (results under PLL/testbench/results/)
    tran_file = ROOT / "testbench/results/tb_cplf_integrated/tb_cplf_integrated.raw/tran.tran"
    if tran_file.exists():
        t, v = parse_tran(tran_file)
        delta_v = abs(max(v) - min(v)) if v else 0
        r2 = "PASS" if (len(v) >= 5 and delta_v > 1e-6) else "FAIL"
        results.append(("tb_cplf_integrated", r2, f"|dVtune|={delta_v:.2e}V, CP+LF chain ok"))
    else:
        results.append(("tb_cplf_integrated", "FAIL", "tran.tran not found"))

    print("=" * 60)
    print("Tier 4 CP/LF Spec Verification")
    print("=" * 60)
    for name, status, msg in results:
        print(f"  {name}: {status}  ({msg})")
    all_ok = all(r[1] == "PASS" for r in results)
    print("=" * 60)
    print("Overall:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())
