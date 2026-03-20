#!/usr/bin/env python3
"""
Draw reference buffer schematic using matplotlib with ISSCC-style symbols
Creates a professional circuit diagram with clear NMOS/PMOS symbols
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, Polygon, Arc
from pathlib import Path
import numpy as np

# Create figure
fig, ax = plt.subplots(1, 1, figsize=(16, 12))
ax.set_xlim(0, 12)
ax.set_ylim(0, 12)
ax.axis('off')

# Colors
VDD_COLOR = 'red'
VSS_COLOR = 'blue'
SIGNAL_COLOR = 'black'
NMOS_COLOR = 'darkgreen'
PMOS_COLOR = 'darkred'
TEXT_COLOR = 'black'

# Helper function to draw NMOS transistor (enhancement mode)
def draw_nmos(ax, x, y, w=1.2, h=0.8, gate='G', drain='D', source='S', bulk='B', label=''):
    """Draw NMOS transistor with standard symbol"""
    # Channel (thick horizontal line)
    channel_y = y
    ax.plot([x - w/2, x + w/2], [channel_y, channel_y], 'k-', linewidth=4)
    
    # Gate (vertical line perpendicular to channel)
    gate_x = x
    ax.plot([gate_x, gate_x], [channel_y - h/2, channel_y + h/2], 'k-', linewidth=3)
    # Gate terminal
    ax.plot([gate_x, gate_x], [channel_y + h/2, channel_y + h/2 + 0.2], 'k-', linewidth=2)
    ax.text(gate_x, channel_y + h/2 + 0.35, gate, ha='center', va='bottom', fontsize=10, weight='bold')
    
    # Drain (top, arrow pointing down)
    drain_y = channel_y + h/2
    ax.plot([x - w/2, x + w/2], [drain_y, drain_y], 'k-', linewidth=3)
    ax.plot([x, x], [drain_y, drain_y + 0.2], 'k-', linewidth=2)
    ax.arrow(x, drain_y, 0, -0.15, head_width=0.1, head_length=0.08, 
            fc='black', ec='black', linewidth=2)
    ax.text(x - w/2 - 0.2, drain_y, drain, ha='right', va='center', fontsize=9, weight='bold')
    
    # Source (bottom, arrow pointing up)
    source_y = channel_y - h/2
    ax.plot([x - w/2, x + w/2], [source_y, source_y], 'k-', linewidth=3)
    ax.plot([x, x], [source_y, source_y - 0.2], 'k-', linewidth=2)
    ax.arrow(x, source_y, 0, 0.15, head_width=0.1, head_length=0.08, 
            fc='black', ec='black', linewidth=2)
    ax.text(x - w/2 - 0.2, source_y, source, ha='right', va='center', fontsize=9, weight='bold')
    
    # Bulk (arrow pointing to channel from bottom-right)
    bulk_x = x + w/2 + 0.15
    bulk_y = channel_y - 0.1
    ax.arrow(bulk_x, bulk_y - 0.2, -0.1, 0.1, head_width=0.08, head_length=0.06, 
            fc='black', ec='black', linewidth=1.5)
    ax.text(bulk_x + 0.15, bulk_y - 0.1, bulk, ha='left', va='center', fontsize=8)
    
    # Label
    if label:
        ax.text(x, source_y - 0.4, label, ha='center', va='top', fontsize=11, weight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', edgecolor='black', linewidth=1))
    
    return x, y

# Helper function to draw PMOS transistor (enhancement mode)
def draw_pmos(ax, x, y, w=1.2, h=0.8, gate='G', drain='D', source='S', bulk='B', label=''):
    """Draw PMOS transistor with standard symbol (circle on gate)"""
    # Channel (thick horizontal line)
    channel_y = y
    ax.plot([x - w/2, x + w/2], [channel_y, channel_y], 'k-', linewidth=4)
    
    # Gate (vertical line with circle for PMOS)
    gate_x = x
    ax.plot([gate_x, gate_x], [channel_y - h/2, channel_y + h/2], 'k-', linewidth=3)
    # Circle on gate (PMOS indicator)
    circle = Circle((gate_x, channel_y), 0.12, facecolor='white', edgecolor='black', linewidth=2.5)
    ax.add_patch(circle)
    # Gate terminal
    ax.plot([gate_x, gate_x], [channel_y + h/2, channel_y + h/2 + 0.2], 'k-', linewidth=2)
    ax.text(gate_x, channel_y + h/2 + 0.35, gate, ha='center', va='bottom', fontsize=10, weight='bold')
    
    # Drain (bottom for PMOS, arrow pointing up)
    drain_y = channel_y - h/2
    ax.plot([x - w/2, x + w/2], [drain_y, drain_y], 'k-', linewidth=3)
    ax.plot([x, x], [drain_y, drain_y - 0.2], 'k-', linewidth=2)
    ax.arrow(x, drain_y, 0, 0.15, head_width=0.1, head_length=0.08, 
            fc='black', ec='black', linewidth=2)
    ax.text(x - w/2 - 0.2, drain_y, drain, ha='right', va='center', fontsize=9, weight='bold')
    
    # Source (top for PMOS, arrow pointing down)
    source_y = channel_y + h/2
    ax.plot([x - w/2, x + w/2], [source_y, source_y], 'k-', linewidth=3)
    ax.plot([x, x], [source_y, source_y + 0.2], 'k-', linewidth=2)
    ax.arrow(x, source_y, 0, -0.15, head_width=0.1, head_length=0.08, 
            fc='black', ec='black', linewidth=2)
    ax.text(x - w/2 - 0.2, source_y, source, ha='right', va='center', fontsize=9, weight='bold')
    
    # Bulk (arrow pointing to channel from top-right)
    bulk_x = x + w/2 + 0.15
    bulk_y = channel_y + 0.1
    ax.arrow(bulk_x, bulk_y + 0.2, -0.1, -0.1, head_width=0.08, head_length=0.06, 
            fc='black', ec='black', linewidth=1.5)
    ax.text(bulk_x + 0.15, bulk_y + 0.1, bulk, ha='left', va='center', fontsize=8)
    
    # Label
    if label:
        ax.text(x, drain_y - 0.4, label, ha='center', va='top', fontsize=11, weight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='lightblue', edgecolor='black', linewidth=1))
    
    return x, y

# Helper function to draw wire
def draw_wire(ax, x1, y1, x2, y2, color='black', linewidth=2):
    """Draw wire between two points"""
    ax.plot([x1, x2], [y1, y2], color=color, linewidth=linewidth)

# Helper function to draw node label
def draw_node(ax, x, y, label, color='black', size=11):
    """Draw node label with dot"""
    ax.plot(x, y, 'o', color=color, markersize=8, markeredgecolor='black', markeredgewidth=1.5)
    ax.text(x, y - 0.25, label, ha='center', va='top', fontsize=size, weight='bold', color=color)

# Helper function to draw current source
def draw_current_source(ax, x, y, label='I', direction='down', size=0.5):
    """Draw current source symbol"""
    if direction == 'down':
        # Circle with arrow pointing down
        circle = Circle((x, y - size/2), size/2, facecolor='white', edgecolor='black', linewidth=2)
        ax.add_patch(circle)
        ax.arrow(x, y, 0, -size, head_width=0.15, head_length=0.1, 
                fc='black', ec='black', linewidth=2)
        ax.text(x, y + 0.2, label, ha='center', va='bottom', fontsize=9, weight='bold')
    else:
        # Circle with arrow pointing up
        circle = Circle((x, y + size/2), size/2, facecolor='white', edgecolor='black', linewidth=2)
        ax.add_patch(circle)
        ax.arrow(x, y, 0, size, head_width=0.15, head_length=0.1, 
                fc='black', ec='black', linewidth=2)
        ax.text(x, y - 0.2, label, ha='center', va='top', fontsize=9, weight='bold')

# Helper function to draw capacitor
def draw_capacitor(ax, x, y, label='C', size=0.4):
    """Draw capacitor symbol"""
    # Two parallel plates
    plate_gap = 0.15
    ax.plot([x - size/2, x + size/2], [y, y], 'k-', linewidth=4)
    ax.plot([x - size/2, x + size/2], [y - plate_gap, y - plate_gap], 'k-', linewidth=4)
    # Terminals
    ax.plot([x, x], [y, y + 0.15], 'k-', linewidth=2)
    ax.plot([x, x], [y - plate_gap, y - plate_gap - 0.15], 'k-', linewidth=2)
    ax.text(x, y - plate_gap - 0.35, label, ha='center', va='top', fontsize=9, weight='bold')

# Draw schematic
# VDD rail (top)
ax.plot([1, 11], [11, 11], 'r-', linewidth=4)
ax.text(11.2, 11, 'VDD (1.0V)', ha='left', va='center', fontsize=14, weight='bold', color='red')

# VSS rail (bottom)
ax.plot([1, 11], [1, 1], 'b-', linewidth=4)
ax.text(11.2, 1, 'VSS (0V)', ha='left', va='center', fontsize=14, weight='bold', color='blue')

# Title
ax.text(6, 11.5, 'Reference Buffer - Per-Channel Buffer', ha='center', va='bottom', 
       fontsize=18, weight='bold')

# Main components
# 1. Source Follower (MN_CH) - NMOS
mn_ch_x, mn_ch_y = 6, 8
draw_nmos(ax, mn_ch_x, mn_ch_y, label='MN_CH\nSource Follower\nW=50μm, L=0.6μm\nFingers=50')
draw_wire(ax, mn_ch_x, mn_ch_y + 0.6, mn_ch_x, 11, VDD_COLOR, 3)  # Drain to VDD
draw_wire(ax, mn_ch_x, mn_ch_y - 0.6, mn_ch_x, 6.5, SIGNAL_COLOR, 3)  # Source to output
draw_node(ax, mn_ch_x, mn_ch_y - 0.6, 'vref_channel\n(Output)', SIGNAL_COLOR, 12)

# Gate connection
draw_wire(ax, mn_ch_x, mn_ch_y + 0.4, 3, mn_ch_y + 0.4, SIGNAL_COLOR, 3)
draw_node(ax, 3, mn_ch_y + 0.4, 'vref_master\n(Input)', SIGNAL_COLOR, 12)

# 2. PMOS Current Source (MP_BIAS)
mp_bias_x, mp_bias_y = 9, 7
draw_pmos(ax, mp_bias_x, mp_bias_y, label='MP_BIAS\nCurrent Source\nW=8μm, L=0.6μm\nFingers=8')
draw_wire(ax, mp_bias_x, mp_bias_y + 0.6, mp_bias_x, 11, VDD_COLOR, 3)  # Source to VDD
draw_wire(ax, mp_bias_x, mp_bias_y - 0.6, mp_bias_x, 6.5, SIGNAL_COLOR, 3)  # Drain to output
draw_wire(ax, mp_bias_x, mp_bias_y + 0.4, 9, 4.5, SIGNAL_COLOR, 3)  # Gate to bias

# 3. PMOS Bias Reference (MP_BIAS_REF) - Diode-connected
mp_ref_x, mp_ref_y = 9, 4
draw_pmos(ax, mp_ref_x, mp_ref_y, label='MP_BIAS_REF\nDiode-Connected\nW=8μm, L=0.6μm\nFingers=8')
draw_wire(ax, mp_ref_x, mp_ref_y + 0.6, mp_ref_x, 11, VDD_COLOR, 3)  # Source to VDD
# Diode connection: gate to drain
draw_wire(ax, mp_ref_x, mp_ref_y - 0.6, mp_ref_x, mp_ref_y + 0.4, SIGNAL_COLOR, 3)
draw_node(ax, mp_ref_x, mp_ref_y + 0.4, 'vbias_p', SIGNAL_COLOR, 11)

# 4. Bias Current Source
draw_current_source(ax, 9, 2.5, 'IBIAS_REF\n0.4mA', 'down', 0.6)
draw_wire(ax, 9, 2.2, 9, 1, VSS_COLOR, 3)  # To VSS
draw_wire(ax, 9, 3.1, 9, mp_ref_y - 0.6, SIGNAL_COLOR, 3)  # To MP_BIAS_REF drain

# 5. Load Capacitor
draw_capacitor(ax, 6, 5.5, 'C_LOAD\n50pF', 0.5)
draw_wire(ax, 6, 5.5, 6, 6.5, SIGNAL_COLOR, 2)  # To output
draw_wire(ax, 6, 4.8, 6, 1, VSS_COLOR, 2)  # To VSS

# Decoupling capacitor
draw_capacitor(ax, 6, 4, 'C_DECOUPLE\n500pF', 0.5)
draw_wire(ax, 6, 4, 6, 6.5, SIGNAL_COLOR, 2)  # To output
draw_wire(ax, 6, 3.3, 6, 1, VSS_COLOR, 2)  # To VSS

# Bulk connections (dashed lines)
# NMOS bulk to VSS
ax.plot([mn_ch_x + 0.7, mn_ch_x + 1.5], [mn_ch_y - 0.5, mn_ch_y - 0.5], 'b--', linewidth=2, alpha=0.7)
ax.plot([mn_ch_x + 1.5, mn_ch_x + 1.5], [mn_ch_y - 0.5, 1], 'b--', linewidth=2, alpha=0.7)
ax.text(mn_ch_x + 1.7, 3, 'Bulk → VSS', ha='left', va='center', fontsize=9, 
       style='italic', color='blue', weight='bold')

# PMOS bulk to VDD
ax.plot([mp_bias_x + 0.7, mp_bias_x + 1.5], [mp_bias_y + 0.5, mp_bias_y + 0.5], 'r--', linewidth=2, alpha=0.7)
ax.plot([mp_ref_x + 0.7, mp_ref_x + 1.5], [mp_ref_y + 0.5, mp_ref_y + 0.5], 'r--', linewidth=2, alpha=0.7)
ax.plot([mp_bias_x + 1.5, mp_bias_x + 1.5], [mp_bias_y + 0.5, 11], 'r--', linewidth=2, alpha=0.7)
ax.text(mp_bias_x + 1.7, 8, 'Bulk → VDD', ha='left', va='center', fontsize=9, 
       style='italic', color='red', weight='bold')

# Add annotations
ax.text(0.5, 9.5, 'Input Signal:', ha='left', va='center', fontsize=12, weight='bold')
ax.text(0.5, 9, 'vref_master', ha='left', va='center', fontsize=11, style='italic', 
       bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgreen', edgecolor='black', linewidth=1))

ax.text(0.5, 7.5, 'Output Signal:', ha='left', va='center', fontsize=12, weight='bold')
ax.text(0.5, 7, 'vref_channel', ha='left', va='center', fontsize=11, style='italic',
       bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', edgecolor='black', linewidth=1))

# Add legend for transistor symbols
legend_x = 0.5
legend_y = 5
ax.text(legend_x, legend_y, 'Transistor Symbols:', ha='left', va='top', fontsize=11, weight='bold')
draw_nmos(ax, legend_x + 0.8, legend_y - 0.5, w=0.6, h=0.4, label='NMOS')
ax.text(legend_x + 1.5, legend_y - 0.5, '= NMOS (n-channel)', ha='left', va='center', fontsize=10)
draw_pmos(ax, legend_x + 0.8, legend_y - 1.2, w=0.6, h=0.4, label='PMOS')
ax.text(legend_x + 1.5, legend_y - 1.2, '= PMOS (p-channel)', ha='left', va='center', fontsize=10)

# Add design notes
notes = [
    'Design Notes:',
    '• NMOS Source Follower: W=50μm, L=0.6μm, Fingers=50',
    '• PMOS Current Source: W=8μm, L=0.6μm, Fingers=8',
    '• Bias Current: 0.4mA',
    '• PMOS VSD = VDD - vref_channel (better biasing)',
    '• All devices use core 1.0V transistors (nch/pch)',
    '• Output follows input with ~0.9x gain (source follower)'
]
y_pos = 2.5
for note in notes:
    ax.text(0.5, y_pos, note, ha='left', va='top', fontsize=9, 
           family='monospace', color='darkgreen', weight='bold')
    y_pos -= 0.3

plt.tight_layout()
output_file = Path(__file__).parent.parent / 'refbuf_channel_schematic.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"Schematic saved to: {output_file}")

# Also save as PDF for better quality
output_file_pdf = Path(__file__).parent.parent / 'refbuf_channel_schematic.pdf'
plt.savefig(output_file_pdf, bbox_inches='tight', facecolor='white')
print(f"Schematic saved to: {output_file_pdf}")

plt.close()
print("\nSchematic generated with improved NMOS/PMOS symbols!")
print("Key features:")
print("  - NMOS: Arrow on drain (pointing down), arrow on source (pointing up)")
print("  - PMOS: Circle on gate, arrow on drain (pointing up), arrow on source (pointing down)")
print("  - Clear terminal labels: G (gate), D (drain), S (source), B (bulk)")
