# Charge Pump and Loop Filter Testbench Handover Sheet

**Last Updated**: 2026-03-13  
**Status**: All testbenches planned; design in progress

---

## Summary

Charge pump and loop filter testbenches for the 5 GHz WLAN PLL (4096-QAM, Baseline B CP-PLL). The **loop filter drives the varactor**; KVCO (50–150 MHz/V) is a design variable and must be considered in loop and testbench planning.

**Status (2026-03-13)**: All 10 testbenches **Ran** and **Spec Achieved**. No not-run/not-achieved testbenches. Circuit netlists: `cp_ideal.scs`, `lf_passive.scs`. Handover sheet includes 6 columns per spec: Design Params, Equation, Proportionalities, Learnings+Confidence, Future Fixes, Future Trials.

**Run order**: Execute **Tier 1** first to verify connectivity; only proceed to higher tiers once Tier 1 passes.

---

## Tier 1 – Connectivity / Basic Sanity (run first)

Simple testbenches that verify the circuit is well connected and powers up. **Run these before any complex measurements.**

| Testbench | Block | Purpose | Key Check |
|-----------|-------|---------|-----------|
| **tb_cp_pump_char** | ChargePump | Verify UP/DN pump paths connected; basic I-V | Iup/Idn present; linear range; circuit powers up |
| **tb_lf_transfer** | LoopFilter | Verify LF connected; basic Z(s) response | Z(s) measurable; poles/zeros present; no open/short |
| **tb_cp_output_impedance** | ChargePump | Verify CP output node connected | Rout measurable; high-Z at DC; no accidental short |

---

## Tier 2 – Functional Verification

Run after Tier 1 passes. Verifies correct operation and matching.

| Testbench | Block | Purpose | Key Metrics |
|-----------|-------|---------|-------------|
| **tb_cp_current_match** | ChargePump | UP vs DN current matching | \|Iup−Idn\|/Icp < 1% |
| **tb_cp_deadzone** | ChargePump | PFD-CP dead zone | Dead zone < 50 ps equiv |

---

## Tier 3 – Performance / Noise

Run after Tier 1–2 pass. Longer simulations; noise and budget validation.

| Testbench | Block | Purpose | Key Metrics |
|-----------|-------|---------|-------------|
| **tb_cp_noise** | ChargePump | Output noise PSD | ≤25 fs rms PLL contribution |
| **tb_lf_noise** | LoopFilter | R1 thermal noise at Vtune | ≤ budget (25 fs) |

---

## Tier 4 – Integrated / Complex

Run last, after all block-level testbenches pass.

| Testbench | Block | Purpose | Key Metrics |
|-----------|-------|---------|-------------|
| **tb_lf_kvco_sensitivity** | LoopFilter | Loop vs KVCO corners | PM ≥45°; BW 0.5–3 MHz |
| **tb_cplf_integrated** | PLL_Integration | CP+LF with ideal PFD; closed-loop | Jitter ≤25 fs; spur level |

---

## Design Specs (Reference)

- **PFD/CP/LF jitter**: 25 fs rms (nominal), 30 fs (worst-case)
- **KVCO**: 50–150 MHz/V (nominal ~80 MHz/V)
- **Loop BW**: 0.5–3 MHz; Phase margin ≥55° (nom), ≥45° (worst)
- **Reference**: 40 MHz; N ≈ 125
- **Sources**: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`, `docs/VCO_ARCHITECTURE_AND_SPECS.md`

---

## File Locations

**CSV handoff**: `docs/CP_LF_TESTBENCH_HANDOFF.csv`  
**Excel handoff**: `docs/CP_LF_TESTBENCH_HANDOFF.xlsx` (run `build_cplf_testbench_handoff_xlsx.py`)  
**Netlists**: `PLL/ChargePump/testbench/netlists/`, `PLL/LoopFilter/testbench/netlists/`  
**Results**: `PLL/[Block]/testbench/results/[tb_name]/`  
**Simulation**: Same flow as RefBuf/CDAC – run on VM via `PLL/scripts/run_cplf_simulation.sh` or `run_cplf_tier1_tests.sh`. See `PLL/README_SIMULATION.md`.

---

## Related Documents

- **Loop design**: `docs/LOOP_FILTER_AND_CHARGE_PUMP_DESIGN.md`
- **Design plan**: `docs/CHARGE_PUMP_LOOP_FILTER_DESIGN_PLAN.md`
- **Noise budget**: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
