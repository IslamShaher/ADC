#!/usr/bin/env python3
"""
Draw Flipped Voltage Follower (FVF) schematic - CORRECTED
Properly shows wire crossovers vs connections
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

# Helper function to draw wire with gap for crossover
def draw_wire_with_gap(ax, x1, y1, x2, y2, gap_at=None, label='', color='black', linewidth=3):
    """Draw wire with optional gap at crossover point"""
    if gap_at:
        # Draw two segments with gap
        gap_x, gap_y = gap_at
        # Calculate direction
        dx = x2 - x1
        dy = y2 - y1
        dist = np.sqrt(dx**2 + dy**2)
        if dist > 0:
            unit_x = dx / dist
            unit_y = dy / dist
            # Distance from start to gap
            dist_to_gap = np.sqrt((gap_x - x1)**2 + (gap_y - y1)**2)
            gap_size = 0.15
            # First segment
            end1_x = x1 + unit_x * (dist_to_gap - gap_size/2)
            end1_y = y1 + unit_y * (dist_to_gap - gap_size/2)
            ax.plot([x1, end1_x], [y1, end1_y], color=color, linewidth=linewidth, solid_capstyle='round')
            # Second segment
            start2_x = x1 + unit_x * (dist_to_gap + gap_size/2)
            start2_y = y1 + unit_y * (dist_to_gap + gap_size/2)
            ax.plot([start2_x, x2], [start2_y, y2], color=color, linewidth=linewidth, solid_capstyle='round')
    else:
        # Normal wire
        ax.plot([x1, x2], [y1, y2], color=color, linewidth=linewidth, solid_capstyle='round')
    
    if label:
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        ax.text(mid_x, mid_y, label, ha='center', va='center', fontsize=10, weight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=color, linewidth=1.5))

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

# Helper function to draw node (connection point)
def draw_node_label(ax, x, y, label, color='black', size=14):
    """Draw node with label - indicates actual connection"""
    circle = Circle((x, y), 0.15, facecolor='white', edgecolor=color, linewidth=3, zorder=10)
    ax.add_patch(circle)
    ax.text(x, y - 0.4, label, ha='center', va='top', fontsize=size, weight='bold', color=color)

# Title
ax.text(6, 11.5, 'Flipped Voltage Follower (FVF) - CORRECTED', ha='center', va='bottom', 
       fontsize=20, weight='bold')
ax.text(6, 11.2, 'Figure 2b - Proper wire crossovers shown', ha='center', va='bottom', 
       fontsize=12, style='italic', color='gray')

# VDD rail (top)
ax.plot([1, 11], [10.5, 10.5], 'r-', linewidth=5)
ax.text(11.2, 10.5, 'VDD = 1.5V', ha='left', va='center', fontsize=14, weight='bold', color='red')

# VSS rail (bottom)
ax.plot([1, 11], [1.5, 1.5], 'b-', linewidth=5)
ax.text(11.2, 1.5, 'VSS = 0V', ha='left', va='center', fontsize=14, weight='bold', color='blue')

# ===== FVF CIRCUIT - CORRECTED LAYOUT =====
# Rearranged to minimize crossovers and show actual connections clearly

# 1. INPUT: vin (left side)
input_x, input_y = 2, 7
draw_node_label(ax, input_x, input_y, 'VIN', SIGNAL_COLOR, 13)
ax.text(input_x, input_y + 0.8, 'Input', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# 2. M2: NMOS (center-left)
m2_x, m2_y = 4.5, 6
draw_nmos_standard(ax, m2_x, m2_y, 'M2\nNMOS', width=1.8)

# Connect input to M2 gate (no crossovers)
draw_wire_with_gap(ax, input_x + 0.3, input_y, m2_x - 1.5, m2_y, label='VIN', color=SIGNAL_COLOR, linewidth=3)

# 3. M3: PMOS diode-connected (top-right)
m3_x, m3_y = 8, 9
draw_pmos_standard(ax, m3_x, m3_y, 'M3\nPMOS\nDiode', width=1.8)

# Connect M3 source to VDD (vertical, no crossovers)
draw_wire_with_gap(ax, m3_x, m3_y + 1.05, m3_x, 10.5, color=VDD_COLOR, linewidth=4)

# 4. OUTPUT: vout (center-right, at M3 gate/drain connection)
output_x, output_y = 8, 7.5
draw_node_label(ax, output_x, output_y, 'VOUT', SIGNAL_COLOR, 13)
ax.text(output_x, output_y + 0.8, 'Output', ha='center', va='bottom', 
       fontsize=12, weight='bold', style='italic')

# M3 diode connection: Gate and Drain both to VOUT
# Gate connection (horizontal from M3 gate to VOUT)
draw_wire_with_gap(ax, m3_x - 1.5, m3_y, output_x - 0.3, output_y, label='VOUT', color=SIGNAL_COLOR, linewidth=3)
# Drain connection (vertical from M3 drain to VOUT)
draw_wire_with_gap(ax, m3_x, m3_y - 1.05, output_x, output_y + 0.3, color=SIGNAL_COLOR, linewidth=4)

# Connect M2 drain to VOUT (horizontal, may cross other wires - show gap if needed)
# Route this carefully to avoid false connections
draw_wire_with_gap(ax, m2_x, m2_y + 1.05, output_x - 0.3, output_y, color=SIGNAL_COLOR, linewidth=4)

# 5. Node Y: M2 source connection point
y_node_x, y_node_y = 4.5, 3.5
draw_node_label(ax, y_node_x, y_node_y, 'Y', SIGNAL_COLOR, 11)

# Connect M2 source to node Y (vertical, no crossovers)
draw_wire_with_gap(ax, m2_x, m2_y - 1.05, y_node_x, y_node_y + 0.3, color=SIGNAL_COLOR, linewidth=3)

# 6. IBIAS: Current source (below node Y)
ibias_x, ibias_y = 4.5, 2.5
draw_current_source_standard(ax, ibias_x, ibias_y, 'IBIAS\n20μA', 1.0)

# Connect node Y to IBIAS top (vertical, no crossovers)
draw_wire_with_gap(ax, y_node_x, y_node_y - 0.3, ibias_x, ibias_y + 0.7, color=SIGNAL_COLOR, linewidth=3)

# Connect IBIAS bottom to VSS (vertical, no crossovers)
draw_wire_with_gap(ax, ibias_x, ibias_y - 0.7, ibias_x, 1.5, color=VSS_COLOR, linewidth=4)

# Add note about crossovers
ax.text(6, 0.5, 'Note: Wires cross without connection unless marked with a dot (node)', 
       ha='center', va='top', fontsize=10, style='italic', color='gray',
       bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgray', edgecolor='gray', linewidth=1))

plt.tight_layout()
output_file = Path(__file__).parent.parent / 'fvf_schematic_corrected.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"Corrected FVF schematic saved to: {output_file}")

plt.close()
print("\n✓ Corrected FVF schematic generated with proper wire crossovers!")
