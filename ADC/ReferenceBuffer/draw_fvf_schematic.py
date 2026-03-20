#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Draw schematic of the Flipped Voltage Follower (FVF) buffer using schemdraw.

Topology (from fvf_only.cir):
- M2: PMOS source follower (Gate=VIN, Source=VOUT, Drain=Y)
- M3: PMOS (Gate=Y, Source=VDD, Drain=VOUT)
- Ib: Current source from Y down to VSS

Goal: show M2 and M3 vertically stacked, like the paper figure.
"""

import schemdraw
import schemdraw.elements as elm


def main():
    with schemdraw.Drawing(file='ADC/ReferenceBuffer/fvf_schematic.png') as d:
        d.config(unit=2.0)

        # Define vertical positions
        x = 0
        y_vdd = 4
        y_m3 = 3
        y_vout = 2
        y_m2 = 1
        y_y = 0
        y_vss = -2

        # VDD rail
        vdd = d.add(elm.Dot(open=True).at((x, y_vdd)).label('VDD', loc='top'))

        # VOUT node
        vout = d.add(elm.Dot(open=True).at((x, y_vout)).label('VOUT', loc='right'))

        # M3: PMOS at top (use PMos2 symbol), vertical stack
        m3 = d.add(
            elm.PMos2().down().at((x, y_m3)).label('M3', loc='right')
        )
        # Source of M3 to VDD, drain to VOUT
        d.add(elm.Line().up().at(m3.source).to(vdd.center))
        d.add(elm.Line().down().at(m3.drain).to(vout.center))

        # M2: PMOS below (use PMos2 symbol), vertical stack
        m2 = d.add(
            elm.PMos2().down().at((x, y_m2)).label('M2', loc='right')
        )
        # Source of M2 to VOUT
        d.add(elm.Line().up().at(m2.source).to(vout.center))

        # Node Y at M2 drain
        y_node = d.add(elm.Dot(open=True).at((x, y_y)).label('Y', loc='right'))
        d.add(elm.Line().down().at(m2.drain).to(y_node.center))

        # Gate of M3 to node Y
        d.add(elm.Line().down().at(m3.gate).to(y_node.center))

        # VIN label directly at M2 gate, on the right side (close to pin)
        d.add(elm.Dot(open=True).at(m2.gate).label('VIN', loc='right'))

        # Current source Ib from Y to VSS
        ib = d.add(elm.SourceI().down().at(y_node.center).label('Ib', loc='right'))
        gnd = d.add(elm.Ground().at((x, y_vss)).label('VSS', loc='bottom'))
        d.add(elm.Line().down().at(ib.end).to(gnd.center))


if __name__ == '__main__':
    main()

