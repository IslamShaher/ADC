## Analog PLL design sheet (Wi‑Fi 7 / 802.11be, 4096‑QAM, 320 MHz)

### System targets (what we must meet)

- **Carrier / band**: 5 GHz WLAN LO (target 5.0–5.9 GHz coverage for 5 GHz band; extendable to 6 GHz band with wider VCO range)
- **Channel BW**: 320 MHz (802.11be)
- **Modulation**: 4096‑QAM (EVM limit commonly cited as **−38 dB**) — see discussion + citations in `docs/pll_wifi7_5ghz_4096qam_report.md`
- **LO-only jitter spec (design target)**: **≤ 80 fs rms @ 5 GHz** (integrated; includes spurs)
  - Related benchmark: recent Wi‑Fi‑7‑motivated PLL literature often cites **IPN ≲ −51 dBc** / **~89 fs rms at 7.115 GHz** as a link-driven requirement (see survey in `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`). If interpreted as a **phase-error** constraint, the **allowed time jitter at 5 GHz is larger** (roughly scales as $1/f$), so **80 fs** is conservative.

### Architecture baseline (analog-centric)

- **Baseline A (recommended)**: **Analog fractional‑N sampling PLL / sampling‑PD PLL** (analog loop + fractional control assisted by sampling/DTC)
  - Goal: best FoM + spur control with analog loop predictability.
- **Baseline B (fallback)**: **Type‑II CP fractional‑N PLL (ΣΔ)** with careful spur mitigation
  - Goal: simpler implementation; typically worse spur/FoM unless extra calibration is added.

### Loop-level requirements

- **Loop type**: Type‑II, 3rd–4th order
- **Loop bandwidth (programmable)**: **~0.5–3 MHz** (start point; final selection depends on reference quality vs VCO PN)
- **Phase margin**: **≥ 55°** (nominal), ≥ 45° (worst-case PVT)
- **Reference frequency**: **40 MHz** crystal-derived reference (practical WLAN anchor)

### Component requirements (top-level)

- **VCO**
  - **Tuning range**: ≥ 5.0–5.9 GHz with PVT margin (wider if also covering 6 GHz band)
  - **Kvco**: moderate (avoid excessive control-node noise / supply pushing)
  - **Phase-noise targets**: define at least @100 kHz, @1 MHz, @10 MHz offsets once loop BW is chosen

- **Reference / XO path**
  - **XO jitter**: specify integrated jitter and duty-cycle distortion after buffering
  - **Isolation**: prevent reference-buffer switching noise coupling into VCO tank/control node

- **Phase detector / PFD/CP (if CPPLL path)**
  - **Dead zone**: small
  - **Current matching**: tight (primarily for spur control)

- **Divider / fractional modulator**
  - **Spurs**: initial target **worst-case fractional spur ≤ −60 dBc**
  - **Quantization noise**: shaped out of band; avoid strong idle tones

### Noise/jitter budgeting (deliverable)

- Budget-of-record: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
- Acceptance: **RSS(integrated jitter contributions) ≤ 80 fs** nominal, ≤ 95 fs worst-case

### Acceptance tests (later)

- **SSB phase noise**: offsets spanning (example) 1 kHz → 100 MHz
- **Integrated phase noise / rms jitter**: state explicit integration limits; include spurs in methodology
- **Spurs**: reference + fractional spurs across channels (especially near integer boundaries)
- **Lock time**: representative channel hop

***

### Pointers

- **Full narrative + derivations**: `docs/pll_wifi7_5ghz_4096qam_report.md`
- **Paper metrics table**: `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
- **Noise budget table**: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
