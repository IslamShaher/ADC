# Loop Filter and Charge Pump Design Document
## 5 GHz WLAN PLL for 4096-QAM / 802.11be

**Version**: 1.0  
**Date**: 2026-03-13  
**Context**: ADC System for 4096-QAM WLAN; Charge Pump + Loop Filter + **Varactor (KVCO)** in the control path

---

## 1. Scope

This document specifies the **charge pump (CP)** and **passive loop filter (LF)** design for the Type-II CP fractional-N PLL (Baseline B). The **loop filter output drives the varactor** of the VCO, so **KVCO is a direct design input** to the loop parameters.

### 1.1 Block Diagram (Conceptual)

```
PFD ──► Charge Pump ──► Loop Filter ──► Vtune ──► Varactor (VCO) ──► f_out
         (Icp)         (R1, C1, C2)                ↑
                                                    │ KVCO [MHz/V]
                                                    │ f_out = f0 + KVCO·ΔVtune
```

The varactor converts `Vtune` to frequency deviation. The loop gain depends on **Icp × KVCO / N**.

---

## 2. System Requirements (from PLL Budget)

| Parameter | Nominal | Worst-Case | Notes |
|-----------|---------|------------|-------|
| **Output frequency** | 5.0–5.9 GHz | — | WLAN 5 GHz band |
| **Reference** | 40 MHz | — | Crystal-derived |
| **Loop type** | Type-II | — | 3rd–4th order |
| **Loop bandwidth** | 0.5–3 MHz (nom ~1.5 MHz) | — | Programmable |
| **Phase margin** | ≥ 55° | ≥ 45° | Stability |
| **PFD/CP/LF jitter budget** | 25 fs rms | 30 fs rms | In-band contribution |
| **Total LO jitter** | ≤ 80 fs rms | ≤ 95 fs rms | Integrated 1 kHz–20 MHz |

Source: `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`, `docs/ARCHITECTURE_AND_SPECS_SUMMARY.md`

---

## 3. Varactor and KVCO Impact on Loop Design

### 3.1 Role of the Varactor

The **varactor** (voltage-controlled capacitor) is placed **after** the loop filter and tunes the LC-tank of the VCO. Its gain is embedded in **KVCO**:

$$K_{VCO} = \frac{\partial f_{out}}{\partial V_{tune}} \quad [\text{MHz/V}]$$

Typical range for this design: **KVCO = 50–150 MHz/V** (from `docs/VCO_ARCHITECTURE_AND_SPECS.md`).

### 3.2 Loop Gain Dependence on KVCO

For a Type-II PLL, the **forward-path gain** from phase error to VCO frequency is:

$$K = \frac{I_{cp} \cdot K_{VCO}}{2\pi N}$$

Where:
- **Icp** = charge pump current (single-ended, A)
- **KVCO** = VCO gain (rad/s per V), i.e. \(2\pi \times K_{VCO,\text{MHz/V}}\)
- **N** = total divider ratio (~125 for 5 GHz / 40 MHz)

Implications:
1. **Higher KVCO** → higher loop gain → higher loop bandwidth for same CP current.
2. **Lower KVCO** → lower gain → need higher Icp or smaller N to achieve target BW.
3. **KVCO nonlinearity** → gain variation vs tuning voltage → PM/BW variation.
4. **Varactor Q** affects VCO phase noise, not directly the loop filter, but LF output impedance and noise couple into the varactor node.

### 3.3 Design Margin for KVCO Variation

- Assume **KVCO = 80 MHz/V** as a nominal design point (mid-range).
- Sweep **KVCO = 50, 80, 150 MHz/V** in behavioral loop simulations.
- Target: **Phase margin ≥ 45°** and **BW within 0.5–3 MHz** across this range.
- Ensure LF component values are chosen so that **peak PM** occurs at nominal KVCO and BW.

### 3.4 Varactor Voltage Range

The loop filter must output a **Vtune** range that covers the required frequency range (5.0–5.9 GHz). With KVCO ≈ 80 MHz/V:

- Δf ≈ 900 MHz → ΔVtune ≈ 900 / 80 ≈ **11.25 V** (if perfectly linear).

In practice:
- KVCO is nonlinear; use center-tuned Vtune and margin.
- Typical Vtune range: 0.3–1.2 V (or per PDK varactor specs).
- The LF DC gain (integrator) sets the lock point; ensure Vtune stays within valid varactor range.

