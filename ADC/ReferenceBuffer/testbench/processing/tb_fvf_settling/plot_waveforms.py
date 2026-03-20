#!/usr/bin/env python3
"""
Plot waveforms from FVF settling simulation
Saves plots as PNG images for viewing
"""

import sys
import re
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

def parse_psf_ascii_tran(file_path):
    """Parse PSF ASCII format transient results"""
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
    
    time_data = []
    vout_data = []
    vcap_data = []
    vctrl_data = []
    m2_ids_data = []
    m3_ids_data = []
    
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
        elif '"vcap_node"' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vcap_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif '"vctrl"' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vctrl_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif 'XFVF.M2:ids' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    m2_ids_data.append(float(parts[1]))
                except ValueError:
                    continue
        elif 'XFVF.M3:ids' in line:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    m3_ids_data.append(float(parts[1]))
                except ValueError:
                    continue
    
    return time_data, vout_data, vcap_data, vctrl_data, m2_ids_data, m3_ids_data

def main():
    if len(sys.argv) < 2:
        print("Usage: plot_waveforms.py <results_dir>")
        sys.exit(1)
    
    results_dir = Path(sys.argv[1])
    tran_file = results_dir / "tran.tran"
    
    if not tran_file.exists():
        print(f"Error: {tran_file} not found")
        sys.exit(1)
    
    print("Parsing transient data...")
    time_data, vout_data, vcap_data, vctrl_data, m2_ids_data, m3_ids_data = parse_psf_ascii_tran(tran_file)
    
    if len(time_data) == 0:
        print("Error: No transient data found")
        sys.exit(1)
    
    # Convert to numpy arrays
    time_ns = np.array(time_data) * 1e9  # Convert to ns
    vout = np.array(vout_data)
    vcap = np.array(vcap_data) if len(vcap_data) > 0 else None
    vctrl = np.array(vctrl_data) if len(vctrl_data) > 0 else None
    m2_ids = np.array(m2_ids_data) * 1e3 if len(m2_ids_data) > 0 else None  # Convert to mA
    m3_ids = np.array(m3_ids_data) * 1e3 if len(m3_ids_data) > 0 else None  # Convert to mA
    
    # Try to read current parameters from tb_fvf_settling_cdac.scs for annotation
    params_text = ""
    try:
        tb_path = (results_dir.parent.parent / "netlists" / "tb_fvf_settling_cdac.scs")
        if tb_path.exists():
            with open(tb_path, 'r') as f:
                tb = f.read()
            m = re.search(r"parameters w_pmos=([^\s]+)\s+l_pmos=([^\s]+)\s+ibias=([^\s]+)", tb)
            c = re.search(r"parameters cdecap=([^\s]+)", tb)
            if m:
                w_pmos, l_pmos, ibias = m.groups()
                cdec = c.group(1) if c else "5p"
                params_text = f"w_pmos={w_pmos}, l_pmos={l_pmos}, ibias={ibias}, cdecap={cdec}"
    except Exception:
        params_text = ""

    # Create figure with subplots
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    title = "FVF Settling Time Waveforms"
    if params_text:
        title += f"  ({params_text})"
    fig.suptitle(title, fontsize=12, fontweight='bold')
    
    # Plot 1: Voltages
    ax1 = axes[0]
    ax1.plot(time_ns, vout, 'b-', linewidth=2, label='VOUT (buffer output)')
    if vcap is not None:
        ax1.plot(time_ns, vcap, 'r--', linewidth=1.5, label='VCAP (capacitor node)')
    if vctrl is not None:
        ax1.plot(time_ns, vctrl, 'g:', linewidth=1, label='VCTRL (control signal)')
    ax1.set_xlabel('Time (ns)')
    ax1.set_ylabel('Voltage (V)')
    ax1.set_title('Voltage Waveforms')
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='best')
    ax1.set_xlim([0, max(time_ns)])
    
    # Plot 2: Output voltage (full time range)
    ax2 = axes[1]
    ax2.plot(time_ns, vout, 'b-', linewidth=2, label='VOUT')
    
    # Mark switching time if available
    if vctrl is not None and len(vctrl) > 0:
        # Find when vctrl changes significantly
        vctrl_diff = np.abs(np.diff(vctrl))
        if np.max(vctrl_diff) > 0.1:
            switch_idx = np.argmax(vctrl_diff)
            switch_time = time_ns[switch_idx]
            ax2.axvline(x=switch_time, color='r', linestyle='--', linewidth=1, label=f'Switch @ {switch_time:.3f} ns')
    
    ax2.set_xlabel('Time (ns)')
    ax2.set_ylabel('Voltage (V)')
    ax2.set_title('Output Voltage (Full Time Range)')
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc='best')
    ax2.set_xlim([0, max(time_ns)])
    
    # Plot 3: Device currents
    ax3 = axes[2]
    if m2_ids is not None:
        ax3.plot(time_ns, np.abs(m2_ids), 'b-', linewidth=1.5, label='M2 current')
    if m3_ids is not None:
        ax3.plot(time_ns, np.abs(m3_ids), 'r-', linewidth=1.5, label='M3 current')
    if m2_ids is not None and m3_ids is not None:
        total_current = np.abs(m2_ids) + np.abs(m3_ids)
        ax3.plot(time_ns, total_current, 'g--', linewidth=1, label='Total (M2+M3)')
    ax3.set_xlabel('Time (ns)')
    ax3.set_ylabel('Current (mA)')
    ax3.set_title('Device Currents')
    ax3.grid(True, alpha=0.3)
    ax3.legend(loc='best')
    ax3.set_xlim([0, max(time_ns)])
    
    plt.tight_layout()
    
    # Save plot
    output_file = results_dir / "waveforms.png"
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"\n✓ Waveforms saved to: {output_file}")
    
    # Also save individual plots
    # Plot 1: Full voltage waveforms
    fig1, ax1 = plt.subplots(figsize=(10, 6))
    ax1.plot(time_ns, vout, 'b-', linewidth=2, label='VOUT')
    if vcap is not None:
        ax1.plot(time_ns, vcap, 'r--', linewidth=1.5, label='VCAP')
    if vctrl is not None:
        ax1.plot(time_ns, vctrl, 'g:', linewidth=1, label='VCTRL')
    ax1.set_xlabel('Time (ns)')
    ax1.set_ylabel('Voltage (V)')
    ax1.set_title('Voltage Waveforms')
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='best')
    plt.tight_layout()
    plt.savefig(results_dir / "voltages.png", dpi=150, bbox_inches='tight')
    print(f"✓ Voltage plot saved to: {results_dir / 'voltages.png'}")
    
    # Plot 2: Output voltage detail
    fig2, ax2 = plt.subplots(figsize=(10, 6))
    ax2.plot(time_ns, vout, 'b-', linewidth=2)
    ax2.set_xlabel('Time (ns)')
    ax2.set_ylabel('Voltage (V)')
    ax2.set_title('Output Voltage (VOUT)')
    ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(results_dir / "vout_detail.png", dpi=150, bbox_inches='tight')
    print(f"✓ VOUT detail saved to: {results_dir / 'vout_detail.png'}")
    
    # Plot 3: Currents
    fig3, ax3 = plt.subplots(figsize=(10, 6))
    if m2_ids is not None:
        ax3.plot(time_ns, np.abs(m2_ids), 'b-', linewidth=1.5, label='M2')
    if m3_ids is not None:
        ax3.plot(time_ns, np.abs(m3_ids), 'r-', linewidth=1.5, label='M3')
    if m2_ids is not None and m3_ids is not None:
        total = np.abs(m2_ids) + np.abs(m3_ids)
        ax3.plot(time_ns, total, 'g--', linewidth=1, label='Total')
    ax3.set_xlabel('Time (ns)')
    ax3.set_ylabel('Current (mA)')
    ax3.set_title('Device Currents')
    ax3.grid(True, alpha=0.3)
    ax3.legend(loc='best')
    plt.tight_layout()
    plt.savefig(results_dir / "currents.png", dpi=150, bbox_inches='tight')
    print(f"✓ Currents plot saved to: {results_dir / 'currents.png'}")
    
    print(f"\nAll plots saved in: {results_dir}")
    print("You can now open these PNG files in any image viewer!")

if __name__ == "__main__":
    main()
