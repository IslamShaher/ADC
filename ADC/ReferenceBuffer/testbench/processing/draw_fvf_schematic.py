#!/usr/bin/env python3
"""
Draw Flipped Voltage Follower (FVF) schematic
Based on Figure 2b from the paper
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
NMOS_COLOR = 'darkgreen'
PMOS_COLOR = 'darkred'

# Helper function to draw STANDARD NMOS symbol
def draw_nmos_standard(ax, x, y, label='', width=1.5):
    """Draw standard NMOS enhancement-mode symbol"""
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
    arrow_start_y = source_y - 0.5
    arrow_end_y = channel_y - 0.2
    ax.arrow(x + w/2 + 0.15, arrow_start_y, 0, arrow_end_y - arrow_start_y,
            head_width=0.2, head_length=0.15, fc='black', ec='black', linewidth=2.5)
    
    # Label
    if label:
        ax.text(x, source_y - 0.9, label, ha='center', va='top', fontsize=11, weight='bold',
               bbox=dict(boxstyle='round,pad=0.4', facecolor='lightyellow', edgecolor='black', linewidth=2))
    
    return x, y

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

# Helper function to draw node
def draw_node_label(ax, x, y, label, color='black', size=14):
    """Draw node with label"""
    circle = Circle((x, y), 0.15, facecolor='white', edgecolor=color, linewidth=3)
    ax.add_patch(circle)
    ax.text(x, y - 0.4, label, ha='center', va='top', fontsize=size, weight='bold', color=color)

# Title
ax.text(6, 11.5, 'Flipped Voltage Follower (FVF)', ha='center', va='bottom', 
       fontsize=20, weight='bold')
ax.text(6, 11.2, 'Figure 2b from "A New Low-Voltage CMOS Unity-Gain Buffer"', ha='center', va='bottom', 
       fontsize=12, style='italic', color='gray')

# VDD rail (top)
ax.plot([1, 11], [10.5, 10.5], 'r-', linewidth=5)
ax.text(11.2, 10.5, 'VDD = 1.5V', ha='left', va='center', fontsize=14, weight='bold', color='red')

# VSS rail (bottom)
ax.plot([1, 11], [1.5, 1.5], 'b-', linewidth=5)
ax.text(11.2, 1.5, 'VSS = 0V', ha='left', va='center', fontsize=14, weight='bold', color='blue')

# ===== FVF CIRCUIT =====

# 1. INPUT: vin
input_x, input_y = 2, 7
draw_node_label(ax, input_x, input_y, 'VIN\n(INPUT)', SIGNAL_COLOR, 13)
ax.text(input_x, input_y + 0.8, 'Input', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 2. M2: NMOS (Gate=IN, Drain=OUT, Source=Y)
m2_x, m2_y = 5, 6
draw_nmos_standard(ax, m2_x, m2_y, 'M2\nNMOS\nW/L=15/0.6μm', width=2)

# Connect input to M2 gate
draw_wire_label(ax, input_x + 0.3, input_y, m2_x - 1.8, m2_y, 'VIN', SIGNAL_COLOR, 3)

# Connect M2 drain to output
output_x, output_y = 8, 7
draw_wire_label(ax, m2_x, m2_y + 1.05, output_x - 0.3, output_y, '', SIGNAL_COLOR, 4)

# Connect M2 source to node Y
y_node_x, y_node_y = 5, 3.5
draw_wire_label(ax, m2_x, m2_y - 1.05, y_node_x, y_node_y + 0.3, 'Y', SIGNAL_COLOR, 3)
draw_node_label(ax, y_node_x, y_node_y, 'Y', SIGNAL_COLOR, 11)

# 3. M3: PMOS diode-connected (Source=VDD, Gate=Drain=OUT)
m3_x, m3_y = 8, 9
draw_pmos_standard(ax, m3_x, m3_y, 'M3\nPMOS\nDiode-Connected\nW/L=45/0.6μm', width=2)

# Connect M3 source to VDD
draw_wire_label(ax, m3_x, m3_y + 1.05, m3_x, 10.5, '', VDD_COLOR, 4)

# Diode connection: M3 gate and drain both to VOUT
draw_wire_label(ax, m3_x, m3_y - 1.05, output_x, output_y + 0.3, 'VOUT', SIGNAL_COLOR, 4)
draw_wire_label(ax, m3_x - 1.8, m3_y, output_x - 0.3, output_y, 'VOUT', SIGNAL_COLOR, 3)

# 4. OUTPUT: vout
draw_node_label(ax, output_x, output_y, 'VOUT\n(OUTPUT)', SIGNAL_COLOR, 13)
ax.text(output_x, output_y + 0.8, 'Output', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 5. IBIAS: Current source (Y to VSS)
ibias_x, ibias_y = 5, 2.5
draw_current_source_standard(ax, ibias_x, ibias_y, 'IBIAS\n20μA', 1.0)

# Connect to node Y
draw_wire_label(ax, ibias_x, ibias_y + 0.7, y_node_x, y_node_y - 0.3, '', SIGNAL_COLOR, 3)

# Connect to VSS
draw_wire_label(ax, ibias_x, ibias_y - 0.7, ibias_x, 1.5, '', VSS_COLOR, 4)

# Add explanation box
explanation = [
    'FVF Operation:',
    '1. M3 (PMOS) is diode-connected → low Rout',
    '2. M2 (NMOS) gate driven by VIN',
    '3. M2 biased by IBIAS (20μA)',
    '4. Output resistance: Rout ≈ 1/(gm2·gm3·ro2)',
    '5. Can source large current, sinking limited by Ib'
]
box_x, box_y = 0.5, 8
for i, text in enumerate(explanation):
    ax.text(box_x, box_y - i*0.4, text, ha='left', va='top', fontsize=10, 
           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', 
                    edgecolor='black', linewidth=2))

plt.tight_layout()
output_file = Path(__file__).parent.parent / 'fvf_schematic.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"FVF schematic saved to: {output_file}")

output_file_pdf = Path(__file__).parent.parent / 'fvf_schematic.pdf'
plt.savefig(output_file_pdf, bbox_inches='tight', facecolor='white')
print(f"FVF schematic saved to: {output_file_pdf}")

plt.close()
print("\n✓ FVF schematic generated!")
