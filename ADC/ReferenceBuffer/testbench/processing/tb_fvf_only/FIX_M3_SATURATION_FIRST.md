# Fix M3 Saturation - EASIEST SPEC TO FIX

## Current Status
- **M3 Margin**: -0.0090 V ❌ (in triode)
- **M3 |VDS|**: 0.2072 V
- **M3 |VDSAT|**: 0.2163 V
- **M3 gm/gds**: 6.54 ❌ (< 10)

## Problem
M3 is in triode (margin = -0.0090 V). Need to get it into saturation first.

## Fix Strategy
For M3 (PMOS): Source=VDD, Drain=VOUT
- **Saturation condition**: |VDS| = VDD - VOUT > |VDSAT|
- **Current**: VOUT too high, so |VDS| too small
- **Solution**: Lower VOUT by reducing bias current

## Current Parameters
- w_pmos = 150u
- l_pmos = 2.0u
- ibias = 210u (but results show different - need to check)

## Action
Reduce ibias slightly to lower VOUT and get M3 into saturation.
