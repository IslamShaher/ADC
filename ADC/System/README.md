# System-Level Integration

## System Architecture

8-channel time-interleaved SAR ADC:
- 8× SAR ADC channels @ 160 MS/s each
- Time-interleaving to 1280 MS/s
- Background calibration
- Reference buffer distribution

## System Specifications

- **Total Sampling Rate**: 1280 MS/s
- **Resolution**: 11 bits
- **System SFDR**: ≥ 70 dBc
- **System SNDR**: ≥ 58 dB
- **Total Power**: 80-120 mW

## Testbench Files

See `testbench/` directory for:
- Full system simulation
- SFDR measurement
- SNDR measurement
- Power measurement
- WiFi 7 signal test (320 MHz, 4096-QAM)
