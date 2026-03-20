#!/usr/bin/env python3
"""
Plot CDAC Settling Time Waveforms
- Time domain: vcmp_p_lsb, vcmp_n_lsb, differential output
- Settling analysis: zoomed view with error bands
- Switch currents: MSB switch currents
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import re

def parse_psf_ascii(filepath):
    """Parse PSF ASCII file and extract waveforms"""
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Extract all time points
    time_pattern = r'"time"\s+([\d.eE+-]+)'
    times = [float(x) for x in re.findall(time_pattern, content)]
    
    # Extract signal values
    result = {'time': np.array(times)}
    
    # Find all signal names from TRACE section
    trace_section = re.search(r'TRACE(.*?)VALUE', content, re.DOTALL)
    if trace_section:
        signal_lines = trace_section.group(1).strip().split('\n')
        for line in signal_lines:
            parts = line.split('"')
            if len(parts) >= 2:
                signal_name = parts[1].strip()
                if signal_name and signal_name != "time":
                    # Extract values for this signal
                    pattern = f'"{re.escape(signal_name)}"\\s+([\\d.eE+-]+)'
                    values = [float(x) for x in re.findall(pattern, content)]
                    if len(values) == len(times):
                        result[signal_name] = np.array(values)
    
    return result

def main():
    # Find results directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    results_dir = os.path.join(script_dir, '../../results/tb_cdac_settling')
    raw_dir = os.path.join(results_dir, 'tb_cdac_settling.raw')
    tran_file = os.path.join(raw_dir, 'tran.tran')
    
    if not os.path.exists(tran_file):
        print(f"Error: Results file not found: {tran_file}")
        return 1
    
    print("="*70)
    print("CDAC Settling Time Waveform Plotting")
    print("="*70)
    print(f"Loading: {tran_file}")
    
    # Parse results
    print("Parsing simulation results...")
    data = parse_psf_ascii(tran_file)
    
    if len(data) == 0 or 'time' not in data:
        print("Error: Could not parse data")
        return 1
    
    print(f"Found signals: {list(data.keys())}")
    
    # Extract key signals
    time = data['time'] * 1e9  # Convert to nanoseconds
    
    # Differential output
    if 'vcmp_p_lsb' in data and 'vcmp_n_lsb' in data:
        vcmp_p = data['vcmp_p_lsb']
        vcmp_n = data['vcmp_n_lsb']
        vdiff = vcmp_p - vcmp_n
    else:
        print("Error: Could not find vcmp_p_lsb or vcmp_n_lsb")
        return 1
    
    # Switch nodes
    voutp = data.get('voutp', None)
    voutn = data.get('voutn', None)
    vmsb_p_sw = data.get('vmsb_p_sw', None)
    vmsb_n_sw = data.get('vmsb_n_sw', None)
    
    # Clock signals
    vclk = data.get('vclk', None)
    vclk_bar = data.get('vclk_bar', None)
    
    # Switch currents
    ids_p_hi = data.get('SW_MSB_P_HI:ids', None)
    ids_p_lo = data.get('SW_MSB_P_LO:ids', None)
    ids_n_hi = data.get('SW_MSB_N_HI:ids', None)
    ids_n_lo = data.get('SW_MSB_N_LO:ids', None)
    
    # Reference voltages
    vrefp = data.get('vrefp', None)
    vrefn = data.get('vrefn', None)
    vcm = data.get('vcm', None)
    
    print(f"Time range: {time[0]:.3f} ns to {time[-1]:.3f} ns ({len(time)} points)")
    print(f"Voltage range (diff): {vdiff.min()*1e3:.3f} mV to {vdiff.max()*1e3:.3f} mV")
    
    # Calculate settling metrics
    final_value = np.mean(vdiff[-int(len(vdiff)*0.1):])
    initial_value = vdiff[0]
    step_size = abs(final_value - initial_value)
    error_band = step_size * 0.001  # 0.1% error band
    
    # Calculate rise/fall time (10% to 90% of step)
    # For rising edge: find 10% and 90% points
    if final_value > initial_value:
        # Rising edge
        v10 = initial_value + 0.1 * step_size
        v90 = initial_value + 0.9 * step_size
        edge_type = "Rise"
    else:
        # Falling edge
        v10 = initial_value - 0.1 * abs(step_size)
        v90 = initial_value - 0.9 * abs(step_size)
        edge_type = "Fall"
    
    # Find indices for 10% and 90% points
    t10_idx = None
    t90_idx = None
    t10 = None
    t90 = None
    
    for i in range(len(vdiff)):
        if t10_idx is None:
            if (final_value > initial_value and vdiff[i] >= v10) or \
               (final_value < initial_value and vdiff[i] <= v10):
                t10_idx = i
                t10 = time[i]
        if t90_idx is None:
            if (final_value > initial_value and vdiff[i] >= v90) or \
               (final_value < initial_value and vdiff[i] <= v90):
                t90_idx = i
                t90 = time[i]
    
    rise_fall_time = (t90 - t10) if (t10 is not None and t90 is not None) else None
    
    # Find settling time
    settling_time = None
    for i in range(len(vdiff)):
        error = abs(vdiff[i] - final_value)
        if error <= error_band:
            # Check if it stays settled
            settled_count = 0
            for j in range(i, min(i+10, len(vdiff))):
                if abs(vdiff[j] - final_value) <= error_band:
                    settled_count += 1
            if settled_count >= 10:
                settling_time = time[i]
                break
    
    # Create figure with subplots - Focus on Input/Output and Settling
    fig = plt.figure(figsize=(18, 12))
    gs = fig.add_gridspec(3, 2, hspace=0.35, wspace=0.3, height_ratios=[1, 1, 1.2])
    
    # Plot 1: Input Signals (Clock and References)
    ax1 = fig.add_subplot(gs[0, 0])
    if vclk is not None:
        ax1.plot(time, vclk*1e3, 'b-', linewidth=2, label='Vclk', alpha=0.8)
    if vclk_bar is not None:
        ax1.plot(time, vclk_bar*1e3, 'r-', linewidth=2, label='Vclk_bar', alpha=0.8)
    if vrefp is not None:
        ax1.axhline(vrefp[0]*1e3, color='g', linestyle='--', linewidth=1.5, alpha=0.7, label='Vrefp')
    if vrefn is not None:
        ax1.axhline(vrefn[0]*1e3, color='orange', linestyle='--', linewidth=1.5, alpha=0.7, label='Vrefn')
    if vcm is not None:
        ax1.axhline(vcm[0]*1e3, color='purple', linestyle=':', linewidth=1.5, alpha=0.7, label='Vcm')
    ax1.set_xlabel('Time (ns)', fontsize=12)
    ax1.set_ylabel('Voltage (mV)', fontsize=12)
    ax1.set_title('Input Signals (Clock & References)', fontsize=14, fontweight='bold')
    ax1.legend(loc='best', fontsize=10)
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim([0, min(2.0, time[-1])])  # Focus on first 2 ns
    
    # Plot 2: Output - Differential Voltage (Full View)
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.plot(time, vdiff*1e3, 'b-', linewidth=2.5, label='Vdiff (Vcmp_p - Vcmp_n)', alpha=0.9)
    if settling_time:
        ax2.axvline(settling_time, color='r', linestyle='--', linewidth=2, 
                    label=f'Settling: {settling_time:.3f} ns')
    ax2.axhline(final_value*1e3, color='g', linestyle=':', linewidth=1.5, alpha=0.7, label='Final value')
    ax2.axhline((final_value + error_band)*1e3, color='orange', linestyle=':', linewidth=1, alpha=0.5, label='±0.1% error band')
    ax2.axhline((final_value - error_band)*1e3, color='orange', linestyle=':', linewidth=1, alpha=0.5)
    ax2.set_xlabel('Time (ns)', fontsize=12)
    ax2.set_ylabel('Differential Voltage (mV)', fontsize=12)
    ax2.set_title('Output - Differential Voltage (Full Transient)', fontsize=14, fontweight='bold')
    ax2.legend(loc='best', fontsize=10)
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Zoomed Settling Region (0-1.5 ns with detailed view)
    ax3 = fig.add_subplot(gs[1, :])  # Span both columns for detailed view
    mask = time <= 1.5
    if np.any(mask):
        time_zoom = time[mask]
        vdiff_zoom = vdiff[mask] * 1e3
        
        # Main settling curve
        ax3.plot(time_zoom, vdiff_zoom, 'b-', linewidth=3, label='Vdiff (Output)', alpha=0.9, zorder=3)
        
        # Settling time marker
        if settling_time and settling_time <= 1.5:
            ax3.axvline(settling_time, color='r', linestyle='--', linewidth=2.5, 
                       label=f'Settling Time: {settling_time:.3f} ns', zorder=4)
        
        # Final value line
        ax3.axhline(final_value*1e3, color='g', linestyle='-', linewidth=2, alpha=0.8, 
                   label=f'Final Value: {final_value*1e3:.3f} mV', zorder=2)
        
        # Error band lines
        ax3.axhline((final_value + error_band)*1e3, color='orange', linestyle='--', linewidth=1.5, 
                   alpha=0.7, label='+0.1% error band', zorder=1)
        ax3.axhline((final_value - error_band)*1e3, color='orange', linestyle='--', linewidth=1.5, 
                   alpha=0.7, label='-0.1% error band', zorder=1)
        
        # Fill error band region
        ax3.fill_between(time_zoom, (final_value - error_band)*1e3, (final_value + error_band)*1e3, 
                         alpha=0.15, color='orange', label='Settling Band (±0.1%)', zorder=1)
        
        # Add annotation for step size
        step_text = f'Step Size: {step_size*1e3:.3f} mV'
        ax3.text(0.02, 0.98, step_text, transform=ax3.transAxes, fontsize=11,
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7))
        
        ax3.set_xlabel('Time (ns)', fontsize=13, fontweight='bold')
        ax3.set_ylabel('Differential Voltage (mV)', fontsize=13, fontweight='bold')
        ax3.set_title('Settling Region - Zoomed View (0-1.5 ns)', fontsize=15, fontweight='bold')
        ax3.legend(loc='best', fontsize=11, framealpha=0.9)
        ax3.grid(True, alpha=0.3, linestyle='--')
        ax3.set_xlim([0, 1.5])
        
        # Add minor grid for better readability
        ax3.minorticks_on()
        ax3.grid(True, which='minor', alpha=0.2, linestyle=':')
    
    # Summary statistics (removed separate plot, will add as text box)
    
    # Create summary text
        # Add summary text box in the settling plot
        settling_str = f"{settling_time:.3f} ns" if settling_time else "N/A"
        if settling_time:
            status_str = '✓ PASS' if settling_time < 1.0 else '✗ FAIL'
            status_color = 'green' if settling_time < 1.0 else 'red'
        else:
            status_str = '⚠ UNKNOWN'
            status_color = 'orange'
        
        summary_text = f"""Summary:
