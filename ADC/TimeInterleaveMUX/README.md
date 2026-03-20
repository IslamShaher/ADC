# Time-Interleaving MUX

## Specifications

- **Inputs**: 8× 11-bit @ 160 MS/s
- **Output**: 11-bit @ 1280 MS/s
- **Latency**: < 1 cycle (781 ps)
- **Glitch**: < 0.5 LSB
- **Power**: 3-5 mW

## Design

- 8:1 digital MUX
- Clocked at 1280 MHz
- Careful timing to avoid glitches

## Testbench Files

See `testbench/` directory for:
- MUX functionality test
- Timing verification
- Glitch measurement
