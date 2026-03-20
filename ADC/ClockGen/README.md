# Clock Generation & Distribution

## Specifications

- **Master Clock**: 1280 MHz
- **Output Clocks**: 8× 160 MHz
- **Phase Spacing**: 45° (360°/8)
- **Phase Accuracy**: < 0.5°
- **Clock Skew**: < 1 ps (between channels)
- **Clock Jitter**: < 100 fs rms
- **Duty Cycle**: 50% ± 2%
- **Power**: 5-10 mW

## Architecture

- **Clock Divider**: 1280 MHz → 160 MHz
- **Phase Generator**: Generate 8 phases (0°, 45°, ..., 315°)
- **Clock Distribution Tree**: Low-skew distribution to 8 channels

## Testbench Files

See `testbench/` directory for:
- Phase accuracy test
- Clock skew test
- Jitter measurement
- Duty cycle test
