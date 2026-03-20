# Reference Buffer Design

## Specifications

- **Architecture**: Hybrid (Master + Per-Channel)
- **Output Voltage**: 0.5-1.0 V (programmable)
- **Output Current**: 10-20 mA per channel
- **Output Impedance**: < 10 Ω
- **Settling Time**: < 1 ns
- **Noise**: < 100 µV rms total
- **PSRR**: > 60 dB
- **Crosstalk**: < -80 dB

## Architecture

- **Master Buffer**: Folded-cascode op-amp (3-5 mW)
- **Per-Channel Buffers**: Source follower (1-2 mW each × 8)

## Testbench Files

See `testbench/` directory for:
- Voltage accuracy test
- Noise measurement
- PSRR test
- Settling time test
- Crosstalk test
- Load regulation test

## Design Files

- Master Buffer: `refbuf_master.cir`
- Per-Channel Buffer: `refbuf_channel.cir`
