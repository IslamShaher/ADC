# ADC SAR Testbench Handover — LangGraph Agent

## Design Specs (target)

| Spec | Target | Notes |
|------|--------|-------|
| ENOB | ≥ 10 bits | Full-scale sine, coherent sampling |
| SINAD | ≥ 60 dB | Derived from ENOB: SINAD ≈ 1.76 + 6.02×ENOB |
| Resolution | 12 bit | 4096 codes (0–4095) |
| Samples | 128 | FFT analysis |
| Coherent | f_in = (11/128)×f_s | Bin 11, no spectral leakage |

## Current Status

### Passing
- **tb_sar_diff_ideal.scs** + **sar_diff_ideal.va**: Fully ideal behavioral SAR. Spectre completes; Python behavioral verify reports **11.81 ENOBfs**. FFT from Spectre data shows flat codes (112..112) — possible code extraction/timing bug.

### Failing
- **tb_sar_diff_ideal_cdac.scs** + **sar_diff_phase.va** + **cdac_diff_ideal.va**: Spectre blows up with "Signal V = 1 GV exceeds blowup limit". Simulation terminates prematurely; all codes 0.
- **tb_sar_diff_transistor.scs** + **cdac_12bit_diff.cir**: Spectre completes but ENOB ≈ -50 (flat codes), vdiff settles ~−7 mV.

## Known Issues

1. **Spectre blowup (ideal CDAC)**: sar_diff_phase + cdac_diff_ideal.va causes voltage/current blowup. Attempted fixes: remove SAR sampling switches, CDAC handles sampling; still blows. Likely Verilog-A current/voltage contribution instability.
2. **Flat codes (ideal flow)**: tb_sar_diff_ideal runs but analyze_sar_fft_enob extracts constant codes. Possible causes: wrong sample time (t_target), code_out scaling (V vs code), or PSF format.
3. **Flat codes (transistor CDAC)**: CDAC output steps too small; vdiff far from zero; comparator sees wrong polarity.

## File Map

```
ADC/System/
├── netlists/
│   ├── tb_sar_diff_ideal.scs       # Ideal SAR (working Spectre)
│   ├── tb_sar_diff_ideal_cdac.scs  # Split SAR+CDAC (blowup)
│   └── tb_sar_diff_transistor.scs  # Transistor CDAC (low ENOB)
├── veriloga/
│   ├── sar_diff_ideal.va           # All-in-one ideal
│   ├── sar_diff_phase.va           # SAR with dac_b, sample_sw
│   └── cdac_diff_ideal.va          # Ideal differential CDAC
├── processing/
│   ├── run_sar_diff_sim.py         # Runs tb_sar_diff_ideal
│   ├── run_sar_diff_ideal_cdac.py  # Runs tb_sar_diff_ideal_cdac
│   ├── run_sar_diff_transistor_optimize.py
│   ├── analyze_sar_fft_enob.py     # FFT/SINAD/ENOB from results
│   └── verify_sar_diff_ideal.py    # Python behavioral verify (11.81 ENOB)
└── results/
    ├── tb_sar_diff_ideal/
    ├── tb_sar_diff_ideal_cdac/
    └── tb_sar_diff_transistor/
```

## Execution Flow

1. Run simulation: `python ADC/System/processing/run_sar_diff_sim.py` (or run_sar_diff_ideal_cdac.py)
2. Spectre runs on VM (192.168.1.11) via plink/pscp
3. Results copied to `ADC/System/results/<tb_name>/`
4. FFT analysis: `python analyze_sar_fft_enob.py <results_dir>`
5. Outputs: sar_128_codes.txt, sar_fft_bin_table.csv, sar_fft_spectrum.png

## Simulation Parameters

- fs = 50 MHz (or configurable)
- fin = (11/128)×fs (coherent)
- Vref = 0.9 V, VDD = 1.0 V
- vin_diff_amp = 0.4 (or 0.8999 for full-scale in verify)

## VM Access

- Host: root@192.168.1.11
- Password: elc411
- Cadence/Spectre expected at /opt/cadence or similar

## LangGraph Agent

Run the debug agent:
```bash
pip install -r requirements_langgraph.txt
python run_sar_agent.py --testbench tb_sar_diff_ideal --max-iter 5 --target-enob 10
```

Flow: Executor → Analyzer → Spec Check → (if not done) Diagnostician → Fix Proposer → Apply Edits → Executor

Nodes use rule-based logic. To extend with an LLM for richer diagnosis and fix proposals, inject a ChatModel into `diagnostician_node` and `fix_proposer_node` and pass the handover doc + state as context.
