#!/usr/bin/env python3
"""
Check Settling Time and Bandwidth for FVF
Specs:
- Bandwidth: > 500 MHz (from AC analysis)
- Settling Time: < 1 ns (from transient analysis)
"""

import sys
from pathlib import Path
import re
import numpy as np

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"

def parse_ac_file(ac_file):
    """Parse AC file to extract frequency response"""
    with open(ac_file, 'r') as f:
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
    
    frequencies = []
    vout_real = []
    vout_imag = []
    vin_real = []
    vin_imag = []
    
    current_freq = None
    current_vout = None
    current_vin = None
    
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
    
    # Calculate gain
    gains_mag = []
    gains_phase = []
    
    for i in range(len(frequencies)):
        vout_c = complex(vout_real[i], vout_imag[i])
        vin_c = complex(vin_real[i], vin_imag[i])
        
        if abs(vin_c) > 1e-12:
            gain_c = vout_c / vin_c
            gains_mag.append(abs(gain_c))
            gains_phase.append(np.angle(gain_c) * 180 / np.pi)
        else:
            gains_mag.append(0)
            gains_phase.append(0)
    
    return frequencies, gains_mag, gains_phase

def find_3db_bandwidth(frequencies, gains_mag, low_freq_gain):
    """Find 3dB bandwidth"""
    target_gain = low_freq_gain / np.sqrt(2)  # -3dB
    
    for i in range(len(frequencies)):
        if gains_mag[i] <= target_gain:
            if i > 0:
                # Interpolate
                f1 = frequencies[i-1]
                f2 = frequencies[i]
                g1 = gains_mag[i-1]
                g2 = gains_mag[i]
                if g1 != g2:
                    f_3db = f1 + (f2 - f1) * (target_gain - g1) / (g2 - g1)
                    return f_3db
            return frequencies[i]
    return None

def parse_transient_file(tran_file):
    """Parse transient file to extract settling time"""
    with open(tran_file, 'r') as f:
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
    
    time_data = []
    vout_data = []
    
    for line in sweep_data:
        if line.startswith('"time"'):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    time_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif line.startswith('"vout"'):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vout_data.append(float(parts[1]))
                except ValueError:
                    continue
    
    return time_data, vout_data

def calculate_settling_time(time_data, vout_data, accuracy=0.001):
    """Calculate settling time to given accuracy"""
    if len(time_data) == 0 or len(vout_data) == 0:
        return None
    
    # Find final value (last 10% of data)
    final_start_idx = int(len(vout_data) * 0.9)
    final_value = np.mean(vout_data[final_start_idx:])
    
    # Find initial value (first 10% of data)
    initial_end_idx = int(len(vout_data) * 0.1)
    initial_value = np.mean(vout_data[:initial_end_idx])
    
    step_size = abs(final_value - initial_value)
    
    # Find settling time
    for i, (t, v) in enumerate(zip(time_data, vout_data)):
        error = abs(v - final_value) / step_size if step_size > 0 else 0
        if error < accuracy:
            return t
    
    return None

def main():
    print("="*70)
    print("FVF SETTLING TIME & BANDWIDTH CHECK")
    print("="*70)
    
    # Check AC analysis for bandwidth
    ac_file = RESULTS_DIR / "ac.ac"
    if ac_file.exists():
        print("\n1. AC ANALYSIS (Bandwidth)")
        print("-" * 70)
        
        try:
            frequencies, gains_mag, gains_phase = parse_ac_file(ac_file)
            
            if len(frequencies) > 0:
                # Find low-frequency gain
                low_freq_idx = 0
                for i, f in enumerate(frequencies):
                    if f >= 1e4:  # 10 kHz
                        low_freq_idx = i
                        break
                
                low_freq_gain = gains_mag[low_freq_idx] if low_freq_idx < len(gains_mag) else gains_mag[0]
                
                print(f"Low-frequency AC Gain: {low_freq_gain:.4f} V/V")
                print(f"  (at {frequencies[low_freq_idx]/1e3:.1f} kHz)")
                
                # Find 3dB bandwidth
                f_3db = find_3db_bandwidth(frequencies, gains_mag, low_freq_gain)
                
                if f_3db:
                    print(f"\n3dB Bandwidth: {f_3db/1e6:.2f} MHz")
                    target = 500e6  # 500 MHz
                    if f_3db >= target:
                        print(f"✅ PASS (target: > {target/1e6:.0f} MHz)")
                    else:
                        print(f"❌ FAIL (target: > {target/1e6:.0f} MHz, gap: {(target - f_3db)/1e6:.2f} MHz)")
                else:
                    print("\n⚠️  3dB bandwidth not found in frequency range")
            else:
                print("❌ No frequency data found in AC file")
        except Exception as e:
            print(f"❌ Error parsing AC file: {e}")
    else:
        print("\n❌ AC file not found")
    
    # Check transient analysis for settling time
    tran_file = RESULTS_DIR / "tran.tran"
    if tran_file.exists():
        print("\n2. TRANSIENT ANALYSIS (Settling Time)")
        print("-" * 70)
        
        try:
            time_data, vout_data = parse_transient_file(tran_file)
            
            if len(time_data) > 0 and len(vout_data) > 0:
                settling_time = calculate_settling_time(time_data, vout_data, accuracy=0.001)
                
                if settling_time:
                    print(f"Settling Time (0.1%): {settling_time*1e9:.3f} ns")
                    target = 1e-9  # 1 ns
                    if settling_time < target:
                        print(f"✅ PASS (target: < {target*1e9:.0f} ns)")
                    else:
                        print(f"❌ FAIL (target: < {target*1e9:.0f} ns, gap: {(settling_time - target)*1e9:.3f} ns)")
                else:
                    print("⚠️  Settling time not reached within simulation time")
            else:
                print("❌ No transient data found")
        except Exception as e:
            print(f"❌ Error parsing transient file: {e}")
    else:
        print("\n❌ Transient file not found")
    
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print("Specs to check:")
    print("  - Bandwidth: > 500 MHz (from AC analysis)")
    print("  - Settling Time: < 1 ns (from transient analysis)")
    print("  - AC Gain: ~1.0 V/V (from AC analysis, NOT DC!)")

if __name__ == "__main__":
    main()
