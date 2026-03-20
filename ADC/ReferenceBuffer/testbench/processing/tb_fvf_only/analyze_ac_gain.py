#!/usr/bin/env python3
"""
Analyze FVF AC frequency response
Extract: AC gain at low frequency, 3dB cutoff frequency
"""

import sys
from pathlib import Path
import re
import numpy as np

def parse_psf_ascii_ac(file_path):
    """Parse PSF ASCII format AC results - handles complex format (real imag)"""
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    # Find VALUE section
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
    
    # Parse frequency and gain data
    frequencies = []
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
                frequencies.append(current_freq)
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
            # Extract complex number from parentheses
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
        frequencies.append(current_freq)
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
    
    return frequencies, vout_real, vout_imag, vin_real, vin_imag

def calculate_ac_gain(frequencies, vout_real, vout_imag, vin_real, vin_imag):
    """Calculate AC gain magnitude and phase"""
    gains_mag = []
    gains_phase = []
    
    for i in range(len(frequencies)):
        # Complex VOUT
        vout_complex = complex(vout_real[i], vout_imag[i])
        # Complex VIN
        vin_complex = complex(vin_real[i], vin_imag[i])
        
        # AC Gain = VOUT / VIN
        if abs(vin_complex) > 1e-12:
            gain_complex = vout_complex / vin_complex
            gain_mag = abs(gain_complex)
            gain_phase = np.angle(gain_complex) * 180 / np.pi  # degrees
        else:
            gain_mag = 0
            gain_phase = 0
        
        gains_mag.append(gain_mag)
        gains_phase.append(gain_phase)
    
    return gains_mag, gains_phase

