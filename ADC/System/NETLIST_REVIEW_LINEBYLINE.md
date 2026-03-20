# Netlist Line-by-Line Review (cu=2f, 1 sim per trial)

## tb_sar_diff_transistor.scs

| Ln | Content | Status |
|----|---------|--------|
| 1-2 | Comment header | OK |
| 4 | simulator lang=spectre | OK |
| 6-8 | include PDK tt, tt_25, tt_rfmos_25 | OK |
| 10 | include cdac_12bit_diff.cir | OK |
| 11 | ahdl_include sar_diff_phase.va | OK |
| 13 | parameters vdd=1.0 vss=0.0 fs=500e3 fin=11/128*fs | fs; fin=11/128*fs coherent |
| 14 | parameters vin_diff_amp=0.4 vcm=0.5 vref_ideal=0.9 cu=2f | cu=2f per user |
| 16-17 | VDD, VSS | OK |
| 18 | VCLK pulse period=1/fs rise=10p fall=10p width=0.5/fs | OK |
| 20-21 | VINP sine dc=vcm ampl=0.2 phase=0; VINN phase=180 | Differential ✓ |
| 23 | VREF dc=0.9 | OK |
| 25-28 | XSAR: clk, vinp, vinn, v_top_p, v_top_n, sample_sw, dac_b0..11, dac_b_bar0..11, code_out | OK |
| 28 | R_switch_on=1e3 use_sampling_switches=1 | OK |
| 30-34 | XCDAC: v_top_p, v_top_n, vref, vdd, vss, ctrl/ctrl_bar | OK |
| 34 | cu=cu w_switch_n=200u w_switch_p=400u l_switch=65n | OK |
| 36-37 | R_P, R_N 1Meg | OK |
| 38-39 | C_P, C_N 100f | Load (reduced from 1p) |
| 41 | tran stop=128/fs step=1p | OK |
| 43-44 | save | OK |

## cdac_12bit_diff.cir

| Ln | Content | Status |
|----|---------|--------|
| 8-12 | subckt pins, params cu=1f w_switch_n/p l_switch | cu overridden by tb |
| 14-48 | P side: C0p..C11p, MP (pch gate=ctrl_bar), MN (nch gate=ctrl) | ctrl=1→GND ✓ |
| 50-84 | N side: C0n..C11n, MP (pch gate=ctrl_bar), MN (nch gate=ctrl_bar) | ctrl_bar=1→GND ✓ |
| ends | - | OK |

P/N: When dac_b=1, dac_b_bar=0 → P cap to GND, N cap to Vref. Complementary ✓
