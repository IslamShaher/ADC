# Circuit Agent — Mixed-Signal Design Workspace

This workspace contains ADC, VCO, PLL, and CTLE designs. The **ADC** folder holds the main working SAR ADC version with documented performance.

## ADC — 12-bit Differential SAR (WLAN-Oriented)

**Checkpoint:** `SHA256:kd8cAnTwhjDl6uyon10A9mCDQ+kyzxMK7Lak/l6qyK0`

- **ENOBfs 11.78–12.05 bits** (bootstrap sampler, optional PDK MOS CDAC)
- Bootstrap sampling switch: all PDK nch_lvt/pch_lvt
- CDAC: ideal vcres or PDK nch/pch reference switches
- See [ADC/README.md](ADC/README.md) and [ADC/FILE_DESCRIPTIONS.md](ADC/FILE_DESCRIPTIONS.md)

## Folder Layout

| Folder | Description |
|--------|-------------|
| `ADC/` | SAR ADC, CDAC, comparator, reference buffer, time-interleave |
| `VCO/` | VCO schematics and testbenches |
| `PLL/` | PLL loop filter, charge pump |
| `docs/` | CTLE simulation docs |
| `ctle_ac_results/` | CTLE AC simulation outputs |
