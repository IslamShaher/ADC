## Analog PLL for Wi‑Fi 7 (802.11be) 4096‑QAM @ 5 GHz

### Scope

This report is a **paper-based requirements definition** (no circuit runs) for an LO synthesizer/PLL intended to support **802.11be / Wi‑Fi 7**, **4096‑QAM**, **320 MHz channel bandwidth**, with the LO centered around **5 GHz (WLAN band)**.

Repo artifacts:

- **Paper survey**: `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`
- **Noise/jitter budget template**: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`
- **One-page design sheet**: `docs/pll_wifi7_5ghz_4096qam_design_sheet.md`

### 1) System requirement: 4096‑QAM EVM → LO phase error → LO jitter

#### 1.1 EVM anchor (paper-anchored)

Direct public access to the full 802.11be spec tables is limited. In practice, **recent WLAN/Wi‑Fi‑7‑motivated PLL papers cite the 4096‑QAM EVM limit and translate it into an LO integrated phase-noise / jitter requirement**.

In the surveyed recent JSSC/ISSCC-era literature (see entries **P2** and **P3**), a Wi‑Fi‑7‑class requirement is commonly summarized as:

- **Integrated phase noise (SSB)**: about **−51 dBc**
- Equivalent **rms jitter**: about **89 fs** at the **upper WLAN frequency (~7.115 GHz)**

We treat that as a **paper-anchored system requirement class** for Wi‑Fi‑7‑grade links.

Important nuance: if the underlying constraint is effectively a limit on **rms phase error** ($\sigma_\phi$), then the corresponding **allowed time jitter** scales roughly as $1/f_\mathrm{LO}$:

$$\sigma_t = \frac{\sigma_\phi}{2\pi f_\mathrm{LO}}$$

So a “89 fs @ 7.115 GHz” class requirement corresponds to a **larger** allowed $\sigma_t$ at 5 GHz (roughly $89\cdot 7.115/5 \approx 127$ fs for the same $\sigma_\phi$). Using **80 fs @ 5 GHz** is therefore a conservative LO-only target.

#### 1.2 Convert EVM allocation → jitter (simple sanity check)

For small phase noise and when LO phase error dominates EVM (a *conservative* first-order model):

$$\mathrm{EVM}_{\mathrm{LO}} \approx \sigma_\phi\ \ (\mathrm{radians})$$

Given an EVM limit of −38 dB:

$$\mathrm{EVM}_{\mathrm{total}} = 10^{-38/20} \approx 0.0126$$

You generally **cannot allocate all** of this to LO. If we allocate 25% of total EVM to LO:

$$\mathrm{EVM}_{\mathrm{LO}} \approx 0.25\cdot 0.0126 = 0.00315 \Rightarrow \sigma_\phi\approx 0.00315\ \mathrm{rad}$$

Convert phase error to time jitter:

$$\sigma_t = \frac{\sigma_\phi}{2\pi f_\mathrm{LO}}$$

At **5 GHz**:

$$\sigma_t \approx \frac{0.00315}{2\pi\cdot 5\cdot 10^9}\approx 100\ \mathrm{fs}$$

This sits in the same order as the **~89 fs** paper-anchored Wi‑Fi‑7-class number (differences come from allocation and integration limits).

#### 1.3 Adopt the working LO targets for 5 GHz

We adopt:

- **Nominal LO-only integrated jitter**: **≤ 80 fs rms @ 5 GHz**
- **Worst-case LO-only integrated jitter**: **≤ 95 fs rms @ 5 GHz**

These are used for budgeting and margining (see the budget CSV).

### 2) Integration limits: what “integrated jitter” means for wideband OFDM

Integrated phase noise/jitter depends strongly on the **integration limits**. OFDM receivers also treat close-in PN (common phase error, trackable) differently than far-out PN (ICI-like effects).

For requirements capture, define two ranges (and keep them explicit in future work):

- **Control / close-in**: 1 kHz → 20 MHz
- **Wideband (conservative for 320 MHz)**: 1 kHz → 160 MHz (half-channel)

When comparing papers, always use **the paper’s reported integration range**.

#### 2.1 OFDM-specific note (CPE vs ICI)

802.11ax/be OFDM uses long symbols and relatively small subcarrier spacing (commonly **78.125 kHz** numerology in HE/EHT modes). A practical implication:

- **Very close-in PN** (offsets well below subcarrier spacing) behaves mostly like **common phase error (CPE)** and can be partially tracked/corrected by pilots/decision-directed loops.
- **Far-out PN** (offsets comparable to or above subcarrier spacing, extending into tens/hundreds of MHz) contributes more to **ICI-like degradation** and is less correctable.

Because of this, many LO specs in practice are framed as **integrated PN/jitter over a defined offset band** plus **separate spur constraints**, rather than a single “DC-to-Nyquist” scalar.

#### 2.2 Converting phase-noise PSD to rms phase/time jitter (definition)

If SSB phase noise is expressed as $L(f)$ in dBc/Hz (single-sideband), then the rms **phase** error variance is commonly related by:

$$\sigma_\phi^2 \approx 2\int_{f_1}^{f_2} 10^{L(f)/10}\,df$$

and the corresponding **time jitter** is:

$$\sigma_t = \frac{\sigma_\phi}{2\pi f_\mathrm{LO}}$$

This is why all requirements in this report always specify (or require) the integration limits $[f_1,f_2]$.

### 3) Architecture research: power-efficient loops with good FoM

From the survey (see `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv` for complete details):

- **Analog fractional‑N sampling PLL / sampling‑PD PLL** (P2, JSSC 2018, Samsung) reports **75 fs rms** (integrated from **10 kHz to 10 MHz**) and **FoM = −249.7 dB** in the **5.5–7.3 GHz** range (directly relevant to WLAN/6 GHz bands). Power: **18.9 mW** in 28 nm CMOS. Fractional spurs **< −64 dBc** across the frequency range. This paper demonstrates DTC-based background gain calibration and is the closest match to our 5 GHz WLAN LO target.

- **DTC-assisted fractional‑N PLLs** (P3, JSSC 2024) report **57.3 fs rms** and **FoM = −252.4 dB** with **−63.4 dBc** fractional spurs at 8.75 GHz, using a reverse-concavity variable-slope DTC. This represents **state-of-the-art FoM and spur suppression**, and explicitly motivates Wi‑Fi‑7-class requirements.

- **ISSCC 2025 papers** show continued progress: P4 (PLL-XO co-design) achieves **63.3 fs rms** with **FoM_J = −255.2 dB** (including XO power/noise) at 4.6 GHz. P5 (digital PLL) achieves **65 fs rms** with **FoM_jitter = −272 dB** at 10.1 GHz using quantization-error-compensating BBPD.

- A recent **Wi‑Fi‑7‑motivated CP‑PLL** example in **22 nm FD‑SOI** (P11) reports **56 fs rms** and **−65 dBc spur** in the 7.5–9.6 GHz range, reinforcing that **CP‑PLL + modern spur control** can reach Wi‑Fi‑7‑class numbers in advanced nodes.

- **Older CPPLL + ring VCO** designs (P7, ESSCIRC 2009) are most useful as **noise analysis methodology** rather than performance targets in modern nodes.

**Architecture recommendation for an “analog PLL” design spec**:

- **Baseline A (recommended)**: analog-centric **sampling PLL / sampling-PD** with fractional control assisted by DTC/sampling techniques (best FoM / spur control at low power).
- **Baseline B (fallback)**: Type‑II **CP fractional‑N (ΣΔ)**, accepting more work to meet spur and FoM targets.

#### 3.1 Baseline selected for this requirements sheet

We select **Baseline A** as the default: **analog fractional‑N sampling PLL / sampling‑PD PLL**, because it is the closest “analog” architecture that is **already demonstrated** at WLAN/6 GHz frequencies with **sub‑100 fs rms jitter** and competitive FoM (see survey entry P2).

Concrete loop assumptions (starting point for design/spec closure):

- **Reference**: 40 MHz crystal-derived reference
- **Frequency plan (5 GHz)**: $N \approx f_\mathrm{LO}/f_\mathrm{ref} \approx 125$ (fractional‑N required for fine channel plan)
- **Loop bandwidth**: programmable, start at **~1.5 MHz nominal** (0.5–3 MHz range)
- **Phase margin**: **~60° nominal** (≥55° goal), ≥45° worst-case
- **Spur target**: worst-case fractional spur **≤ −60 dBc** (initial), with a path to ≤ −63 dBc in “best effort” mode (paper-consistent)

Fallback (Baseline B) is still kept as a requirements alternative if sampling‑PD implementation complexity is undesired.

### 4) Phase-noise distribution (budgeting across blocks)

We distribute the total jitter budget across blocks and sum in quadrature:

$$\sigma_{t,\mathrm{total}} = \sqrt{\sum_i \sigma_{t,i}^2}$$

PLL noise-shaping intuition:

- **Reference / PFD/CP / divider noise** tends to be **low-pass shaped** to the output (dominant inside loop BW).
- **VCO noise** tends to be **high-pass shaped** to the output (dominant outside loop BW).

This is why loop bandwidth is central: it sets the crossover.

The budgeting template is in:

- `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`

### 5) Translating budgets into block requirements

Once loop bandwidth and reference plan are chosen, translate each jitter allocation into:

- **VCO**: phase-noise mask at 100 kHz / 1 MHz / 10 MHz offsets that integrates to the VCO jitter allocation.
- **Reference path**: XO jitter + buffer noise such that in-band contribution meets the allocation.
- **PFD/CP + loop filter**: in-band noise floor + mismatch-driven spurs.
- **Divider + fractional path (ΣΔ/DTC/sampling)**: bound idle tones; enforce spur constraints (initial: **≤ −60 dBc** worst-case fractional spur).

Pain points repeatedly emphasized in modern fractional‑N Wi‑Fi‑class PLLs:

- **Fractional spurs** (DTC nonlinearity, ΣΔ idle tones)
- **DTC gain/linearity drift across PVT**
- **Reference duty-cycle distortion → spurs**
- **Supply/substrate coupling into VCO tank/control node**

### 6) FoM: comparing power efficiency across architectures

Papers use different FoM definitions (point phase-noise FoM vs integrated jitter FoM_J/FoM_T). For consistency:

- We record **FoM exactly as reported** in `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv`.
- We use the FoM discussion paper (P6) to interpret normalization differences.

### 7) Next actions (still no circuit runs)

Use the CSV budget structure to iterate to closure:

- Pick **reference frequency plan** and **loop BW**
- Apply closed-loop transfer functions to each block noise source
- Iterate allocations until **RSS ≤ 80 fs** nominal and **≤ 95 fs** worst-case

This is the “system design sheet” workflow.

***

### Reference entry points (links)

See `docs/pll_wifi7_5ghz_4096qam_paper_survey.csv` for the complete list with all extracted metrics. Key anchors:

- **P2**: Analog fractional‑N sampling PLL (5.5–7.3 GHz, 75 fs @ 10 kHz–10 MHz, −249.7 dB FoM, 18.9 mW): `https://ieeexplore.ieee.org/document/8428844/` — **Directly relevant to 5 GHz WLAN LO**
- **P3**: Reverse‑concavity variable‑slope DTC fractional‑N PLL (57.3 fs, −252.4 dB FoM, −63.4 dBc spurs): `https://re.public.polimi.it/retrieve/62e6a756-abad-4560-bf46-ac8250c4456c/JSSC_RCVS_merged%20%282%29%20%281%29.pdf`
- **P1**: ISSCC 2015 WLAN-class fractional‑N reference design (170 fs, −245.5 dB FoM, 9.5 mW): `https://ieeexplore.ieee.org/iel7/7054075/7062838/07062978.pdf`
- **P6**: FoM benchmarking and normalization methodology: `https://ieeexplore.ieee.org/document/9847207/` — **Essential for understanding FoM definitions**
- **P13**: Kundert's PLL phase noise and jitter prediction methodology: `https://designers-guide.org/analysis/PLLnoise+jitter.pdf` — **Foundational reference for noise modeling**

**Downloaded PDFs** are available in `docs/papers/` for detailed analysis.
