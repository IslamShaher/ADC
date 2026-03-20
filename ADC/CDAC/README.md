# Capacitor DAC (CDAC) Design

## Specifications

- **Resolution**: 11 bits
- **Architecture**: Split-capacitor (5+6 bits)
- **Unit Capacitor**: 8 fF (MOM)
- **Total Capacitance**: ~1.62 pF (differential)
- **Settling Time**: < 1 ns per bit
- **Noise**: ~50 µV rms (KT/C)
- **INL**: < 1 LSB
- **DNL**: < 0.5 LSB

## Capacitor Array

- **MSB Array**: 32 × 8 fF = 256 fF (5 bits)
- **LSB Array**: 64 × 8 fF = 512 fF (6 bits)
- **Bridge Capacitor**: 1 × 8 fF = 8 fF
- **Dummy Capacitors**: 4 × 8 fF = 32 fF

## Testbench Files

See `testbench/` directory for:
- Capacitor matching test
- Settling time test
- Linearity (INL/DNL) test
- Noise test

## Design Files

- Schematic: `cdac_schematic.cir` (or your format)
- Layout: `cdac_layout.gds` (or your format)
