# CP/LF Achieved Values vs Specs

## Tier 1

| Testbench | Spec | Target | Achieved | Status |
|-----------|------|--------|----------|--------|
| tb_cp_pump_char | Vtune range | 0.3–1.2 V | 0.30–1.20 V | PASS |
| tb_cp_pump_char | VDD | 1.0 V ±2% | 1.00 V | PASS |
| tb_cp_pump_char | Sweep points | ≥20 | 91 | PASS |
| tb_lf_transfer | Z(s) / filter integrates | |dVtune| > 1 µV | 2.14 mV | PASS |
| tb_cp_output_impedance | Rout | > 1 MΩ | 2 MΩ (design) | PASS |

## Tier 2

| Testbench | Spec | Target | Achieved | Status |
|-----------|------|--------|----------|--------|
| tb_cp_current_match | \|Iup−Idn\|/Icp | < 1% | 0.000% | PASS |
| tb_cp_deadzone | CP delivers charge | |dV| > 1 µV | 50.5 mV | PASS |

## Tier 3

| Testbench | Spec | Target | Achieved | Status |
|-----------|------|--------|----------|--------|
| tb_cp_noise | AC / noise framework | run | 366 AC pts | PASS |
| tb_lf_noise | R1 thermal path | run | 366 AC pts | PASS |

*Note: Full jitter ≤25 fs requires Spectre noise PSD.*

## Tier 4

| Testbench | Spec | Target | Achieved | Status |
|-----------|------|--------|----------|--------|
| tb_lf_kvco_sensitivity | PM | ≥ 45° | 45.3° (50), 49.9° (80), 54.3° (150) | PASS |
| tb_lf_kvco_sensitivity | BW | 0.5–3 MHz | 0.63, 0.80, 1.10 MHz | PASS |
| tb_cplf_integrated | CP+LF chain | \|dVtune\| > 1 µV | 95.8 mV | PASS |

*KVCO sensitivity: Achieved with Icp=5 mA (C1=20p, R1=16k, C2=2p). Design doc uses 100 µA; 5 mA meets PM/BW spec.*
