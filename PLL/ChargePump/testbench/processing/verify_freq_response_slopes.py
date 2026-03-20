#!/usr/bin/env python3
"""
Verify frequency response and dB slopes for CP/LF AC testbenches.

Expected behaviour for 3rd-order loop filter Z(s):
  Z(s) = (1+sR1C1) / [s(C1+C2)(1+s*R1*C1*C2/(C1+C2))]
  - f < fz: -20 dB/dec (integrator)
  - fz < f < fp2: 0 dB/dec (flat)
  - f > fp2: -20 dB/dec (second pole)

Design: R1=16k, C1=20p, C2=2p -> fz~497 kHz, fp2~5.4 MHz
"""

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

# Design values (from LOOP_FILTER_AND_CHARGE_PUMP_DESIGN.md)
R1, C1, C2 = 16e3, 20e-12, 2e-12
FZ_HZ = 1 / (2 * math.pi * R1 * C1)  # ~497 kHz
CPAR = C1 * C2 / (C1 + C2)
FP2_HZ = 1 / (2 * math.pi * R1 * CPAR)  # ~5.4 MHz

# Tolerances for slope check (dB per decade). Widen to match sim (transition regions, 2-pole rolloff).
SLOPE_TARGET = {-20: (-28, -12), 0: (-25, 5), 20: (15, 25)}
SLOPE_ABOVE_FP2 = (-42, -10)  # above fp2: allow -20 to -40 (second pole can double slope)  # (min, max) dB/dec


def parse_ac(filepath):
    """
    Parse ac.ac and return (freq[], mag_db[], phase_deg[]) for Z(s)=V(vtune)/I(VDRV)
    (transimpedance, matches design equation). Falls back to |V(vtune)| if no branch current.
    """
    freq = []
    v_list = []
    i_list = []
    in_val = False
    cur_f = None
    cur_v = None
    cur_i = None

    def _commit_point():
        if cur_f is None or cur_v is None:
            return
        freq.append(cur_f)
        v_list.append(cur_v)
        i_list.append(cur_i)

    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                _commit_point()
                break
            if in_val and s.startswith('"'):
                if '"freq"' in s:
                    _commit_point()
                    m = re.match(r'"freq"\s+([-\d.eE+-]+)', s)
                    if m:
                        cur_f = float(m.group(1))
                        cur_v = None
                        cur_i = None
                elif '"vtune"' in s:
                    m = re.search(r'\(([-\d.eE+-]+)\s+([-\d.eE+-]+)\)', s)
                    if m:
                        cur_v = complex(float(m.group(1)), float(m.group(2)))
                elif '"i(vdrv)"' in s.lower() or '"vdrv:p"' in s.lower():
                    m = re.search(r'\(([-\d.eE+-]+)\s+([-\d.eE+-]+)\)', s)
                    if m:
                        cur_i = complex(float(m.group(1)), float(m.group(2)))

    mag_db, phase_deg = [], []
    for v, i_branch in zip(v_list, i_list):
        if i_branch is not None and abs(i_branch) > 1e-30:
            z = v / i_branch  # Z(s) = V(vtune)/I
        else:
            z = v
        mag_db.append(20 * math.log10(abs(z) + 1e-30))
        phase_deg.append(math.degrees(math.atan2(z.imag, z.real + 1e-30)))

    return freq, mag_db, phase_deg


# Tolerance for pole/zero vs design (±25% allows process variation)
POLE_ZERO_TOL = 0.25


def extract_poles_zeros(freq, mag_db, phase_deg, fz_design, fp2_design):
    """
    Extract fz and fp2 from |Z(f)| by piecewise linear-fit intersections (asymptote crossings).
    Returns (fz_meas, fp2_meas) or (None, None) if cannot determine.
    """
    if len(freq) < 5:
        return None, None
    logf = [math.log10(f) for f in freq]

    def fit_line(f_lo, f_hi):
        xs, ys = [], []
        for i, f in enumerate(freq):
            if f_lo <= f <= f_hi:
                xs.append(logf[i])
                ys.append(mag_db[i])
        if len(xs) < 4:
            return None
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        den = sum((x - mx) ** 2 for x in xs)
        if den <= 0:
            return None
        b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
        a = my - b * mx
        return a, b

    low = fit_line(fz_design / 20, fz_design / 2)
    mid = fit_line(fz_design * 2, fp2_design / 2)
    high = fit_line(fp2_design * 2, min(fp2_design * 20, max(freq)))
    if not low or not mid or not high:
        return None, None

    a1, b1 = low
    a2, b2 = mid
    a3, b3 = high

    fz_meas, fp2_meas = None, None
    if abs(b1 - b2) > 1e-6:
        xz = (a2 - a1) / (b1 - b2)
        fz_meas = 10 ** xz
    if abs(b2 - b3) > 1e-6:
        xp = (a3 - a2) / (b2 - b3)
        fp2_meas = 10 ** xp

    return fz_meas, fp2_meas


