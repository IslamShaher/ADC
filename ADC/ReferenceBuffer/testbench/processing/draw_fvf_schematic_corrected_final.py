#!/usr/bin/env python3
"""
Draw Flipped Voltage Follower (FVF) schematic - CORRECTED FINAL VERSION
Both M2 and M3 are PMOS, M3 is NOT diode-connected
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, Polygon, Arc, FancyArrow
from pathlib import Path
import numpy as np

# Create figure
fig, ax = plt.subplots(1, 1, figsize=(14, 12))
ax.set_xlim(0, 12)
ax.set_ylim(0, 12)
ax.axis('off')

# Colors
VDD_COLOR = 'red'
VSS_COLOR = 'blue'
SIGNAL_COLOR = 'black'
PMOS_COLOR = 'darkred'

# Helper function to draw STANDARD PMOS symbol
def draw_pmos_standard(ax, x, y, label='', width=1.5):
    """Draw standard PMOS enhancement-mode symbol"""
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
    arrow_start_y = channel_y + 0.2
    arrow_end_y = source_y + 0.5
    ax.arrow(x + w/2 + 0.15, arrow_start_y, 0, arrow_end_y - arrow_start_y,
            head_width=0.2, head_length=0.15, fc='black', ec='black', linewidth=2.5)
    
    # Label
    if label:
        ax.text(x, source_y - 0.9, label, ha='center', va='top', fontsize=11, weight='bold',
               bbox=dict(boxstyle='round,pad=0.4', facecolor='lightblue', edgecolor='black', linewidth=2))
    
    return x, y

# Helper function to draw current source
def draw_current_source_standard(ax, x, y, label='I', size=1.0):
    """Draw standard current source symbol"""
    circle = Circle((x, y), size/2, facecolor='white', edgecolor='black', linewidth=3)
    ax.add_patch(circle)
    arrow_length = size * 0.6
    ax.arrow(x, y + size/4, 0, -arrow_length, head_width=0.2, head_length=0.15, 
            fc='black', ec='black', linewidth=2.5)
    ax.text(x, y + size/2 + 0.3, label, ha='center', va='bottom', fontsize=11, weight='bold')
    ax.plot([x, x], [y + size/2, y + size/2 + 0.2], 'k-', linewidth=3)
    ax.plot([x, x], [y - size/2, y - size/2 - 0.2], 'k-', linewidth=3)
    return x, y

# Helper function to draw wire with label
def draw_wire_label(ax, x1, y1, x2, y2, label='', color='black', linewidth=3, label_pos=0.5):
    """Draw wire with optional label"""
    ax.plot([x1, x2], [y1, y2], color=color, linewidth=linewidth, solid_capstyle='round')
    if label:
        mid_x = x1 + (x2 - x1) * label_pos
        mid_y = y1 + (y2 - y1) * label_pos
        ax.text(mid_x, mid_y, label, ha='center', va='center', fontsize=10, weight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=color, linewidth=1.5))

# Helper function to draw node (connection point)
def draw_node_label(ax, x, y, label, color='black', size=14):
    """Draw node with label - indicates actual connection"""
    circle = Circle((x, y), 0.15, facecolor='white', edgecolor=color, linewidth=3, zorder=10)
    ax.add_patch(circle)
    ax.text(x, y - 0.4, label, ha='center', va='top', fontsize=size, weight='bold', color=color)

# Title
ax.text(6, 11.5, 'Flipped Voltage Follower (FVF) - CORRECTED', ha='center', va='bottom', 
       fontsize=20, weight='bold')
ax.text(6, 11.2, 'Figure 2b - Both M2 and M3 are PMOS, M3 NOT diode-connected', ha='center', va='bottom', 
       fontsize=12, style='italic', color='gray')

# VDD rail (top)
ax.plot([1, 11], [10.5, 10.5], 'r-', linewidth=5)
ax.text(11.2, 10.5, 'VDD = 1.5V', ha='left', va='center', fontsize=14, weight='bold', color='red')

# VSS rail (bottom)
ax.plot([1, 11], [1.5, 1.5], 'b-', linewidth=5)
ax.text(11.2, 1.5, 'VSS = 0V', ha='left', va='center', fontsize=14, weight='bold', color='blue')

# ===== FVF CIRCUIT - CORRECTED =====

# 1. INPUT: vin (left side)
input_x, input_y = 2, 7
draw_node_label(ax, input_x, input_y, 'VIN', SIGNAL_COLOR, 13)
ax.text(input_x, input_y + 0.8, 'Input', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 2. M2: PMOS source follower (center)
m2_x, m2_y = 5, 7
draw_pmos_standard(ax, m2_x, m2_y, 'M2\nPMOS\nSource Follower\nW/L=45/0.6μm', width=2)

# Connect input to M2 gate
draw_wire_label(ax, input_x + 0.3, input_y, m2_x - 1.8, m2_y, 'VIN', color=SIGNAL_COLOR, linewidth=3)

# M2 source is OUTPUT
output_x, output_y = 8, 7
draw_wire_label(ax, m2_x, m2_y - 1.05, output_x - 0.3, output_y, 'VOUT', color=SIGNAL_COLOR, linewidth=4)

# M2 drain is node Y
y_node_x, y_node_y = 5, 4.5
draw_wire_label(ax, m2_x, m2_y + 1.05, y_node_x, y_node_y + 0.3, 'Y', color=SIGNAL_COLOR, linewidth=3)
draw_node_label(ax, y_node_x, y_node_y, 'Y', SIGNAL_COLOR, 11)

# 3. M3: PMOS device (top-right)
m3_x, m3_y = 8, 9
draw_pmos_standard(ax, m3_x, m3_y, 'M3\nPMOS\nW/L=45/0.6μm', width=2)

# M3 source to VDD (PMOS source at higher voltage)
draw_wire_label(ax, m3_x, m3_y + 1.05, m3_x, 10.5, '', color=VDD_COLOR, linewidth=4)

# M3 drain to OUTPUT (PMOS drain at lower voltage, same as M2 source)
draw_wire_label(ax, m3_x, m3_y - 1.05, output_x, output_y + 0.3, 'VOUT', color=SIGNAL_COLOR, linewidth=4)

# M3 gate to node Y (NOT diode-connected!)
draw_wire_label(ax, m3_x - 1.8, m3_y, y_node_x + 0.3, y_node_y, 'Y', color=SIGNAL_COLOR, linewidth=3)

# 4. OUTPUT: vout
draw_node_label(ax, output_x, output_y, 'VOUT', SIGNAL_COLOR, 13)
ax.text(output_x, output_y + 0.8, 'Output', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 5. IBIAS: Current source (below node Y)
ibias_x, ibias_y = 5, 2.5
draw_current_source_standard(ax, ibias_x, ibias_y, 'IBIAS\n20μA', 1.0)

# Connect node Y to IBIAS top
draw_wire_label(ax, y_node_x, y_node_y - 0.3, ibias_x, ibias_y + 0.7, '', color=SIGNAL_COLOR, linewidth=3)

# Connect IBIAS bottom to VSS
draw_wire_label(ax, ibias_x, ibias_y - 0.7, ibias_x, 1.5, '', color=VSS_COLOR, linewidth=4)

# Add explanation box
explanation = [
    'FVF Operation (CORRECTED):',
    '1. M2: PMOS source follower (Gate=VIN, Source=VOUT, Drain=Y)',
    '2. M3: PMOS device (Gate=Y, Source=VDD, Drain=VOUT)',
    '3. M3 is NOT diode-connected! Gate driven by node Y',
    '4. Both devices are PMOS',
    '5. IBIAS sets bias current through M2'
]
box_x, box_y = 0.5, 8
for i, text in enumerate(explanation):
    ax.text(box_x, box_y - i*0.4, text, ha='left', va='top', fontsize=10, 
           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', 
                    edgecolor='black', linewidth=2))

plt.tight_layout()
output_file = Path(__file__).parent.parent / 'fvf_schematic_corrected_final.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"Corrected FVF schematic saved to: {output_file}")

plt.close()
print("\n✓ Corrected FVF schematic generated!")
print("  - Both M2 and M3 are PMOS")
print("  - M3 is NOT diode-connected")
print("  - M3 gate is driven by node Y (M2 drain)")