def find_3db_cutoff(frequencies, gains_mag, low_freq_gain):
    """Find 3dB cutoff frequency"""
    target_gain = low_freq_gain / np.sqrt(2)  # -3dB = 1/sqrt(2) in linear
    
    for i in range(len(frequencies)):
        if gains_mag[i] <= target_gain:
            # Interpolate between this point and previous
            if i > 0:
                f1 = frequencies[i-1]
                f2 = frequencies[i]
                g1 = gains_mag[i-1]
                g2 = gains_mag[i]
                if g1 != g2:
                    # Linear interpolation
                    f_3db = f1 + (f2 - f1) * (target_gain - g1) / (g2 - g1)
                    return f_3db
            return frequencies[i]
    
    return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_ac_gain.py <results_dir>")
        print("Example: python analyze_ac_gain.py ../results/tb_fvf_only/tb_fvf_only.raw")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    ac_file = results_dir / "ac.ac"
    
    if not ac_file.exists():
        print(f"Error: AC file not found: {ac_file}")
        sys.exit(1)
    
    print("="*70)
    print("FVF AC Frequency Response Analysis")
    print("="*70)
    
    # Parse AC results
    frequencies, vout_real, vout_imag, vin_real, vin_imag = parse_psf_ascii_ac(ac_file)
    
    if not frequencies:
        print("⚠️  Could not parse AC results. Trying alternative method...")
        # Try simpler parsing
        with open(ac_file, 'r') as f:
            content = f.read()
        
        # Look for frequency and gain patterns
        freq_pattern = r'"freq"\s+([\d.e+-]+)'
        vout_pattern = r'"vout"\s+([\d.e+-]+)\s+([\d.e+-]+)'
        vin_pattern = r'"vin"\s+([\d.e+-]+)\s+([\d.e+-]+)'
        
        freq_matches = re.findall(freq_pattern, content)
        vout_matches = re.findall(vout_pattern, content)
        vin_matches = re.findall(vin_pattern, content)
        
        if freq_matches and vout_matches and vin_matches:
            frequencies = [float(f) for f in freq_matches]
            vout_real = [float(v[0]) for v in vout_matches]
            vout_imag = [float(v[1]) for v in vout_matches]
            vin_real = [float(v[0]) for v in vin_matches]
            vin_imag = [float(v[1]) for v in vin_matches]
        else:
            print("✗ Could not extract AC data from file")
            print(f"  File size: {len(content)} bytes")
            print(f"  First 500 chars:\n{content[:500]}")
            sys.exit(1)
    
    print(f"\nFound {len(frequencies)} frequency points")
    print(f"Frequency range: {frequencies[0]:.2e} Hz to {frequencies[-1]:.2e} Hz")
    
    # Calculate AC gain
    gains_mag, gains_phase = calculate_ac_gain(frequencies, vout_real, vout_imag, vin_real, vin_imag)
    
    # Find low-frequency gain (use first few points, e.g., < 10kHz)
    low_freq_idx = 0
    for i, f in enumerate(frequencies):
        if f > 10e3:  # Above 10kHz
            low_freq_idx = max(0, i - 1)
            break
    
    low_freq_gain = gains_mag[low_freq_idx]
    low_freq = frequencies[low_freq_idx]
    
    print("\n" + "="*70)
    print("AC Gain Results")
    print("="*70)
    print(f"\nLow-Frequency AC Gain (at {low_freq:.2e} Hz):")
    print(f"  Gain (magnitude) = {low_freq_gain:.4f} V/V")
    print(f"  Gain (dB) = {20*np.log10(low_freq_gain):.2f} dB")
    print(f"  Phase = {gains_phase[low_freq_idx]:.2f} degrees")
    
    # Find 3dB cutoff frequency
    f_3db = find_3db_cutoff(frequencies, gains_mag, low_freq_gain)
    
    if f_3db:
        print(f"\n3dB Cutoff Frequency:")
        print(f"  f_3dB = {f_3db:.2e} Hz")
        print(f"  f_3dB = {f_3db/1e6:.2f} MHz")
    else:
        print("\n⚠️  3dB cutoff not found in frequency range")
        print("   (Gain may not drop by 3dB within simulated range)")
    
    # Find 1dB cutoff (optional)
    target_gain_1db = low_freq_gain / (10**(1/20))  # -1dB
    f_1db = None
    for i in range(len(frequencies)):
        if gains_mag[i] <= target_gain_1db:
            if i > 0:
                f1 = frequencies[i-1]
                f2 = frequencies[i]
                g1 = gains_mag[i-1]
                g2 = gains_mag[i]
                if g1 != g2:
                    f_1db = f1 + (f2 - f1) * (target_gain_1db - g1) / (g2 - g1)
                    break
            f_1db = frequencies[i]
            break
    
    if f_1db:
        print(f"\n1dB Cutoff Frequency:")
        print(f"  f_1dB = {f_1db:.2e} Hz")
        print(f"  f_1dB = {f_1db/1e6:.2f} MHz")
    
    # Show gain at a few key frequencies
    print("\n" + "="*70)
    print("Gain at Key Frequencies")
    print("="*70)
    key_freqs = [1e3, 10e3, 100e3, 1e6, 10e6, 100e6]
    
    for target_freq in key_freqs:
        # Find closest frequency
        closest_idx = min(range(len(frequencies)), key=lambda i: abs(frequencies[i] - target_freq))
        f_actual = frequencies[closest_idx]
        gain_mag = gains_mag[closest_idx]
        gain_db = 20 * np.log10(gain_mag) if gain_mag > 0 else -np.inf
        phase = gains_phase[closest_idx]
        
        if abs(f_actual - target_freq) / target_freq < 0.5:  # Within 50%
            print(f"  {target_freq/1e6:.1f} MHz: Gain = {gain_mag:.4f} V/V ({gain_db:.2f} dB), Phase = {phase:.1f}°")
    
    # Summary
    print("\n" + "="*70)
    print("Summary")
    print("="*70)
    print(f"✓ AC Gain (low freq) = {low_freq_gain:.4f} V/V ({20*np.log10(low_freq_gain):.2f} dB)")
    if f_3db:
        print(f"✓ 3dB Bandwidth = {f_3db/1e6:.2f} MHz")
    if f_1db:
        print(f"✓ 1dB Bandwidth = {f_1db/1e6:.2f} MHz")

if __name__ == "__main__":
    main()