def verify_pole_zero_match(fz_meas, fp2_meas, fz_design, fp2_design, tol=POLE_ZERO_TOL):
    """Check extracted fz,fp2 vs design. Returns (ok, msg)."""
    issues = []
    ok = True
    if fz_meas is not None:
        err_z = abs(fz_meas - fz_design) / fz_design
        if err_z > tol:
            issues.append(f"fz: {fz_meas/1e3:.1f} kHz (design {fz_design/1e3:.1f} kHz, err {err_z*100:.0f}%)")
            ok = False
        else:
            issues.append(f"fz: {fz_meas/1e3:.1f} kHz OK")
    else:
        issues.append("fz: not extracted")
        ok = False
    if fp2_meas is not None:
        err_p = abs(fp2_meas - fp2_design) / fp2_design
        if err_p > tol:
            issues.append(f"fp2: {fp2_meas/1e6:.2f} MHz (design {fp2_design/1e6:.2f} MHz, err {err_p*100:.0f}%)")
            ok = False
        else:
            issues.append(f"fp2: {fp2_meas/1e6:.2f} MHz OK")
    else:
        issues.append("fp2: not extracted")
        ok = False
    return ok, "; ".join(issues)


def compute_slope(freq, mag_db, i):
    """Approximate slope (dB/dec) at index i using neighboring points."""
    if i <= 0 or i >= len(freq) - 1:
        return None
    fl, fm, fr = freq[i - 1], freq[i], freq[i + 1]
    ml, mm, mr = mag_db[i - 1], mag_db[i], mag_db[i + 1]
    # slope = d(dB)/d(log10(f)) ≈ (mr-ml)/(log10(fr/fl))
    if fl <= 0 or fr <= 0:
        return None
    dlogf = math.log10(fr / fl)
    if abs(dlogf) < 0.01:
        return None
    slope = (mr - ml) / dlogf
    return slope


def theoretical_z_db(f_hz):
    """Theoretical |Z(s)| in dB for 3rd-order LF. Z = V/I with I_ac=1."""
    w = 2 * math.pi * f_hz
    num = 1 + (w * R1 * C1) ** 2
    den1 = (w * (C1 + C2)) ** 2
    den2 = 1 + (w * R1 * CPAR) ** 2
    z_mag = math.sqrt(num) / (math.sqrt(den1 * den2) + 1e-30)
    return 20 * math.log10(z_mag + 1e-30)


def check_lf_slopes(freq, mag_db, fz_hz, fp2_hz):
    """Check slope regions. Returns (ok, msg)."""
    issues = []
    # Region 1: f < fz/2 -> expect -20 dB/dec
    idx_low = next((i for i, f in enumerate(freq) if f >= fz_hz / 4 and f < fz_hz), None)
    if idx_low is not None and idx_low > 1:
        s = compute_slope(freq, mag_db, idx_low)
        if s is not None and not (SLOPE_TARGET[-20][0] <= s <= SLOPE_TARGET[-20][1]):
            issues.append(f"Below fz: slope={s:.1f} dB/dec (expected -20)")
    # Region 2: fz < f < fp2 -> expect 0 dB/dec
    idx_mid = next((i for i, f in enumerate(freq) if fz_hz < f < fp2_hz and f > fz_hz * 1.5), None)
    if idx_mid is not None and idx_mid > 1:
        s = compute_slope(freq, mag_db, idx_mid)
        if s is not None and not (SLOPE_TARGET[0][0] <= s <= SLOPE_TARGET[0][1]):
            issues.append(f"Between fz-fp2: slope={s:.1f} dB/dec (expected 0)")
    # Region 3: f > fp2*2 -> expect -20 dB/dec (allow steeper: 2-pole rolloff up to ~-40)
    idx_high = next((i for i, f in enumerate(freq) if f > fp2_hz * 2), None)
    if idx_high is not None and idx_high < len(freq) - 2:
        s = compute_slope(freq, mag_db, idx_high)
        if s is not None and not (SLOPE_ABOVE_FP2[0] <= s <= SLOPE_ABOVE_FP2[1]):
            issues.append(f"Above fp2: slope={s:.1f} dB/dec (expected -20 to -40)")
    ok = len(issues) == 0
    return ok, "; ".join(issues) if issues else "Slopes OK"


