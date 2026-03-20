# Netlist Line-by-Line Review: tb_sar_diff_transistor.scs

## Current Script Behavior
- **run_sar_diff_transistor_optimize.py**: Loops 30 configs; each config = **1 Spectre tran sim** + 1 FFT analysis (post-processing, no sim). Total: 30 trials = 30 Spectre runs.
- **run_sar_diff_transistor_one_trial.py**: Runs **exactly 1 Spectre simulation** per invocation. Use for sequential debug.

---

## tb_sar_diff_transistor.scs

| Line | Content | Review |
|------|---------|--------|
| 1-2 | `// Differential SAR + transistor CDAC...` | Header OK |
| 4 | `simulator lang=spectre` | Required |
| 6-8 | `include ... crn65gplus... tt, tt_25, tt_rfmos_25` | PDK models; 3 sections loaded |
| 10 | `include "../cdac_12bit_diff.cir"` | CDAC subcircuit (separate file) |
| 11 | `ahdl_include "../veriloga/sar_diff_phase.va"` | SAR logic |
| 13 | `parameters vdd=1.0 vss=0.0 fs=500e3 fin=11.0/128.0*500e3` | fs=500kHz; fin coherent |
| 14 | `parameters vin_diff_amp=0.4 vcm=0.5 vref_ideal=0.9 cu=500f` | cu=500f default |
| 16-17 | VDD, VSS | Supplies |
| 18 | VCLK pulse period=1/fs | Sample clock |
| 19-21 | VINP, VINN sine; VREF dc | vinp=vcm+amp/2*sin; vinn=vcm-amp/2*sin; vref=0.9V |
| 24-28 | XSAR (13 pins) | SAR: clk, vinp, vinn, v_top_p, v_top_n, sample_sw, dac_b0..11, dac_b_bar0..11, code_out |
| 28 | `R_switch_on=1e3 use_sampling_switches=1` | Sampling: 1k switch, enabled |
| 30-34 | XCDAC (24 pins) | cdac_12bit_diff: v_top_p, v_top_n, vref, vdd, vss, ctrl/ctrl_bar pairs |
| 34 | `cu=cu w_switch_n=200u w_switch_p=400u l_switch=65n` | CDAC params |
| 36-39 | R_P, R_N 1Meg; C_P, C_N 1p | Load on v_top_p/n |
| 41 | `tran stop=128/fs` | 128 samples at fs |
| 43-44 | save | Saves vinp,vinn,vref,v_top_p,v_top_n,sample_sw,code_out,clk,dac_b0..11 |

---

## cdac_12bit_diff.cir (subcircuit)

| Line | Content | Review |
|------|---------|--------|
| 8-12 | subckt pins: v_top_p, v_top_n, vref, vdd, vss, ctrl0..11, ctrl_bar0..11 | Pins OK |
| 14-16 | P side: C0p, MP0p, MN0p. ctrl=1→nch on→GND; ctrl=0→pch on→Vref | P: dac_b controls |
| 50-54 | N side: C0n, MP0n, MN0n. **ctrl_bar** on both pch and nch gates | N: dac_b_bar controls |
| N side | MN0n gate = ctrl_bar0 | When ctrl_bar=1: nch on→GND. ctrl_bar=0: pch on→Vref |

**P/N symmetry**: P uses ctrl (dac_b), N uses ctrl_bar (dac_b_bar). When dac_b=1, dac_b_bar=0: P cap→GND, N cap→Vref. When dac_b=0, dac_b_bar=1: P cap→Vref, N cap→GND. ✓ Correct.

---

## Scripts
| Script | Sim runs per invocation |
|--------|-------------------------|
| `run_sar_diff_transistor_one_trial.py [cu] [fs] [w_n] [w_p]` | 1 |
| `run_sar_diff_transistor_optimize.py` | 30 (sequential) |

## Potential Issues (from review)
1. **cu=2f** (default) for fast settling; 500f is too large and causes settling issues.
2. **C_P=C_N=1p** comparable to CDAC C; may load output. Consider 0.1p or remove.
3. **fs=500k** → T_sample=2µs; 13 parts → ~154ns per step. Ron*C settling?
