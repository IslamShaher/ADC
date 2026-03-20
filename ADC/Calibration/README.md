# Background Calibration Engine

## Specifications

- **Calibration Types**: Offset, Gain, Timing Skew
- **Method**: Background (during normal operation)
- **Convergence Time**: < 1 ms
- **Power**: 5-10 mW

## Calibration Algorithms

- **Offset Calibration**: Average output with zero input
- **Gain Calibration**: Test signal or dither
- **Timing Skew Calibration**: Test signal (sine) or dither ⚠️ CRITICAL

## Testbench Files

See `testbench/` directory for:
- Offset calibration convergence test
- Gain calibration convergence test
- Timing skew calibration convergence test
- Calibration accuracy test
