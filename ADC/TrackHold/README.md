# Track-and-Hold (T/H) Design

## Specifications

- **Input Bandwidth**: ≥ 640 MHz
- **Hold Bandwidth**: ≥ 1 GHz
- **Settling Time**: < 500 ps (to 0.1% accuracy)
- **Aperture Jitter**: < 100 fs rms
- **Hold Droop**: < 0.1% (during ~6 ns conversion)
- **Input Range**: ±0.5 V to ±1.0 V (differential)
- **THD**: < -80 dBc
- **Power**: 5-10 mW

## Design

- **Bootstrapped switch**: For low on-resistance and linearity
- **Hold capacitor**: 200-500 fF
- **Buffer**: Low-noise buffer after hold capacitor

## Testbench Files

See `testbench/` directory for:
- Bandwidth test
- Settling time test
- Aperture jitter test
- Hold droop test
- THD test
