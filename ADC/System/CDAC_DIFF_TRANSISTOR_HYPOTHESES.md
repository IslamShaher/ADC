# Differential Transistor CDAC — Hypotheses & Debug Plan

Current state: ENOB ≈ -4.82 bits (post-sampling fix), target ≥10 bits. Previously -50 bits (flat codes).

---

## H1. Sampling Phase

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H1a | Sample duration too short for capacitive settling | Increase T_sample or reduce R_switch_on | Lengthen sample phase; try R_switch_on=100 |
| H1b | Sample time ends before vinp/vinn are stable on v_top_p/n | Plot v_top_p, vinp vs time during part 1 | Shift sample window or lengthen it |
| H1c | R_switch_on=1k limits charge transfer; caps don’t fully sample | Sweep R_switch_on 100–10k | Lower R (e.g. 100) if no blowup |
| H1d | SAR and CDAC both drive v_top during sampling | Inspect current contributions | Ensure only SAR drives during sample (check use_sampling_switches) |

---

## H2. CDAC Switch Logic (ctrl vs ctrl_bar)

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H2a | P and N sides use different control conventions; one side inverted | Verify P: ctrl=1→GND; N: ctrl_bar=1→GND | Align P/N control logic in cdac_12bit_diff.cir |
| H2b | N side should use ctrl (not ctrl_bar) for symmetry | Swap N-side gate connections | Change MN0n gate from ctrl_bar0 to ctrl0, etc. |
| H2c | Both switches on simultaneously (Vref–GND short) | Plot switch currents during conversion | Ensure one switch on per cap (ctrl/ctrl_bar exclusive) |

---

## H3. Settling & Timing

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H3a | CDAC step doesn’t settle before comparator decision | Plot v_top_p, v_top_n, vdiff per bit cycle | Lower fs; increase cu; increase switch widths |
| H3b | T_sample/13 per step is too short | Sweep fs 25k–100k | Lower fs |
| H3c | Ron*C time constant >> step duration | Estimate τ = Ron*Ctot, compare to step time | Increase w_switch_n, w_switch_p |
| H3d | Comparator samples vdiff too early | Move decision to end of half cycle | Adjust SAR phase timing |

---

## H4. Capacitor & Sizing

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H4a | cu=5p too small; LSB step below noise/leakage | Sweep cu 2p–20p | Increase cu |
| H4b | Mismatch degrades DNL/INL | Monte Carlo on cu | Improve matching or calibrate |
| H4c | Total C too small; load (R_P, C_P) dominates | Compare CDAC C_tot vs C_P=1p | Increase cu or reduce C_P |
| H4d | Bridge/midscale cap missing for 12b split | Check cdac_12bit_se vs cdac_12bit_diff topology | Add bridge cap if needed |

---

## H5. Reference & Voltages

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H5a | Vref not at 0.9 V during conversion | Plot vref vs time | Add decap or buffer |
| H5b | vdd/vss drop during switching | Plot supply nodes | Add local decoupling |
| H5c | Vref polarity or connection wrong on one side | Check P vs N Vref connection | Correct netlist pins |

---

## H6. Load & Interface

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H6a | R_P=1M, C_P=1p form undesired pole | AC analysis at v_top_p | Adjust R_P/C_P for settling |
| H6b | 1p load steals charge from CDAC | Remove C_P or reduce | Reduce C_P; use 0.1p or none |
| H6c | v_top_p/n need explicit buffer for comparator | Check comparator input impedance | Add buffer if needed |

---

## H7. SAR Logic & DAC Code

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H7a | DAC codes d0..d11 applied in wrong order (MSB vs LSB) | Trace d11..d0 vs step | Correct bit ordering in SAR |
| H7b | Trial bit (d=1) applied at wrong phase | Inspect d0..d11 vs half/part | Fix phase in sar_diff_phase.va |
| H7c | dac_b_bar not actually complement of dac_b | Plot dac_b0, dac_b_bar0 | Fix V(dac_b_bar) = 1-d in SAR |
| H7d | Comparator threshold offset (vdiff>0 vs 0.5*Vref) | Try offset in comparison | Add hysteresis or offset if needed |

---

## H8. Analysis & Extraction

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H8a | code_out sampled at wrong time | Inspect code_out vs sample instants | Change t_target in analyze_sar_fft_enob.py |
| H8b | code_out scaling (V vs code 0–4095) wrong | Check analyzer: code = V/Vdd*4095 | Fix scaling in extraction |
| H8c | FFT uses wrong fs or N | Verify T_SAMPLE, 128 samples | Align analyzer with netlist fs |
| H8d | Coherent sampling violated (fin ≠ 11/128*fs) | Check fin, fs in netlist | Set fin = 11/128*fs exactly |

---

## H9. Device & PDK

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H9a | nch/pch model or section wrong | Try tt only; check section names | Use correct Spectre sections |
| H9b | L=65n too short; leakage or Ron poor | Sweep L 65n–130n | Use longer L if needed |
| H9c | Thin-oxide vs thick-oxide choice | Compare nch vs nch_lvt | Use appropriate device type |

---

## H10. Differential Polarity

| # | Hypothesis | Test | Fix if true |
|---|------------|------|-------------|
| H10a | vdiff = v_top_p - v_top_n has opposite sign convention | Invert comparator: keep bit if vdiff < 0 | Swap v_top_p, v_top_n in comparison |
| H10b | P/N sides swapped vs expected | Swap P and N pin connections | Correct cdac instance order |

---

## Suggested debug order

1. **H8a, H8b** — Confirm extraction and scaling (quick).
2. **H3a, H3b** — Check settling; lower fs, raise cu.
3. **H2a, H2b** — Validate P/N switch logic.
4. **H1a–H1c** — Refine sampling.
5. **H4a, H6b** — Capacitor and load sizing.

---

## One-liner tests

```bash
# Run single trial (cu=5p, fs=100k)
python ADC/System/processing/run_sar_diff_transistor_single.py

# Full 30-trial sweep
python ADC/System/processing/run_sar_diff_transistor_optimize.py

# FFT analysis on results
python ADC/System/processing/analyze_sar_fft_enob.py ADC/System/results/tb_sar_diff_transistor
```
