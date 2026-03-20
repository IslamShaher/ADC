#!/usr/bin/env python3
"""
Draw reference buffer schematic with STANDARD MOSFET symbols
Uses IEEE-standard symbols for NMOS, PMOS, and current sources
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, Polygon, Arc, FancyArrow
from pathlib import Path
import numpy as np

# Create figure
fig, ax = plt.subplots(1, 1, figsize=(18, 14))
ax.set_xlim(0, 14)
ax.set_ylim(0, 14)
ax.axis('off')

# Colors
VDD_COLOR = 'red'
VSS_COLOR = 'blue'
SIGNAL_COLOR = 'black'
NMOS_COLOR = 'darkgreen'
PMOS_COLOR = 'darkred'

# Helper function to draw STANDARD NMOS symbol
def draw_nmos_standard(ax, x, y, label='', width=1.5):
    """
    Draw standard NMOS enhancement-mode symbol
    - Vertical gate line (left)
    - Horizontal channel line (middle)
    - Arrow pointing TOWARD channel (N-channel indicator)
    - Drain (top), Source (bottom)
    """
    h = 1.5
    w = width
    
    # Channel line (horizontal, thick)
    channel_y = y
    ax.plot([x - w/2, x + w/2], [channel_y, channel_y], 'k-', linewidth=6, solid_capstyle='round')
    
    # Gate line (vertical, left of channel)
    gate_x = x - w/2 - 0.3
    ax.plot([gate_x, gate_x], [channel_y - h/2, channel_y + h/2], 'k-', linewidth=4)
    
    # Gate terminal (extend left)
    ax.plot([gate_x - 0.3, gate_x], [channel_y, channel_y], 'k-', linewidth=3)
    ax.text(gate_x - 0.5, channel_y, 'G', ha='right', va='center', fontsize=11, weight='bold')
    
    # Drain terminal (top)
    drain_y = channel_y + h/2
    ax.plot([x, x], [drain_y, drain_y + 0.3], 'k-', linewidth=3)
    ax.text(x, drain_y + 0.5, 'D', ha='center', va='bottom', fontsize=11, weight='bold')
    
    # Source terminal (bottom)
    source_y = channel_y - h/2
    ax.plot([x, x], [source_y, source_y - 0.3], 'k-', linewidth=3)
    ax.text(x, source_y - 0.5, 'S', ha='center', va='top', fontsize=11, weight='bold')
    
    # Arrow pointing TOWARD channel (N-channel indicator)
    # Arrow from substrate (below) pointing up to channel
    arrow_start_y = source_y - 0.5
    arrow_end_y = channel_y - 0.2
    ax.arrow(x + w/2 + 0.15, arrow_start_y, 0, arrow_end_y - arrow_start_y,
            head_width=0.2, head_length=0.15, fc='black', ec='black', linewidth=2.5)
    
    # Substrate/Bulk connection (dashed line to VSS)
    ax.plot([x + w/2 + 0.3, x + w/2 + 0.3], [arrow_start_y, arrow_start_y - 0.5], 
           'b--', linewidth=2, alpha=0.6)
    ax.text(x + w/2 + 0.5, arrow_start_y - 0.3, 'B', ha='left', va='center', fontsize=9, 
           style='italic', color='blue')
    
    # Label
    if label:
        ax.text(x, source_y - 0.9, label, ha='center', va='top', fontsize=11, weight='bold',
               bbox=dict(boxstyle='round,pad=0.4', facecolor='lightyellow', edgecolor='black', linewidth=2))
    
    return x, y

# Helper function to draw STANDARD PMOS symbol
def draw_pmos_standard(ax, x, y, label='', width=1.5):
    """
    Draw standard PMOS enhancement-mode symbol
    - Vertical gate line with CIRCLE (inversion bubble)
    - Horizontal channel line (middle)
    - Arrow pointing AWAY FROM channel (P-channel indicator)
    - Drain (top), Source (bottom)
    """
    h = 1.5
    w = width
    
    # Channel line (horizontal, thick)
    channel_y = y
    ax.plot([x - w/2, x + w/2], [channel_y, channel_y], 'k-', linewidth=6, solid_capstyle='round')
    
    # Gate line (vertical, left of channel)
    gate_x = x - w/2 - 0.3
    ax.plot([gate_x, gate_x], [channel_y - h/2, channel_y + h/2], 'k-', linewidth=4)
    
    # Circle on gate (PMOS indicator - inversion bubble)
    circle = Circle((gate_x, channel_y), 0.2, facecolor='white', edgecolor='black', linewidth=3, zorder=10)
    ax.add_patch(circle)
    
    # Gate terminal (extend left)
    ax.plot([gate_x - 0.3, gate_x], [channel_y, channel_y], 'k-', linewidth=3)
    ax.text(gate_x - 0.5, channel_y, 'G', ha='right', va='center', fontsize=11, weight='bold')
    
    # Drain terminal (top)
    drain_y = channel_y + h/2
    ax.plot([x, x], [drain_y, drain_y + 0.3], 'k-', linewidth=3)
    ax.text(x, drain_y + 0.5, 'D', ha='center', va='bottom', fontsize=11, weight='bold')
    
    # Source terminal (bottom)
    source_y = channel_y - h/2
    ax.plot([x, x], [source_y, source_y - 0.3], 'k-', linewidth=3)
    ax.text(x, source_y - 0.5, 'S', ha='center', va='top', fontsize=11, weight='bold')
    
    # Arrow pointing AWAY FROM channel (P-channel indicator)
    # Arrow from channel pointing down to substrate
    arrow_start_y = channel_y + 0.2
    arrow_end_y = source_y + 0.5
    ax.arrow(x + w/2 + 0.15, arrow_start_y, 0, arrow_end_y - arrow_start_y,
            head_width=0.2, head_length=0.15, fc='black', ec='black', linewidth=2.5)
    
    # Substrate/Bulk connection (dashed line to VDD)
    ax.plot([x + w/2 + 0.3, x + w/2 + 0.3], [arrow_end_y, arrow_end_y + 0.5], 
           'r--', linewidth=2, alpha=0.6)
    ax.text(x + w/2 + 0.5, arrow_end_y + 0.3, 'B', ha='left', va='center', fontsize=9, 
           style='italic', color='red')
    
    # Label
    if label:
        ax.text(x, source_y - 0.9, label, ha='center', va='top', fontsize=11, weight='bold',
               bbox=dict(boxstyle='round,pad=0.4', facecolor='lightblue', edgecolor='black', linewidth=2))
    
    return x, y

# Helper function to draw STANDARD current source symbol
def draw_current_source_standard(ax, x, y, label='I', size=1.0):
    """
    Draw standard current source symbol
    - Circle with arrow inside indicating current direction
    """
    # Outer circle
    circle = Circle((x, y), size/2, facecolor='white', edgecolor='black', linewidth=3)
    ax.add_patch(circle)
    
    # Arrow inside circle (pointing down for current flow)
    arrow_length = size * 0.6
    ax.arrow(x, y + size/4, 0, -arrow_length, head_width=0.2, head_length=0.15, 
            fc='black', ec='black', linewidth=2.5)
    
    # Label inside/above
    ax.text(x, y + size/2 + 0.3, label, ha='center', va='bottom', fontsize=11, weight='bold')
    
    # Terminals (top and bottom)
    ax.plot([x, x], [y + size/2, y + size/2 + 0.2], 'k-', linewidth=3)
    ax.plot([x, x], [y - size/2, y - size/2 - 0.2], 'k-', linewidth=3)
    
    return x, y

# Helper function to draw capacitor
def draw_capacitor(ax, x, y, label='C', size=0.6):
    """Draw capacitor symbol"""
    gap = 0.25
    # Two parallel plates
    ax.plot([x - size/2, x + size/2], [y, y], 'k-', linewidth=5)
    ax.plot([x - size/2, x + size/2], [y - gap, y - gap], 'k-', linewidth=5)
    # Terminals
    ax.plot([x, x], [y + 0.2, y], 'k-', linewidth=3)
    ax.plot([x, x], [y - gap, y - gap - 0.2], 'k-', linewidth=3)
    ax.text(x, y - gap - 0.4, label, ha='center', va='top', fontsize=10, weight='bold')

# Helper function to draw wire with label
def draw_wire_label(ax, x1, y1, x2, y2, label='', color='black', linewidth=3, label_pos=0.5):
    """Draw wire with optional label"""
    ax.plot([x1, x2], [y1, y2], color=color, linewidth=linewidth, solid_capstyle='round')
    if label:
        mid_x = x1 + (x2 - x1) * label_pos
        mid_y = y1 + (y2 - y1) * label_pos
        ax.text(mid_x, mid_y, label, ha='center', va='center', fontsize=10, weight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=color, linewidth=1.5))

# Helper function to draw node
def draw_node_label(ax, x, y, label, color='black', size=14):
    """Draw node with label"""
    circle = Circle((x, y), 0.15, facecolor='white', edgecolor=color, linewidth=3)
    ax.add_patch(circle)
    ax.text(x, y - 0.4, label, ha='center', va='top', fontsize=size, weight='bold', color=color)

# Title
ax.text(7, 13.5, 'Reference Buffer - Per-Channel Buffer Circuit', ha='center', va='bottom', 
       fontsize=20, weight='bold')
ax.text(7, 13.2, 'Standard IEEE MOSFET Symbols', ha='center', va='bottom', 
       fontsize=14, style='italic', color='gray')

# VDD rail (top)
ax.plot([1, 13], [12.5, 12.5], 'r-', linewidth=5)
ax.text(13.2, 12.5, 'VDD = 1.0V', ha='left', va='center', fontsize=14, weight='bold', color='red')

# VSS rail (bottom)
ax.plot([1, 13], [1.5, 1.5], 'b-', linewidth=5)
ax.text(13.2, 1.5, 'VSS = 0V', ha='left', va='center', fontsize=14, weight='bold', color='blue')

# ===== MAIN CIRCUIT =====
# Layout: Input on left, output on right, VDD top, VSS bottom

# 1. INPUT: vref_master
input_x, input_y = 2, 9
draw_node_label(ax, input_x, input_y, 'vref_master\n(INPUT)', SIGNAL_COLOR, 13)
ax.text(input_x, input_y + 0.8, 'Input Reference', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 2. NMOS Source Follower (MN_CH) - STANDARD SYMBOL
mn_x, mn_y = 5, 9
draw_nmos_standard(ax, mn_x, mn_y, 'MN_CH\nSource Follower\nW=50μm, L=0.6μm', width=2)

# Connect input to gate
draw_wire_label(ax, input_x + 0.3, input_y, mn_x - 1.8, mn_y, 'vref_master', SIGNAL_COLOR, 3)

# Connect drain to VDD
draw_wire_label(ax, mn_x, mn_y + 1.05, mn_x, 12.5, '', VDD_COLOR, 4)

# Connect source to output node
output_x, output_y = 8, 9
draw_wire_label(ax, mn_x, mn_y - 1.05, output_x - 0.3, output_y, '', SIGNAL_COLOR, 4)

# Connect bulk to VSS (dashed)
ax.plot([mn_x + 1.5, mn_x + 2.5], [mn_y - 1.05, mn_y - 1.05], 'b--', linewidth=2.5, alpha=0.6)
ax.plot([mn_x + 2.5, mn_x + 2.5], [mn_y - 1.05, 1.5], 'b--', linewidth=2.5, alpha=0.6)

# 3. OUTPUT: vref_channel
draw_node_label(ax, output_x, output_y, 'vref_channel\n(OUTPUT)', SIGNAL_COLOR, 13)
ax.text(output_x, output_y + 0.8, 'Output Reference', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 4. PMOS Current Source (MP_BIAS) - STANDARD SYMBOL
mp_bias_x, mp_bias_y = 10, 7
draw_pmos_standard(ax, mp_bias_x, mp_bias_y, 'MP_BIAS\nCurrent Source\nW=8μm, L=0.6μm', width=1.8)

# Connect source to VDD
draw_wire_label(ax, mp_bias_x, mp_bias_y + 1.05, mp_bias_x, 12.5, '', VDD_COLOR, 4)

# Connect drain to output
draw_wire_label(ax, mp_bias_x, mp_bias_y - 1.05, output_x + 0.3, output_y, '', SIGNAL_COLOR, 4)

# Connect bulk to VDD (dashed)
ax.plot([mp_bias_x + 1.3, mp_bias_x + 2.5], [mp_bias_y - 1.05, mp_bias_y - 1.05], 'r--', linewidth=2.5, alpha=0.6)
ax.plot([mp_bias_x + 2.5, mp_bias_x + 2.5], [mp_bias_y - 1.05, 12.5], 'r--', linewidth=2.5, alpha=0.6)

# 5. PMOS Bias Reference (MP_BIAS_REF) - STANDARD SYMBOL, diode-connected
mp_ref_x, mp_ref_y = 10, 4.5
draw_pmos_standard(ax, mp_ref_x, mp_ref_y, 'MP_BIAS_REF\nDiode-Connected\nW=8μm, L=0.6μm', width=1.8)

# Connect source to VDD
draw_wire_label(ax, mp_ref_x, mp_ref_y + 1.05, mp_ref_x, 12.5, '', VDD_COLOR, 4)

# Diode connection: gate connected to drain
draw_wire_label(ax, mp_ref_x, mp_ref_y - 1.05, mp_ref_x, mp_ref_y + 0.3, 'vbias_p', SIGNAL_COLOR, 3)
draw_node_label(ax, mp_ref_x, mp_ref_y + 0.3, 'vbias_p', SIGNAL_COLOR, 11)

# Connect gate to MP_BIAS gate
draw_wire_label(ax, mp_ref_x - 1.8, mp_ref_y + 0.3, mp_ref_x - 1.8, mp_bias_y, 'vbias_p', SIGNAL_COLOR, 3)
draw_wire_label(ax, mp_ref_x - 1.8, mp_bias_y, mp_bias_x - 1.8, mp_bias_y, '', SIGNAL_COLOR, 3)

# Connect bulk to VDD (dashed)
ax.plot([mp_ref_x + 1.3, mp_ref_x + 2.5], [mp_ref_y - 1.05, mp_ref_y - 1.05], 'r--', linewidth=2.5, alpha=0.6)
ax.plot([mp_ref_x + 2.5, mp_ref_x + 2.5], [mp_ref_y - 1.05, 12.5], 'r--', linewidth=2.5, alpha=0.6)

# 6. Bias Current Source - STANDARD SYMBOL
ibias_x, ibias_y = 10, 2.5
draw_current_source_standard(ax, ibias_x, ibias_y, 'IBIAS_REF\n0.4mA', 1.0)

# Connect to VSS
draw_wire_label(ax, ibias_x, ibias_y - 0.7, ibias_x, 1.5, '', VSS_COLOR, 4)

# Connect to MP_BIAS_REF drain
draw_wire_label(ax, ibias_x, ibias_y + 0.7, mp_ref_x, mp_ref_y - 1.05, '', SIGNAL_COLOR, 3)

# 7. Load Capacitor
cap1_x, cap1_y = 8, 6.5
draw_capacitor(ax, cap1_x, cap1_y, 'C_LOAD\n50pF', 0.7)
draw_wire_label(ax, cap1_x, cap1_y + 0.2, output_x, output_y - 0.3, '', SIGNAL_COLOR, 2)
draw_wire_label(ax, cap1_x, cap1_y - 0.45, cap1_x, 1.5, '', VSS_COLOR, 2)

# 8. Decoupling Capacitor
cap2_x, cap2_y = 8, 5
draw_capacitor(ax, cap2_x, cap2_y, 'C_DECOUPLE\n500pF', 0.7)
draw_wire_label(ax, cap2_x, cap2_y + 0.2, output_x, output_y - 0.3, '', SIGNAL_COLOR, 2)
draw_wire_label(ax, cap2_x, cap2_y - 0.45, cap2_x, 1.5, '', VSS_COLOR, 2)

# Add signal flow arrows
arrow1 = FancyArrow(3.5, 9, 0.8, 0, head_width=0.3, head_length=0.2, 
                   fc='green', ec='green', linewidth=2, zorder=5)
ax.add_patch(arrow1)
ax.text(3.9, 9.4, 'Signal Flow', ha='center', va='bottom', fontsize=10, 
       weight='bold', color='green', style='italic')

# Add symbol legend
legend_x, legend_y = 0.5, 11
ax.text(legend_x, legend_y, 'Standard Symbols:', ha='left', va='top', fontsize=12, weight='bold',
       bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgray', edgecolor='black', linewidth=2))

draw_nmos_standard(ax, legend_x + 0.8, legend_y - 1.2, 'NMOS', width=0.6)
ax.text(legend_x + 2.2, legend_y - 1.2, 'Arrow → channel (N-type)', ha='left', va='center', fontsize=10)

draw_pmos_standard(ax, legend_x + 0.8, legend_y - 3.2, 'PMOS', width=0.6)
ax.text(legend_x + 2.2, legend_y - 3.2, 'Arrow ← channel + circle (P-type)', ha='left', va='center', fontsize=10)

draw_current_source_standard(ax, legend_x + 0.8, legend_y - 5.2, 'I', 0.6)
ax.text(legend_x + 2.2, legend_y - 5.2, 'Current source', ha='left', va='center', fontsize=10)

# Add circuit explanation box
explanation = [
    'Circuit Operation:',
    '1. Input (vref_master) drives NMOS gate',
    '2. NMOS source follower: Vout ≈ Vin - Vth (~0.9x gain)',
    '3. PMOS current source provides bias current',
    '4. Diode-connected PMOS sets bias voltage',
    '5. Capacitors provide decoupling and load'
]
box_x, box_y = 0.5, 7
for i, text in enumerate(explanation):
    ax.text(box_x, box_y - i*0.4, text, ha='left', va='top', fontsize=10, 
           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', 
                    edgecolor='black', linewidth=2))

plt.tight_layout()
output_file = Path(__file__).parent.parent / 'refbuf_channel_schematic_standard.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"Standard schematic saved to: {output_file}")

output_file_pdf = Path(__file__).parent.parent / 'refbuf_channel_schematic_standard.pdf'
plt.savefig(output_file_pdf, bbox_inches='tight', facecolor='white')
print(f"Standard schematic saved to: {output_file_pdf}")

plt.close()
print("\n✓ Schematic generated with STANDARD IEEE symbols!")
print("  - NMOS: Arrow pointing TOWARD channel")
print("  - PMOS: Arrow pointing AWAY from channel + circle on gate")
print("  - Current source: Circle with arrow")
print("  - All symbols follow industry standards")