Initial: {initial_value*1e3:.3f} mV
Final: {final_value*1e3:.3f} mV
Step: {step_size*1e3:.3f} mV
Settling: {settling_str}
Target: < 1.0 ns
Status: {status_str}"""
        
        # Add text box to settling plot
        ax3.text(0.98, 0.02, summary_text, transform=ax3.transAxes, fontsize=10,
                verticalalignment='bottom', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8, edgecolor=status_color, linewidth=2))
    
    # Plot 4: Rise/Fall Time - Zoomed Transition Region
    ax4 = fig.add_subplot(gs[2, :])  # Span both columns
    if t10 is not None and t90 is not None and rise_fall_time is not None:
        # Zoom to transition region with some margin
        margin = max(0.1, rise_fall_time * 2)  # Add 2x margin on each side
        t_start = max(0, t10 - margin)
        t_end = min(time[-1], t90 + margin)
        
        mask_trans = (time >= t_start) & (time <= t_end)
        if np.any(mask_trans):
            time_trans = time[mask_trans]
            vdiff_trans = vdiff[mask_trans] * 1e3
            
            # Main transition curve
            ax4.plot(time_trans, vdiff_trans, 'b-', linewidth=3, label='Vdiff (Output)', alpha=0.9, zorder=3)
            
            # Mark 10% and 90% points
            if t10_idx is not None and t10_idx < len(vdiff):
                v10_actual = vdiff[t10_idx] * 1e3
                ax4.plot(t10, v10_actual, 'go', markersize=12, label=f'10% Point: {t10:.3f} ns', zorder=5, markeredgecolor='black', markeredgewidth=1.5)
                ax4.axvline(t10, color='g', linestyle='--', linewidth=2, alpha=0.7, zorder=2)
                ax4.axhline(v10_actual, color='g', linestyle='--', linewidth=2, alpha=0.7, zorder=2)
            
            if t90_idx is not None and t90_idx < len(vdiff):
                v90_actual = vdiff[t90_idx] * 1e3
                ax4.plot(t90, v90_actual, 'ro', markersize=12, label=f'90% Point: {t90:.3f} ns', zorder=5, markeredgecolor='black', markeredgewidth=1.5)
                ax4.axvline(t90, color='r', linestyle='--', linewidth=2, alpha=0.7, zorder=2)
                ax4.axhline(v90_actual, color='r', linestyle='--', linewidth=2, alpha=0.7, zorder=2)
            
            # Mark initial and final values
            ax4.axhline(initial_value*1e3, color='gray', linestyle=':', linewidth=2, alpha=0.6, label='Initial', zorder=1)
            ax4.axhline(final_value*1e3, color='gray', linestyle=':', linewidth=2, alpha=0.6, label='Final', zorder=1)
            
            # Add rise/fall time annotation with arrow
            if rise_fall_time and t10_idx is not None and t90_idx is not None:
                mid_time = (t10 + t90) / 2
                mid_voltage = (vdiff[t10_idx] + vdiff[t90_idx]) / 2 * 1e3
                ax4.annotate(f'{edge_type} Time: {rise_fall_time:.3f} ns\n(10% to 90%)', 
                           xy=(mid_time, mid_voltage), 
                           xytext=(mid_time + margin*0.3, mid_voltage + step_size*1e3*0.15),
                           fontsize=13, fontweight='bold', color='darkblue',
                           bbox=dict(boxstyle='round,pad=0.8', facecolor='yellow', alpha=0.9, edgecolor='black', linewidth=2.5),
                           arrowprops=dict(arrowstyle='->', lw=2.5, color='black', connectionstyle='arc3,rad=0.2'))
            
            ax4.set_xlabel('Time (ns)', fontsize=14, fontweight='bold')
            ax4.set_ylabel('Differential Voltage (mV)', fontsize=14, fontweight='bold')
            ax4.set_title(f'{edge_type} Time Analysis - Transition Region (Zoomed)', fontsize=16, fontweight='bold')
            ax4.legend(loc='best', fontsize=11, framealpha=0.95, edgecolor='black', fancybox=True)
            ax4.grid(True, alpha=0.4, linestyle='--', linewidth=1)
            ax4.set_xlim([t_start, t_end])
            ax4.minorticks_on()
            ax4.grid(True, which='minor', alpha=0.25, linestyle=':')
            
            # Add screenshot-style border (thicker, darker)
            for spine in ax4.spines.values():
                spine.set_linewidth(3)
                spine.set_color('black')
            
            # Add measurements text box
            if rise_fall_time and t10_idx is not None and t90_idx is not None:
                v10_actual = vdiff[t10_idx] * 1e3
                v90_actual = vdiff[t90_idx] * 1e3
                meas_text = f"""Transition Measurements:
{edge_type} Time (10%-90%): {rise_fall_time:.3f} ns
10% Point: {t10:.3f} ns @ {v10_actual:.3f} mV
90% Point: {t90:.3f} ns @ {v90_actual:.3f} mV
Step Size: {step_size*1e3:.3f} mV"""
                
                ax4.text(0.02, 0.98, meas_text, transform=ax4.transAxes, fontsize=11,
                        verticalalignment='top', horizontalalignment='left', family='monospace',
                        bbox=dict(boxstyle='round,pad=0.6', facecolor='white', alpha=0.95, edgecolor='black', linewidth=2.5))
    else:
        # If rise/fall time couldn't be calculated, show message
        ax4.axis('off')
        ax4.text(0.5, 0.5, 'Rise/Fall Time: Could not be calculated\n(Transition may be too slow or incomplete)', 
                transform=ax4.transAxes, fontsize=14, ha='center', va='center',
                bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.8, edgecolor='red', linewidth=2))
    
    # Add title
    fig.suptitle('CDAC Settling Time Testbench - Input/Output & Settling Analysis', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    # Save plots
    output_png = os.path.join(script_dir, 'cdac_settling_waveforms.png')
    output_pdf = os.path.join(script_dir, 'cdac_settling_waveforms.pdf')
    
    plt.savefig(output_png, dpi=300, bbox_inches='tight')
    plt.savefig(output_pdf, bbox_inches='tight')
    
    print(f"\n✓ Plots saved:")
    print(f"  PNG: {output_png}")
    print(f"  PDF: {output_pdf}")
    
    if settling_time:
        print(f"\nSettling Time: {settling_time:.3f} ns")
        if settling_time < 1.0:
            print("✓ PASS: Meets specification (< 1.0 ns)")
        else:
            print(f"✗ FAIL: Exceeds specification by {settling_time - 1.0:.3f} ns")
    else:
        print("\n⚠ Could not determine settling time")
    
    if rise_fall_time:
        # Time is already in nanoseconds (from earlier conversion)
        print(f"\n{edge_type} Time (10%-90%): {rise_fall_time:.3f} ns")
        if t10 is not None and t90 is not None:
            print(f"  10% Point: {t10:.3f} ns")
            print(f"  90% Point: {t90:.3f} ns")
    else:
        print(f"\n⚠ Could not calculate {edge_type.lower()} time")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