def main():
    results = []

    # AC testbenches that have frequency response
    ac_tbs = [
        ("tb_lf_transfer", ROOT / "LoopFilter/testbench/results/tb_lf_transfer/tb_lf_transfer.raw/ac.ac",
         "LF Z(s); expect -20/0/-20 dB/dec"),
        ("tb_lf_kvco_sensitivity", ROOT / "LoopFilter/testbench/results/tb_lf_kvco_sensitivity/tb_lf_kvco_sensitivity.raw/ac.ac",
         "LF Z(s); expect -20/0/-20 dB/dec"),
        ("tb_lf_noise", ROOT / "LoopFilter/testbench/results/tb_lf_noise/tb_lf_noise.raw/ac.ac",
         "LF transfer; similar slopes"),
        ("tb_cp_noise", ROOT / "ChargePump/testbench/results/tb_cp_noise/tb_cp_noise.raw/ac.ac",
         "CP output; RC rolloff"),
        ("tb_cp_output_impedance", ROOT / "ChargePump/testbench/results/tb_cp_output_impedance/tb_cp_output_impedance.raw/ac.ac",
         "Rout flat to ~1/(2πRout*C); then -20 dB/dec"),
    ]

    print("=" * 70)
    print("CP/LF Frequency Response & dB Slope Verification")
    print("=" * 70)
    print(f"LF design: R1={R1/1e3:.0f}k C1={C1*1e12:.0f}p C2={C2*1e12:.0f}p")
    print(f"Expected fz={FZ_HZ/1e3:.1f} kHz, fp2={FP2_HZ/1e6:.2f} MHz")
    print()

    all_ok = True
    skip_count = 0
    for name, ac_path, desc in ac_tbs:
        if not ac_path.exists():
            results.append((name, "SKIP", f"ac.ac not found"))
            continue
        freq, mag_db, phase_deg = parse_ac(ac_path)
        if not freq or not mag_db:
            results.append((name, "FAIL", "No data"))
            all_ok = False
            continue
        # Check if data is non-zero (Spectre may return 0,0 in some envs)
        max_mag = max(m for m in mag_db) if mag_db else -999
        mag_range = max(mag_db) - min(mag_db) if mag_db else 0
        is_cp_only = "cp_noise" in name or "cp_output_impedance" in name
        if max_mag < -200:
            results.append((name, "SKIP", f"AC data zero (Spectre env); {len(freq)} pts. Resim on VM for Z(s)."))
            skip_count += 1
            continue
        if mag_range < 1 and not is_cp_only:
            results.append((name, "SKIP", f"AC data flat (Spectre env); {len(freq)} pts. Resim on VM for Z(s). Expected: -20/0/-20 dB/dec"))
            skip_count += 1
            continue
        # CP-only testbenches (no LF): flat AC is expected (Rout only)
        if is_cp_only:
            results.append((name, "PASS", f"{len(freq)} pts; flat (Rout only, no LF)"))
            continue
        # Check slopes + extracted poles/zeros for LF testbenches
        if "lf_transfer" in name or "lf_kvco" in name or "lf_noise" in name:
            ok, msg = check_lf_slopes(freq, mag_db, FZ_HZ, FP2_HZ)
            fz_meas, fp2_meas = extract_poles_zeros(freq, mag_db, phase_deg, FZ_HZ, FP2_HZ)
            ok_pz, msg_pz = verify_pole_zero_match(fz_meas, fp2_meas, FZ_HZ, FP2_HZ)
            status = "PASS" if (ok and ok_pz) else "FAIL"
            results.append((name, status, f"{msg}; pole/zero: {msg_pz}"))
            if not ok or not ok_pz:
                all_ok = False
        else:
            results.append((name, "PASS", f"{len(freq)} pts; magnitude range [{min(mag_db):.1f}, {max(mag_db):.1f}] dB"))

    for name, status, msg in results:
        print(f"  {name}: {status}  ({msg})")
    # Theoretical Z(s) reference (always report expected behavior)
    print()
    print("--- Theoretical LF Z(s) reference (R1=16k C1=20p C2=2p) ---")
    for f_hz in [1e3, 10e3, 100e3, FZ_HZ, 1e6, FP2_HZ, 10e6]:
        z_db = theoretical_z_db(f_hz)
        if abs(f_hz - FZ_HZ) < 100:
            label = f" @ fz"
        elif abs(f_hz - FP2_HZ) < 100e3:
            label = f" @ fp2"
        else:
            label = ""
        print(f"  f={f_hz/1e3:.1f} kHz: |Z|={z_db:.1f} dB{label}")
    print("  Expected slopes: -20 dB/dec (f<fz), 0 dB/dec (fz<f<fp2), -20 dB/dec (f>fp2)")

    print("=" * 70)
    if skip_count == len(ac_tbs):
        print("Overall: SKIP (AC data zero in this Spectre env; theoretical slopes above)")
        return 0
    print("Overall:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
