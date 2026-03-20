# 12-bit Differential SAR ADC — WLAN-Oriented Working Version

**Repository checkpoint:** `SHA256:kd8cAnTwhjDl6uyon10A9mCDQ+kyzxMK7Lak/l6qyK0`

## Achieved Performance

This version achieves **ENOBfs > 11.5 bits** for a TI-SAR channel in a 16-way time-interleaved ADC targeting WLAN (320 MHz signal bandwidth):

| Configuration | ENOB | ENOBfs | Notes |
|---------------|------|--------|-------|
| Bootstrap sampler + ideal vcres CDAC | 11.97 | **12.05** | Baseline with ideal reference switches |
| Bootstrap sampler + **PDK MOS CDAC** | 11.71 | **11.78** | All reference switches replaced with nch/pch |

**Test conditions:**
- Per-channel fs = 80 MS/s (1280 MS/s / 16 channels)
- Input: ~95% full-scale differential, 318.75 MHz coherent tone (aliases to bin 1)
- 64 FFT points, 16 settle cycles

## Ideal vs PDK Parts

| Block | Ideal | PDK |
|-------|-------|-----|
| **Sampling switch** | — | Bootstrapped NMOS (nch_lvt, pch_lvt), all auxiliary switches as transistors |
| **CDAC reference switches** | vcres (Ron/Roff) | nch, pch, L=60n, w=1u, m=2^i per bit |
| **CDAC capacitors** | analogLib capacitor | analogLib capacitor |
| **SAR controller** | Verilog-A behavioral | Verilog-A behavioral |
| **Input/clock sources** | vsource | vsource |

See [FILE_DESCRIPTIONS.md](FILE_DESCRIPTIONS.md) for per-file documentation.

## Quick Run

```bash
# Bootstrap + ideal CDAC (baseline)
python ADC/System/processing/run_sar_diff_ideal_wlan_sampling_opt.py

# Or programmatically:
from ADC.System.processing.run_sar_diff_ideal_wlan_sampling_opt import run_one
import math
r = run_one('8u', 32, '0.15', sampler_kind='bootstrap_follow', cdac_kind='vcres', c_boot='1p', vgate_boot='1.0')
enobfs = r['enob'] - (20*math.log10(0.8548/0.9))/6.02

# Bootstrap + MOS CDAC (full PDK switches)
r = run_one('8u', 32, '0.15', sampler_kind='bootstrap_follow', cdac_kind='mos', c_boot='1p', vgate_boot='1.0')
```

**Requirements:** Spectre on a Linux VM (script uses plink/pscp to `192.168.1.16`), TSMC 65nm PDK model path in netlists.