---

## 4. Loop Filter Topology

### 4.1 Third-Order Passive Loop Filter

Standard passive 3rd-order (Type-II) topology:

```
        R1
  in ──┬────/\/\/\────┬─── out (Vtune)
       │              │
       C1             C2
       │              │
      GND            GND
```

Transfer function ( impedance Z(s) = Vtune / Icp ):

$$Z(s) = \frac{1 + s R_1 C_1}{s (C_1 + C_2)(1 + s R_1 \frac{C_1 C_2}{C_1+C_2})}$$

Pole-zero structure:
- **Zero**: ωz = 1/(R1 C1)
- **Dominant pole**: ωp1 = 0 (integrator)
- **Secondary pole**: ωp2 = (C1+C2)/(R1 C1 C2)

### 4.2 Fourth-Order Extension (optional)

For better reference spur attenuation, add R2–C3 in series to ground from the C2 node. This adds another pole and reduces ripple at fref.

### 4.3 Design Parameters (Symbolic)

| Parameter | Symbol | Role |
|-----------|--------|------|
| Zero resistor | R1 | Sets zero location; affects PM |
| Integrator cap | C1 | Dominant pole; sets ωz with R1 |
| Second cap | C2 | Secondary pole; reference spur filtering |
| (4th order) | R2, C3 | Extra pole for spur attenuation |

---

## 5. Design Equations

### 5.1 Loop Natural Frequency and Damping

For a Type-II 2nd-order approximation (dominant poles):

$$\omega_n = \sqrt{\frac{I_{cp} K_{VCO}}{2\pi N C_1}}$$

$$\zeta = \frac{R_1 C_1 \omega_n}{2}$$

(Simplified; exact expressions depend on C2/C1 ratio.)

### 5.2 Loop Bandwidth (Approximate)

$$\omega_{3dB} \approx \omega_n \sqrt{1 + 2\zeta^2 + \sqrt{(1+2\zeta^2)^2 + 1}}$$

For typical ζ ≈ 0.7–1.0: **ω3dB ≈ 1.5–2.5 × ωn**.

### 5.3 Phase Margin

Phase margin is set primarily by ωz/ωc (zero vs crossover). Design for **PM ≈ 55–60°** at nominal KVCO.

### 5.4 Design Procedure

1. **Select nominal KVCO** (e.g. 80 MHz/V) and **Icp** (e.g. 50–200 µA).
2. **Compute K** = Icp × KVCO / (2π N).
3. **Choose ωc** (crossover) ≈ 2π × 1.5 MHz.
4. **Choose ζ** ≈ 0.7–1.0 for good PM.
5. **Solve for C1, R1** from ωn and ζ.
6. **Choose C2** such that ωp2 ≈ 3–5 × ωc (adequate spur filtering).
7. **Sweep KVCO** (50, 80, 150 MHz/V) and verify PM ≥ 45°, BW in 0.5–3 MHz.

---

### 5.5 Design Example (Numerical)

**Inputs**: Icp = 100 µA, KVCO = 80 MHz/V, N = 125, fref = 40 MHz, target loop BW ≈ 1.5 MHz, ζ = 0.7.

**Step 1 – Loop gain**  
K = Icp × KVCO / (2π N) = 100e-6 × 80e6 / (2π × 125) ≈ **10.2 Hz/rad** (phase-to-frequency gain).

**Step 2 – Natural frequency**  
For ωc ≈ 2π × 1.5 MHz and ω3dB ≈ 2ωn (ζ ≈ 0.7):  
ωn ≈ ωc / 2 ≈ **4.71 Mrad/s** (≈ 750 kHz).

**Step 3 – C1**  
From ωn² = Icp × KVCO / (2π N C1):  
C1 = Icp × KVCO / (2π N ωn²) ≈ **18 pF**.  
*Use **C1 = 20 pF** for margin and process.*

**Step 4 – R1**  
From ζ = R1 C1 ωn / 2:  
R1 = 2ζ / (C1 ωn) ≈ **14.9 kΩ**.  
*Use **R1 = 15 kΩ** (or 16 kΩ for slightly higher PM).*

