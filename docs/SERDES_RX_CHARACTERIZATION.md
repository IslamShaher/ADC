# SerDes RX Characterization Guide

**Target**: MSc_2022_SerDes RX path (summer_halfrate: half-rate DFE + CTLE)  
**Last updated**: 2026-03-06

---

## 1. What to Characterize (Overview)

| Area | What you measure | Why |
|------|------------------|-----|
| **BER / Eye** | Bit Error Rate, eye opening (UI, amplitude) | Core link quality |
| **Bathtub curve** | BER vs sampling phase (and voltage) | Timing margin, setup/hold |
| **Jitter tolerance** | BER vs RJ/DJ or sinusoidal jitter | Robustness to jitter |
| **Equalization** | CTLE/DFE tap tuning (rffe, rf22, R_Shunt, rd, DFE taps) | Channel compensation |
| **Sensitivity** | Min amplitude for target BER | Input swing requirement |
| **Offset / DC** | Input offset, common-mode | Robustness and yield |

Your **summer_halfrate** block already has CTLE variables in ADEXL (**rffe**, **rf22**, **R_Shunt**, **rd**); characterization ties specs to these and to the full RX path.

---

## 2. Testbench / Stimulus Requirements

- **Stimulus**: PRBS (e.g. PRBS7/9/11/15) or known pattern at the **target data rate** (e.g. 5 Gb/s for half-rate 2.5 GHz clock).
- **Channel**: Include a **channel model** (e.g. lossy cable/PCB model or S-parameters) in the testbench so that CTLE/DFE are stressed. For “ideal channel” tests, use short channel to measure RX alone.
- **Clock**: Half-rate clock (e.g. 2.5 GHz) with controllable **phase** and optional **jitter** for bathtub and jitter tolerance.
- **Sweeps**: Phase (0–1 UI), amplitude, and (in ADEXL) design variables (rffe, rf22, R_Shunt, rd, and DFE taps if exposed).

---

## 3. Characterization Plan (Concrete Tests)

### 3.1 Transient / eye (what you have today)

- **Analysis**: Transient (e.g. 20 ns), save allpub (or at least diff input/output and clock).
- **Use**: Waveform sanity, eye opening, qualitative EQ behavior.
- **Next step**: Add **calculator expressions** in ADEXL for eye height/width (e.g. at mid‑UI) and export to CSV, or post-process in Python from `tran.tran`.

### 3.2 BER / bathtub (target: BER vs phase and optionally vs amplitude)

- **Idea**: Run many bits (long transient or multiple runs), compare slicer output to expected PRBS, count errors.
- **In Cadence**: Use **Verilog-A PRBS** (or AMS) as stimulus and **BER tool / Explorer** (or Ocean script) to sweep **sampling phase** (e.g. 0–1 UI) and optionally **amplitude**; plot BER vs phase (bathtub) and vs amplitude.
- **Metric**: Phase margin at target BER (e.g. 1e-12), eye width; amplitude margin at target BER, eye height.

### 3.3 Jitter tolerance

- **Idea**: Add **bounded uncorrelated jitter (BUJ)** or **sinusoidal jitter (SJ)** to clock or data; measure BER vs jitter magnitude (and frequency for SJ).
- **Metric**: Max RJ/DJ or SJ amplitude for which BER stays below target (e.g. 1e-12).

### 3.4 CTLE / DFE tuning (equalization)

- **Design variables** (already in ADEXL for summer_halfrate): **rffe**, **rf22**, **R_Shunt**, **rd** (and DFE taps if in the schematic).
- **Sweeps**: In ADEXL, run parameter sweeps on these variables (e.g. 3–5 points per variable) and record:
  - Eye height / width (from calculator or post-processing),
  - BER at nominal phase (or bathtub width at target BER).
- **Goal**: Find a range that meets eye/BER specs and optionally optimize for margin or power.

### 3.5 Sensitivity (min amplitude)

- **Sweep**: Input differential amplitude (e.g. from 50 mV to 500 mV) with fixed channel and EQ.
- **Metric**: Minimum amplitude for which BER ≤ target (e.g. 1e-12) at nominal phase.

### 3.6 Offset / DC

- **Tests**: Input common-mode sweep; optional input offset (e.g. ±20 mV) to mimic mismatch.
- **Metrics**: BER vs common-mode; max offset for which BER still meets target.

---

## 4. Where to Do It (Cadence flow)

- **ADEXL** (MSc_2022_SerDes:summer_halfrate:1, view **adexl**):  
  - Use for **transient**, **sweeps** of CTLE/DFE variables, and (if configured) **BER/bathtub**.
- **Stimulus**: Replace or add a **PRBS source** (Verilog-A or AMS) in the testbench if not already present.
- **Results**:  
  - Waveforms: copy `.raw` (or `tran.tran`) to project and use `plot_summer_halfrate_waveforms.py` for plots.  
  - Numbers: export ADEXL results/measures to CSV for bathtub, sensitivity, and EQ sweeps.

---

## 5. Suggested Order of Implementation

1. **Stabilize transient**: Run ADEXL (Virtuoso GUI) for summer_halfrate, get `.raw`/`tran.tran`, confirm waveforms with the Python plot script.
2. **Define “good”**: Choose target BER (e.g. 1e-12) and data rate; fix channel model (lossy vs ideal).
3. **Add PRBS + BER**: Add PRBS stimulus and BER measurement (ADEXL BER tool or Ocean); generate one bathtub curve.
4. **Sweep EQ**: Parameter sweep rffe, rf22, R_Shunt, rd (and DFE taps) and log eye/BER.
5. **Sensitivity**: Amplitude sweep; report min amplitude at target BER.
6. **Jitter**: Add jitter to clock/data and run jitter tolerance.
7. **Offset/CM**: Optional DC/common-mode sweeps.

---

## 6. One-Page Checklist

| # | Test | Stimulus | Sweep | Metric | Status |
|---|------|----------|--------|--------|--------|
| 1 | Transient / eye | Step or PRBS | — | Waveforms, eye open | ✅ (ADEXL tran) |
| 2 | Bathtub | PRBS | Phase 0–1 UI | BER(phase), eye width @ BER | 🔲 |
| 3 | Sensitivity | PRBS | Amplitude | Min V at target BER | 🔲 |
| 4 | EQ tuning | PRBS + channel | rffe, rf22, R_Shunt, rd | Eye/BER vs EQ | 🔲 |
| 5 | Jitter tolerance | PRBS + jitter | Jitter magnitude | Max jitter @ target BER | 🔲 |
| 6 | Offset / CM | PRBS | Offset / Vcm | BER vs offset/CM | 🔲 |

---

## 7. References (in project)

- **ADEXL**: `run_adexl_summer_halfrate.il` — runs MSc_2022_SerDes:summer_halfrate:1 (CTLE enabled).
- **Waveforms**: `plot_summer_halfrate_waveforms.py` — plots from `summer_halfrate_results.raw/tran.tran` or synthetic.
- **VM**: `docs/VM_ACCESS_192.168.1.5.md` — access to library and simulations on 192.168.1.5.
