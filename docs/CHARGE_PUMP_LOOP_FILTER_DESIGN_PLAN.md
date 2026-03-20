# Charge Pump and Loop Filter Design Plan
## ADC System for 4096-QAM WLAN PLL

**Version**: 1.0  
**Date**: 2026-03-13  

---

## 1. Project Context

- **ADC application**: 4096-QAM WLAN (802.11be, WiFi7), 320 MHz channel bandwidth
- **PLL role**: LO synthesis for 5 GHz band (5.0–5.9 GHz)
- **Block scope**: Charge Pump (CP) + passive Loop Filter (LF); LF output drives **varactor** (VCO control)
- **Architecture**: Type-II CP fractional-N PLL (Baseline B)
- **Design constraints**: KVCO 50–150 MHz/V; PFD/CP/LF jitter budget 25 fs (nom), 30 fs (worst-case)

---

## 2. Design Flow Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. SPEC DERIVATION                                                       │
│    - From pll_wifi7_5ghz_4096qam_noise_budget.csv                        │
│    - From VCO_ARCHITECTURE_AND_SPECS.md (KVCO)                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. BEHAVIORAL LOOP DESIGN                                                │
│    - Pick Icp, C1, R1, C2 for target ωc, PM, spur attenuation            │
│    - Sweep KVCO (50, 80, 150 MHz/V) for robustness                       │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 3. CHARGE PUMP CIRCUIT DESIGN                                            │
│    - Current source design (UP/DN matching)                              │
│    - Dead zone minimization                                              │
│    - Noise optimization                                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 4. LOOP FILTER IMPLEMENTATION                                            │
│    - R1, C1, C2 (and optionally R2, C3) sizing                           │
│    - Layout: minimal parasitic, isolated from digital                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 5. TESTBENCH VALIDATION                                                  │
│    - Per-block testbenches (see CP_LF_TESTBENCH_HANDOFF.csv)             │
│    - Integrated PLL behavioral/circuit-level verification                │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Design Phases

### Phase 1: Spec Closure

| Task | Input | Output |
|------|-------|--------|
| Extract CP/LF specs from noise budget | pll_wifi7_5ghz_4096qam_noise_budget.csv | Jitter allocation (25/30 fs) |
| Define KVCO design range | VCO_ARCHITECTURE_AND_SPECS.md | KVCO = 50–150 MHz/V |
| Define loop BW and PM | pll_wifi7_5ghz_4096qam_design_sheet.md | BW 0.5–3 MHz, PM ≥55°/45° |

### Phase 2: Behavioral Loop Design

| Task | Input | Output |
|------|-------|--------|
| Choose nominal KVCO | 80 MHz/V (mid-range) | Design center |
| Solve for C1, R1, C2 | K=Icp·Kvco/(2πN), ωc, ζ | Component values |
| Sweep KVCO corners | 50, 80, 150 MHz/V | Robustness check |
| Document loop equations | LOOP_FILTER_AND_CHARGE_PUMP_DESIGN.md | Design doc |

### Phase 3: Charge Pump Schematic

| Task | Input | Output |
|------|-------|--------|
| Design current mirrors | Icp target (e.g. 100 µA) | Matching, Rout |
| Minimize dead zone | PFD interface | < 50 ps equiv |
| Noise optimization | 25 fs budget | Device sizing, bias |
| Layout | Symmetry, isolation | GDS for CP |

### Phase 4: Loop Filter Layout

| Task | Input | Output |
|------|-------|--------|
| Size R1 (noise vs zero) | Behavioral values | Final R1 |
| Select C1, C2 type | MIM/MOM, voltage coeff | Cap spec |
| Layout | Low parasitic | GDS for LF |

### Phase 5: Integration and Test

| Task | Input | Output |
|------|-------|--------|
| CP standalone testbenches | tb_cp_* | Metrics vs spec |
| LF standalone testbenches | tb_lf_* | Z(s), noise |
| Integrated CP+LF+PFD behavioral | Verilog-A or Spectre | Closed-loop PN/jitter |

---

## 4. Key Design Parameters (Summary)

| Parameter | Target | Source |
|-----------|--------|--------|
| fref | 40 MHz | Design sheet |
| N | ~125 | 5 GHz / 40 MHz |
| Loop BW | 0.5–3 MHz (nom 1.5 MHz) | Design sheet |
| Phase margin | ≥55° (nom), ≥45% (worst) | Design sheet |
| KVCO | 50–150 MHz/V (nom 80) | VCO spec |
| PFD/CP/LF jitter | 25 fs (nom), 30 fs (worst) | Noise budget |
| CP current match | < 1% | Spur control |
| CP dead zone | < 50 ps equiv | In-band noise |
| LF order | 3rd (option 4th) | Type-II |

---

## 5. Dependencies

- **VCO**: Varactor and KVCO characterization must be available (or use behavioral model).
- **PFD**: PFD design and timing affect CP dead zone; coordinate interface.
- **PDK**: Resistor and capacitor models (MIM, MOM, poly) for accurate LF simulation.

---

## 6. Deliverables

1. **LOOP_FILTER_AND_CHARGE_PUMP_DESIGN.md** – Loop design document (done)
2. **CHARGE_PUMP_LOOP_FILTER_DESIGN_PLAN.md** – This plan (done)
3. **CP_LF_TESTBENCH_HANDOFF.csv** – Testbench list and metrics
4. **CP_LF_TESTBENCH_HANDOFF.xlsx** – Excel handoff (built from script)
5. **CP/LF netlists** – To be created in `PLL/ChargePump/` and `PLL/LoopFilter/` (or equivalent)

---

## 7. References

- `docs/pll_wifi7_5ghz_4096qam_report.md`
- `docs/pll_wifi7_5ghz_4096qam_design_sheet.md`
- `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
- `docs/VCO_ARCHITECTURE_AND_SPECS.md`
- `docs/LOOP_FILTER_AND_CHARGE_PUMP_DESIGN.md`
