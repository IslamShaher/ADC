# SAR Control Logic Design

## Specifications

- **Clock Frequency**: 160 MHz
- **Resolution**: 11 bits
- **State Machine**: Sequential SAR algorithm
- **Power**: 2-3 mW
- **Latency**: 1 cycle (6.25 ns)

## Functionality

- Control CDAC switching
- Store bit decisions
- Generate control signals for comparator
- Interface with calibration engine

## Testbench Files

See `testbench/` directory for:
- State machine verification
- Timing verification
- Control signal generation test
