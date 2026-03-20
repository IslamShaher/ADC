#!/usr/bin/env python3
"""
Extract AC gain and phase from reference buffer AC/DC testbench
Reads PSF ASCII ac.ac file and computes gain/phase vs frequency
"""

from pathlib import Path
import re
import math

# Find results directory
script_dir = Path(__file__).parent
results_dir = script_dir.parent.parent / "results" / "tb_refbuf_gain_dc_ac" / "tb_refbuf_gain_dc_ac.raw"
ac_file = results_dir / "ac.ac"

if not ac_file.exists():
    print(f"Error: {ac_file} not found")
    exit(1)

print("="*70)
print("Reference Buffer AC Gain Analysis")
print("="*70)

# Read ac.ac file
with open(ac_file, 'r') as f:
    lines = f.readlines()

# Find VALUE section and parse multi-line format
in_value = False
freq_data = []
vref_in_mag = []
vref_channel_mag = []
vref_channel_phase = []

i = 0
while i < len(lines):
    line = lines[i].strip()
    if line == 'VALUE':
        in_value = True
        i += 1
        continue
    if in_value and line == 'END':
        break
    if in_value:
        # Each data point spans 4 lines:
        # "freq" value
        # "vref_in" (real imag)
        # "vref_master" (real imag)
        # "vref_channel" (real imag)
        if i + 3 < len(lines):
            try:
                freq_line = lines[i].strip()
                vref_in_line = lines[i+1].strip()
                vref_master_line = lines[i+2].strip()
                vref_channel_line = lines[i+3].strip()
                
                # Parse frequency
                freq_match = re.match(r'"freq"\s+([-\d.eE+-]+)', freq_line)
                # Parse complex: (real imag)
                vref_in_match = re.search(r'\(([-\d.]+)\s+([-\d.]+)\)', vref_in_line)
                vref_channel_match = re.search(r'\(([-\d.]+)\s+([-\d.]+)\)', vref_channel_line)
                
                if freq_match and vref_in_match and vref_channel_match:
                    freq = float(freq_match.group(1))
                    vref_in_real = float(vref_in_match.group(1))
                    vref_in_imag = float(vref_in_match.group(2))
                    vref_ch_real = float(vref_channel_match.group(1))
                    vref_ch_imag = float(vref_channel_match.group(2))
                    
                    # Calculate magnitude and phase
                    vref_in_mag_val = math.sqrt(vref_in_real**2 + vref_in_imag**2)
                    vref_ch_mag_val = math.sqrt(vref_ch_real**2 + vref_ch_imag**2)
                    vref_ch_phase_val = math.atan2(vref_ch_imag, vref_ch_real) * 180 / math.pi
                    
                    freq_data.append(freq)
                    vref_in_mag.append(vref_in_mag_val)
                    vref_channel_mag.append(vref_ch_mag_val)
                    vref_channel_phase.append(vref_ch_phase_val)
                i += 4
                continue
            except (ValueError, IndexError, AttributeError) as e:
                pass
    i += 1

if not freq_data:
    print("Error: Could not parse AC data")
    print("Note: If all values are zero, AC excitation may not be working")
    exit(1)

# Check if AC data is valid (non-zero)
if max(vref_in_mag) < 1e-12:
    print("\n⚠️  WARNING: All AC amplitudes are zero!")
    print("   AC excitation is not working. Check source syntax in testbench.")
    exit(1)

# Calculate gain = 20*log10(Vref_channel / Vref_in)
gain_db = []
for vin, vch in zip(vref_in_mag, vref_channel_mag):
    if vin > 1e-12:
        gain_db.append(20 * math.log10(vch / vin))
    else:
        gain_db.append(-200)

# Find DC gain
dc_gain = gain_db[0] if gain_db else 0

# Find -1 dB bandwidth
f1db = None
target_gain_1db = dc_gain - 1
for i, g in enumerate(gain_db):
    if g < target_gain_1db:
        # Interpolate
        if i > 0:
            f_low = freq_data[i-1]
            f_high = freq_data[i]
            g_low = gain_db[i-1]
            g_high = gain_db[i]
            if g_high != g_low:
                f1db = f_low + (f_high - f_low) * (target_gain_1db - g_low) / (g_high - g_low)
            else:
                f1db = freq_data[i]
        else:
            f1db = freq_data[i]
        break

# Find -3 dB bandwidth
f3db = None
target_gain_3db = dc_gain - 3
for i, g in enumerate(gain_db):
    if g < target_gain_3db:
        # Interpolate
        if i > 0:
            f_low = freq_data[i-1]
            f_high = freq_data[i]
            g_low = gain_db[i-1]
            g_high = gain_db[i]
            if g_high != g_low:
                f3db = f_low + (f_high - f_low) * (target_gain_3db - g_low) / (g_high - g_low)
            else:
                f3db = freq_data[i]
        else:
            f3db = freq_data[i]
        break

# Find unity gain frequency (0 dB)
fug = None
for i, g in enumerate(gain_db):
    if g < 0:
        if i > 0:
            f_low = freq_data[i-1]
            f_high = freq_data[i]
            g_low = gain_db[i-1]
            g_high = gain_db[i]
            if g_high != g_low:
                fug = f_low + (f_high - f_low) * (0 - g_low) / (g_high - g_low)
            else:
                fug = freq_data[i]
        else:
            fug = freq_data[i]
        break

print(f"\nAC Gain Analysis:")
print(f"  DC gain (from input to output): {dc_gain:.2f} dB")
print(f"  DC gain (linear): {10**(dc_gain/20):.4f} V/V")
if f1db:
    print(f"  -1 dB cutoff frequency: {f1db/1e6:.3f} MHz")
if f3db:
    print(f"  -3 dB cutoff frequency: {f3db/1e6:.3f} MHz")
if fug:
    print(f"  Unity gain frequency: {fug/1e6:.3f} MHz")

# Find phase margin (phase at unity gain frequency)
phase_margin = None
if fug:
    # Find closest frequency
    closest_idx = min(range(len(freq_data)), key=lambda i: abs(freq_data[i] - fug))
    phase_margin = 180 + vref_channel_phase[closest_idx]  # PM = 180 + phase at 0 dB
    print(f"  Phase margin: {phase_margin:.1f} deg")

# Save results
output_file = script_dir / "ac_measurements.txt"
with open(output_file, 'w') as f:
    f.write("Reference Buffer AC Gain Measurements\n")
    f.write("="*70 + "\n\n")
    f.write(f"DC gain (from input to output): {dc_gain:.2f} dB\n")
    f.write(f"DC gain (linear): {10**(dc_gain/20):.4f} V/V\n\n")
    if f1db:
        f.write(f"-1 dB cutoff frequency: {f1db/1e6:.3f} MHz\n")
    if f3db:
        f.write(f"-3 dB cutoff frequency: {f3db/1e6:.3f} MHz\n")
    if fug:
        f.write(f"Unity gain frequency: {fug/1e6:.3f} MHz\n")
    if phase_margin:
        f.write(f"Phase margin: {phase_margin:.1f} deg\n")
    f.write(f"\nTarget: -3 dB BW > 100 MHz (for < 1 ns settling)\n")
    if f3db and f3db > 100e6:
        f.write("Status: PASS\n")
    else:
        f.write("Status: FAIL (or not measured)\n")

print(f"\nResults saved to: {output_file}")
