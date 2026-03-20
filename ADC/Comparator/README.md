# Comparator Design

## Specifications

- **Resolution**: < 0.5 LSB (for 11-bit: 0.5-1 mV)
- **Propagation Delay**: < 1 ns
- **Input Offset**: < 2 mV (pre-calibrated or auto-zero)
- **Input Noise**: < 0.3 mV rms
- **Kickback**: < 10 mV
- **Power**: 2-3 mW
- **Hysteresis**: < 0.5 mV

## Design Options

- **StrongARM latch**: Fast, low power
- **Dynamic comparator with pre-amplifier**: Better noise performance

## Testbench Files

See `testbench/` directory for:
- Offset measurement
- Noise test
- Propagation delay test
- Kickback test
- Hysteresis test
