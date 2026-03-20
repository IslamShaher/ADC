#!/usr/bin/env python3
"""
Analyze phase margin from AC simulation results
"""

import sys
import numpy as np
from pathlib import Path

def parse_psf_ascii_ac(file_path):
    """Parse PSF ASCII format AC results - handles complex format (real imag)"""
    import re
    
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    in_value = False
    sweep_data = []
    
    for line in lines:
        line_stripped = line.strip()
        if line_stripped == "VALUE":
            in_value = True
            continue
        if in_value and line_stripped == "END":
            break
        if in_value:
            sweep_data.append(line_stripped)
    
    freq_data = []
    vout_real = []
    vout_imag = []
    vin_real = []
    vin_imag = []
    
    current_freq = None
    current_vin = None
    current_vout = None
    
    for line in sweep_data:
        if line.startswith('"freq"'):
            # Save previous point
            if current_freq is not None:
                freq_data.append(current_freq)
                if current_vout:
                    vout_real.append(current_vout[0])
                    vout_imag.append(current_vout[1])
                else:
                    vout_real.append(0)
                    vout_imag.append(0)
                if current_vin:
                    vin_real.append(current_vin[0])
                    vin_imag.append(current_vin[1])
                else:
                    vin_real.append(0)
                    vin_imag.append(0)
            
            # New frequency point
            parts = line.split()
            if len(parts) >= 2:
                try:
                    current_freq = float(parts[1])
                    current_vin = None
                    current_vout = None
                except ValueError:
                    continue
        elif line.startswith('"vin"'):
            # VIN value (complex format: (real imag))
            match = re.search(r'\(([\d.e+-]+)\s+([\d.e+-]+)\)', line)
            if match:
                try:
                    real = float(match.group(1))
                    imag = float(match.group(2))
                    current_vin = (real, imag)
                except ValueError:
                    pass
        elif line.startswith('"vout"'):
            # VOUT value (complex format: (real imag))
            match = re.search(r'\(([\d.e+-]+)\s+([\d.e+-]+)\)', line)
            if match:
                try:
                    real = float(match.group(1))
                    imag = float(match.group(2))
                    current_vout = (real, imag)
                except ValueError:
                    pass
    
    # Add last point
    if current_freq is not None:
        freq_data.append(current_freq)
        if current_vout:
            vout_real.append(current_vout[0])
            vout_imag.append(current_vout[1])
        else:
            vout_real.append(0)
            vout_imag.append(0)
        if current_vin:
            vin_real.append(current_vin[0])
            vin_imag.append(current_vin[1])
        else:
            vin_real.append(0)
            vin_imag.append(0)
    
    # Convert to magnitude and phase
    vout_mag = [np.sqrt(r**2 + i**2) for r, i in zip(vout_real, vout_imag)]
    vout_phase = [np.arctan2(i, r) * 180 / np.pi for r, i in zip(vout_real, vout_imag)]
    vin_mag = [np.sqrt(r**2 + i**2) for r, i in zip(vin_real, vin_imag)]
    vin_phase = [np.arctan2(i, r) * 180 / np.pi for r, i in zip(vin_real, vin_imag)]
    
    return freq_data, vout_mag, vout_phase, vin_mag, vin_phase