**Step 5 – C2 (secondary pole)**  
Choose C2 so ωp2 ≈ 3–5 × ωc. With ωp2 = 1/(R1 × C1||C2):  
C1||C2 = 1/(R1 ωp2). For ωp2 ≈ 4 × ωc ≈ 37.7 Mrad/s: C1||C2 ≈ 1.77 pF → C2 ≈ **2 pF**.

**Final component values**:

| Parameter | Value | Notes |
|-----------|-------|-------|
| **C1** | 20 pF | Integrator cap; MIM/MOM preferred |
| **R1** | 16 kΩ | Zero resistor; thermal noise budget |
| **C2** | 2 pF | Secondary pole; reference spur filtering |

**Verification**:
- ωz = 1/(R1 C1) ≈ 3.13 Mrad/s (≈ 500 kHz)
- ωp2 ≈ (C1+C2)/(R1 C1 C2) ≈ 34 Mrad/s (≈ 5.4 MHz) > ωc
- Phase margin ≈ 55–60° at nominal KVCO (validate in behavioral sim)

---

## 6. Charge Pump Specifications

### 6.1 Current Matching

- **UP vs DN current mismatch** causes reference spurs and in-band noise.
- Target: **|Iup − Idn| / Icp < 1%** (tighter for spur-critical designs).
- Test: DC current balance, transient charge balance over reference period.

### 6.2 Dead Zone

- **Dead zone** (PFD blind region) increases in-band noise and reference spurs.
- Target: **Dead zone < 50 ps** equivalent phase.
- Test: Phase-detector gain vs small phase error.

### 6.3 Output Impedance

- High output impedance at low frequencies reduces integrator leak.
- Target: **Rout > 1 MΩ** at DC (depending on topology).

### 6.4 Noise

- CP noise (thermal, flicker) directly adds to in-band PLL phase noise.
- Budget: CP+LF must contribute **≤ 25 fs rms** (nominal) to total LO jitter.
- Test: Output current/voltage noise PSD; translate to phase noise at PLL output.

---

## 7. Loop Filter Component Specifications

### 7.1 Resistor R1

- **Value**: Typically 5–50 kΩ (depends on C1, ωz).
- **Noise**: Thermal noise of R1 contributes to in-band phase noise. \(v_n^2 = 4kTR_1\).
- **Trade-off**: Larger R1 → larger zero phase boost but more thermal noise.

### 7.2 Capacitors C1, C2

- **C1**: Dominant (typically 5–50 pF).
- **C2**: 0.1–0.3 × C1 for good pole-zero separation.
- **Process**: Use MIM or MOM caps for low voltage coefficient; avoid MOS caps in the critical path.

---

## 8. Noise Budget Allocation (PFD/CP/LF)

From `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv`:
- **PFD/CP/Loop Filter**: 25 fs rms (nominal), 30 fs rms (worst-case), in-band.

Contributors:
1. **PFD**: Phase detector noise, dead zone, reset delay mismatch.
2. **Charge pump**: Current noise, mismatch, charge injection.
3. **Loop filter**: Resistor R1 thermal noise.

Design target: RSS of these contributions ≤ 25 fs rms at 5 GHz (1 kHz–20 MHz integration).

---

## 9. Design Checklist

- [ ] Nominal KVCO selected (e.g. 80 MHz/V); margin for 50–150 MHz/V.
- [ ] Icp chosen; K = Icp·KVCO/(2π N) computed.
- [ ] ωc ≈ 2π×1.5 MHz; ζ ≈ 0.7–1.0.
- [ ] C1, R1, C2 solved; ωz, ωp2 verified.
- [ ] Behavioral PLL sim: PM ≥ 55° at nominal; ≥ 45° at KVCO corners.
- [ ] CP: current match < 1%; dead zone < 50 ps.
- [ ] LF: R1 noise budgeted; C1/C2 use low-Vcoefficient caps.
- [ ] Varactor Vtune range compatible with LF output swing.

---

## 10. References

| Document | Content |
|----------|---------|
| `docs/pll_wifi7_5ghz_4096qam_design_sheet.md` | One-page PLL design sheet |
| `docs/pll_wifi7_5ghz_4096qam_noise_budget.csv` | Jitter budget per block |
| `docs/ARCHITECTURE_AND_SPECS_SUMMARY.md` | PFD/CP/LF specs |
| `docs/VCO_ARCHITECTURE_AND_SPECS.md` | KVCO, varactor, phase noise targets |