def calculate_phase_margin(freq, gain_db, phase_deg):
    """Calculate phase margin from gain and phase"""
    freq = np.array(freq)
    gain_db = np.array(gain_db)
    phase_deg = np.array(phase_deg)
    
    # Find unity gain frequency (0 dB) - where gain crosses 0 dB
    ugf_idx = None
    for i in range(len(gain_db) - 1):
        if gain_db[i] >= 0 and gain_db[i+1] < 0:
            # Linear interpolation to find exact 0 dB point
            if abs(gain_db[i] - gain_db[i+1]) > 1e-6:
                # Interpolate frequency
                frac = (0 - gain_db[i]) / (gain_db[i+1] - gain_db[i])
                ugf = freq[i] + frac * (freq[i+1] - freq[i])
                # Interpolate phase
                phase_at_ugf = phase_deg[i] + frac * (phase_deg[i+1] - phase_deg[i])
                ugf_idx = i
            else:
                ugf = freq[i]
                phase_at_ugf = phase_deg[i]
                ugf_idx = i
            break
    
    if ugf_idx is None:
        # No crossing found - find closest to 0 dB
        ugf_idx = np.argmin(np.abs(gain_db))
        ugf = freq[ugf_idx]
        phase_at_ugf = phase_deg[ugf_idx]
    
    # Phase margin = phase at UGF + 180°
    # (phase margin is how far from -180° at unity gain)
    phase_margin = phase_at_ugf + 180
    
    # Find -3dB frequency (where gain drops by 3dB from DC gain)
    dc_gain_db = gain_db[0] if len(gain_db) > 0 else 0
    target_gain_db = dc_gain_db - 3
    
    f3db_idx = None
    for i in range(len(gain_db) - 1):
        if gain_db[i] >= target_gain_db and gain_db[i+1] < target_gain_db:
            # Interpolate
            if abs(gain_db[i] - gain_db[i+1]) > 1e-6:
                frac = (target_gain_db - gain_db[i]) / (gain_db[i+1] - gain_db[i])
                f3db = freq[i] + frac * (freq[i+1] - freq[i])
            else:
                f3db = freq[i]
            f3db_idx = i
            break
    
    if f3db_idx is None:
        # Find closest to -3dB
        f3db_idx = np.argmin(np.abs(gain_db - target_gain_db))
        f3db = freq[f3db_idx]
    
    return phase_margin, ugf, f3db, phase_at_ugf

def main():
    if len(sys.argv) < 2:
        print("Usage: analyze_phase_margin.py <results_dir>")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    ac_file = results_dir / "ac.ac"
    
    if not ac_file.exists():
        print(f"Error: {ac_file} not found")
        sys.exit(1)
    
    print("="*70)
    print("FVF Phase Margin Analysis")
    print("="*70)
    
    # Parse AC data
    freq, vout_mag, vout_phase, vin_mag, vin_phase = parse_psf_ascii_ac(ac_file)
    
    if len(freq) == 0:
        print("Error: No AC data found")
        sys.exit(1)
    
    # Convert to numpy arrays
    freq_hz = np.array(freq)
    vout_mag_v = np.array(vout_mag)
    vin_mag_v = np.array(vin_mag)
    vout_phase_deg = np.array(vout_phase)
    vin_phase_deg = np.array(vin_phase) if len(vin_phase) > 0 else np.zeros_like(vout_phase_deg)
    
    # Calculate gain magnitude (V/V)
    # Avoid division by zero
    gain_vv = np.divide(vout_mag_v, vin_mag_v, out=np.zeros_like(vout_mag_v), where=vin_mag_v!=0)
    gain_db = 20 * np.log10(gain_vv + 1e-12)  # Avoid log(0)
    
    # Phase difference (output phase - input phase)
    phase_deg = vout_phase_deg - vin_phase_deg
    
    # Calculate phase margin
    phase_margin, ugf, f3db, phase_at_ugf = calculate_phase_margin(freq_hz, gain_db, phase_deg)
    
    print(f"\n{'='*70}")
    print("Stability Metrics")
    print(f"{'='*70}")
    print(f"Phase Margin: {phase_margin:.2f}°")
    if phase_margin > 60:
        print("  ✅ Excellent (> 60°)")
    elif phase_margin > 45:
        print("  ✅ Good (45-60°)")
    elif phase_margin > 30:
        print("  ⚠️  Marginal (30-45°)")
    else:
        print("  ❌ Poor (< 30°) - may have overshoot/ringing")
    
    print(f"\nUnity Gain Frequency (UGF): {ugf*1e-6:.3f} MHz")
    print(f"-3dB Bandwidth: {f3db*1e-6:.3f} MHz")
    print(f"Phase at UGF: {phase_at_ugf:.2f}°")
    
    # DC gain
    dc_gain = gain_vv[0] if len(gain_vv) > 0 else 0
    print(f"\nDC Gain: {dc_gain:.4f} V/V ({20*np.log10(dc_gain + 1e-12):.2f} dB)")
    
    print(f"\n{'='*70}")
    print("Target Specifications")
    print(f"{'='*70}")
    print(f"Phase Margin: > 45° (for stability)")
    print(f"Bandwidth: > 500 MHz (for < 1 ns settling)")
    
    if phase_margin > 45 and f3db > 500e6:
        print("\n✅ All stability specs met!")
    else:
        print("\n⚠️  Some specs not met - may need compensation")
    
    print(f"\n{'='*70}")

if __name__ == "__main__":
    main()
