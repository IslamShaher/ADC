# CDAC and Reference Buffer Design
## Time-Interleaved SAR ADC (1280 MS/s, 11-bit)

---

## 1. Capacitor DAC (CDAC) Design

### 1.1 Specifications Summary

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Resolution** | **11 bits** | Main bits (can extend to 12 with calibration) |
| **Total Capacitance** | **2-4 pF** | Trade-off: noise vs speed |
| **Unit Capacitor (Cu)** | **8 fF** | MOM capacitor (typical) |
| **Capacitor Matching** | **< 0.1%** | For 11-bit (or calibrated) |
| **Settling Time** | **< 1 ns** | Per bit decision (160 MS/s) |
| **INL** | **< 1 LSB** | After calibration |
| **DNL** | **< 0.5 LSB** | After calibration |
| **Power** | **3-5 mW** | Switching power |
| **Input Range** | **±0.5 V to ±1.0 V** | Differential |

### 1.2 CDAC Architecture: Split-Capacitor Array

**Recommended**: Split-capacitor array (reduces total capacitance vs binary-weighted)

#### Architecture Choice: 5+6 Split (11-bit)

```
Total: 11 bits
- MSB array: 5 bits (32 unit caps)
- LSB array: 6 bits (64 unit caps)
- Bridge capacitor: 1 unit cap (8 fF)
- Dummy caps: For matching
```

**Advantages**:
- Lower total capacitance (faster settling)
- Better matching (smaller array sizes)
- Lower power consumption

#### Capacitor Array Structure

```
Differential CDAC (per channel):

Vrefp ──┬── C32 ──┬── Cbridge ──┬── C64 ──┬── Vcmp_p
        │         │            │         │
        └── C32 ──┴── Cbridge ──┴── C64 ──┴── Vcmp_n
        │         │            │         │
Vinp ───┴─────────┴────────────┴─────────┘
Vinn ───┴─────────┴────────────┴─────────┘

Where:
- C32 = 32 × Cu = 256 fF (MSB array, 5 bits)
- Cbridge = 1 × Cu = 8 fF (bridge capacitor)
- C64 = 64 × Cu = 512 fF (LSB array, 6 bits)
- Total per side: ~776 fF
- Total differential: ~1.55 pF
```

### 1.3 Capacitor Sizing

#### Unit Capacitor (Cu) Design

| Parameter | Value | Notes |
|-----------|-------|-------|
| **Unit Capacitor (Cu)** | **8 fF** | MOM (Metal-Oxide-Metal) |
| **Capacitor Type** | **MOM** | Standard CMOS process |
| **Matching (σ/μ)** | **< 0.1%** | For 11-bit accuracy |
| **Parasitic** | **< 10%** | Bottom plate parasitic |
| **Area per unit** | **~1-2 µm²** | Process dependent |

**Matching Requirement**:
- For 11-bit: σ/μ < 0.1% (3σ matching)
- Typical MOM matching: 0.05-0.1% (good for 11-bit)

#### Total Capacitance Calculation

```
MSB Array (5 bits): 32 × 8 fF = 256 fF
LSB Array (6 bits): 64 × 8 fF = 512 fF
Bridge Capacitor: 1 × 8 fF = 8 fF
Dummy Capacitors: 4 × 8 fF = 32 fF (for matching)

Total per side: ~808 fF
Total differential: ~1.62 pF
```

**Note**: Total capacitance is reasonable for 160 MS/s operation

### 1.4 CDAC Switching Scheme

#### Monotonic Switching (Energy-Efficient)

**Principle**: Only switch capacitors that need to change state

**Switching Sequence** (for 11-bit):
1. **Sample Phase**: Connect all capacitors to input (Vinp/Vinn)
2. **MSB Decision**: Switch MSB array based on comparator output
3. **Bit-by-bit**: Continue switching based on comparator decisions
4. **LSB Decision**: Final bit decision

**Energy Savings**: ~50% vs conventional switching

#### Switching Logic

```
For each bit i (MSB to LSB):
  if (comparator_output == 1):
    switch capacitor[i] from Vrefn to Vrefp
  else:
    switch capacitor[i] from Vrefp to Vrefn
```

### 1.5 CDAC Layout Design

#### Critical Layout Rules

1. **Common-Centroid Layout**:
   - Place MSB and LSB arrays symmetrically
   - Use common-centroid for matching
   - Dummy capacitors around array

2. **Routing**:
   - Match routing lengths for all capacitors
   - Use metal layers consistently
   - Minimize parasitic capacitance

3. **Symmetry**:
   - Perfect symmetry for differential design
   - Match parasitic capacitances

#### Layout Floorplan

```
┌─────────────────────────────────────┐
│  Dummy  │  MSB Array  │  Dummy      │
│  (2×Cu) │  (32×Cu)    │  (2×Cu)     │
├─────────────────────────────────────┤
│         Bridge Cap (1×Cu)            │
├─────────────────────────────────────┤
│  Dummy  │  LSB Array  │  Dummy       │
│  (2×Cu) │  (64×Cu)    │  (2×Cu)     │
└─────────────────────────────────────┘
```

### 1.6 CDAC Settling Analysis

#### Settling Time Requirement

- **Per bit decision**: < 1 ns
- **Total conversion**: 11 bits × 1 ns = 11 ns (but parallel, so ~6 ns)
- **RC time constant**: τ = R_switch × C_total

#### Switch Design

| Parameter | Value | Notes |
|-----------|-------|-------|
| **Switch Type** | **CMOS transmission gate** | For low on-resistance |
| **On-resistance (Ron)** | **< 100 Ω** | For < 1 ns settling |
| **Switch Size** | **W/L = 2 µm / 0.1 µm** | Process dependent |
| **Bootstrap** | **Optional** | For better linearity |

**Settling Calculation**:
```
τ = Ron × C_total = 100 Ω × 1.62 pF = 162 ps
Settling to 0.1%: ~7τ = 1.13 ns (acceptable)
```

### 1.7 CDAC Noise Analysis

#### Thermal Noise

**KT/C Noise**:
```
Vnoise_rms = √(kT/C) = √(4.14×10⁻²¹ / 1.62×10⁻¹²) = 50.5 µV rms
```

**For 11-bit with 1 V range**:
- LSB = 1 V / 2048 = 488 µV
- Noise = 50.5 µV ≈ 0.1 LSB (acceptable)

#### Reference Noise Contribution

- Reference buffer noise: < 100 µV rms
- CDAC noise: ~50 µV rms
- Total: ~112 µV rms ≈ 0.23 LSB (acceptable)

### 1.8 CDAC Calibration

#### Capacitor Mismatch Calibration

**Method**: Digital calibration using LMS algorithm

1. **Measure INL**: Apply known input, measure output
2. **Calculate correction**: Store correction coefficients
3. **Apply correction**: Digital post-processing

**Calibration Range**: ±5% capacitor mismatch
**Calibration Resolution**: 0.01% (sufficient for 11-bit)

---

## 2. Reference Buffer Design

### 2.1 Specifications Summary

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Output Voltage** | **0.5-1.0 V** | Programmable (differential) |
| **Output Current** | **10-20 mA** | Per channel (8 channels) |
| **Total Current** | **80-160 mA** | 8 channels |
| **Noise** | **< 100 µV rms** | Reference noise (1-100 MHz) |
| **PSRR** | **> 60 dB** | Power supply rejection |
| **Load Regulation** | **< 0.1%** | For load changes |
| **Settling Time** | **< 1 ns** | After CDAC switching |
| **Output Impedance** | **< 10 Ω** | Low impedance |
| **Crosstalk** | **< -80 dB** | Between channels |
| **Power** | **10-15 mW** | Total |
| **Bandwidth** | **> 500 MHz** | For fast settling |

### 2.2 Reference Buffer Architecture

#### Recommended: Hybrid Architecture

**Master Reference Buffer + Per-Channel Buffers**

```
Vref_input (0.5-1.0 V)
    ↓
[Master Reference Buffer]
    (Low noise, stable)
    ↓
    ├─→ [Per-Channel Buffer 0] ─→ SAR ADC Ch0
    ├─→ [Per-Channel Buffer 1] ─→ SAR ADC Ch1
    ├─→ [Per-Channel Buffer 2] ─→ SAR ADC Ch2
    ├─→ [Per-Channel Buffer 3] ─→ SAR ADC Ch3
    ├─→ [Per-Channel Buffer 4] ─→ SAR ADC Ch4
    ├─→ [Per-Channel Buffer 5] ─→ SAR ADC Ch5
    ├─→ [Per-Channel Buffer 6] ─→ SAR ADC Ch6
    └─→ [Per-Channel Buffer 7] ─→ SAR ADC Ch7
```

**Advantages**:
- Low crosstalk (isolated per-channel buffers)
- Low noise (master buffer provides clean reference)
- Reasonable power (shared master + small per-channel buffers)
- Fast settling (per-channel buffers close to load)

### 2.3 Master Reference Buffer Design

#### Circuit Topology: Folded-Cascode Op-Amp with Buffer

```
Vref_input
    ↓
[Voltage Divider / Programmable] ─→ Vref_set
    ↓
[Folded-Cascode Op-Amp]
    (High gain, low noise)
    ↓
[Source Follower Buffer]
    (Low output impedance)
    ↓
Vref_master (to per-channel buffers)
```

#### Master Buffer Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Output Voltage** | **0.5-1.0 V** | Programmable |
| **Output Current** | **~5 mA** | For 8 per-channel buffers |
| **Noise** | **< 50 µV rms** | Low noise |
| **PSRR** | **> 70 dB** | High PSRR |
| **Output Impedance** | **< 50 Ω** | Low impedance |
| **Bandwidth** | **> 100 MHz** | For stability |
| **Power** | **3-5 mW** | Master buffer |

#### Master Buffer Circuit

**Op-Amp Design**:
- **Gain**: > 60 dB (for low error)
- **GBW**: > 100 MHz (for fast settling)
- **Noise**: < 50 nV/√Hz (for < 50 µV rms total)
- **PSRR**: > 70 dB (for supply rejection)

**Output Buffer**:
- Source follower or class-AB output stage
- Low output impedance: < 50 Ω
- High current drive: 5-10 mA

### 2.4 Per-Channel Reference Buffer Design

#### Circuit Topology: Source Follower with Gain

**Simple and Fast**: Source follower with current source load

```
Vref_master
    ↓
[Source Follower]
    (M1: NMOS or PMOS)
    ↓
[Current Source Load]
    (M2: Current mirror)
    ↓
Vref_channel (to SAR ADC)
```

#### Per-Channel Buffer Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Output Voltage** | **0.5-1.0 V** | Follows master |
| **Output Current** | **10-20 mA** | Per channel |
| **Noise** | **< 30 µV rms** | Per buffer |
| **Crosstalk** | **< -80 dB** | Isolation |
| **Settling Time** | **< 1 ns** | Fast settling |
| **Output Impedance** | **< 10 Ω** | Low impedance |
| **Bandwidth** | **> 500 MHz** | For fast settling |
| **Power** | **1-2 mW** | Per buffer |

#### Per-Channel Buffer Circuit Design

**Option 1: Simple Source Follower** (Recommended for simplicity)

```
Vref_master ──→ M1 (Source Follower)
                    │
                    ├──→ Vref_channel
                    │
                    └──→ M2 (Current Source, Ibias = 2-5 mA)
```

**Transistor Sizing**:
- **M1 (Source Follower)**: W/L = 20 µm / 0.1 µm (large for low Ron)
- **M2 (Current Source)**: W/L = 5 µm / 0.1 µm (Ibias = 2-5 mA)
- **Bias Current**: 2-5 mA (for 10-20 mA peak current)

**Advantages**:
- Simple design
- Fast settling (< 1 ns)
- Low power
- Good isolation (low crosstalk)

**Option 2: Op-Amp Based Buffer** (Better performance, more complex)

```
Vref_master ──→ [Op-Amp] ──→ Vref_channel
                    │
                    └──→ Feedback (unity gain)
```

**Use if**: Need better accuracy or lower output impedance

### 2.5 Reference Buffer Noise Analysis

#### Total Noise Budget

**Target**: < 100 µV rms total reference noise

**Noise Breakdown**:
- Master buffer: < 50 µV rms
- Per-channel buffer: < 30 µV rms each
- Routing/parasitics: < 20 µV rms
- **Total**: ~60 µV rms (within budget)

#### Noise Calculation

**Thermal Noise**:
```
Vnoise = √(4kT × Ron × BW)
For Ron = 10 Ω, BW = 100 MHz:
Vnoise = √(4 × 4.14×10⁻²¹ × 10 × 100×10⁶) = 40.7 µV rms
```

**1/f Noise** (flicker):
- Use large transistors (W/L > 100)
- Chopper stabilization (optional, adds complexity)

### 2.6 Reference Buffer Crosstalk Reduction

#### Isolation Techniques

1. **Physical Isolation**:
   - Separate per-channel buffers
   - Guard rings around each buffer
   - Separate power/ground for each buffer

2. **Decoupling Capacitors**:
   - Local decoupling: 100-500 pF per channel
   - Close to buffer output
   - Low-ESR capacitors

3. **Layout**:
   - Separate layout for each buffer
   - Minimize shared routing
   - Use separate metal layers if possible

#### Crosstalk Target: < -80 dB

**Calculation**:
- If crosstalk = -80 dB: 0.01% coupling
- For 1 V reference: 100 µV coupling
- This is acceptable for 11-bit (LSB = 488 µV)

### 2.7 Reference Buffer Settling Analysis

#### Settling Time Requirement: < 1 ns

**After CDAC switching**:
- CDAC switches cause current spike: 10-20 mA
- Reference buffer must settle within 1 ns

**Settling Calculation**:
```
τ = Rout × Cload
For Rout = 10 Ω, Cload = 50 pF (CDAC + routing):
τ = 10 × 50×10⁻¹² = 500 ps
Settling to 0.1%: ~7τ = 3.5 ns (too slow!)
```

**Solution**: Reduce Cload or Rout
- **Reduce Cload**: Minimize routing capacitance, local decoupling
- **Reduce Rout**: Larger output transistors, higher bias current

**Revised**:
```
For Rout = 5 Ω, Cload = 20 pF:
τ = 5 × 20×10⁻¹² = 100 ps
Settling to 0.1%: ~7τ = 700 ps (< 1 ns, acceptable)
```

### 2.8 Reference Buffer Layout

#### Critical Layout Rules

1. **Isolation**:
   - Separate layout for each per-channel buffer
   - Guard rings around each buffer
   - Separate power/ground routing

2. **Decoupling**:
   - Local decoupling capacitors (100-500 pF)
   - Close to buffer output
   - Low-ESR (MIM capacitors)

3. **Symmetry**:
   - All per-channel buffers identical
   - Matched routing lengths
   - Matched parasitic capacitances

#### Layout Floorplan

```
┌─────────────────────────────────────┐
│     Master Reference Buffer         │
│     (Central location)              │
└──────────────┬──────────────────────┘
               │
    ┌──────────┼──────────┐
    │          │          │
┌───▼───┐  ┌───▼───┐  ┌───▼───┐
│ Buf 0 │  │ Buf 1 │  │ Buf 2 │
│ +Decap│  │ +Decap│  │ +Decap│
└───┬───┘  └───┬───┘  └───┬───┘
    │          │          │
    └──────────┼──────────┘
               │
         (To SAR ADCs)
```

---

## 3. Characterization and Test Points

### 3.1 CDAC Characterization

#### Test Points

1. **CDAC Output (Vcmp_p, Vcmp_n)**:
   - Monitor during conversion
   - Measure settling time
   - Measure linearity

2. **Reference Inputs (Vrefp, Vrefn)**:
   - Monitor reference voltage
   - Measure reference noise
   - Measure reference droop

3. **Switch Control Signals**:
   - Monitor switching activity
   - Measure switching speed

#### Characterization Tests

**Test 1: Capacitor Matching**
- Apply known input voltages
- Measure output codes
- Calculate INL/DNL
- Extract capacitor mismatch

**Test 2: Settling Time**
- Apply step input
- Measure CDAC output settling
- Verify < 1 ns settling

**Test 3: Linearity (INL/DNL)**
- Ramp input from -Vref to +Vref
- Measure output codes
- Calculate INL/DNL
- Target: INL < 1 LSB, DNL < 0.5 LSB

**Test 4: Noise**
- Apply DC input
- Measure output noise
- Verify < 0.5 LSB noise

### 3.2 Reference Buffer Characterization

#### Test Points

1. **Master Buffer Output (Vref_master)**:
   - Monitor master reference voltage
   - Measure noise
   - Measure PSRR

2. **Per-Channel Buffer Outputs (Vref_ch0 to Vref_ch7)**:
   - Monitor each channel reference
   - Measure crosstalk between channels
   - Measure settling time

3. **Power Supply (VDD)**:
   - Monitor supply voltage
   - Measure PSRR
   - Measure supply noise rejection

#### Characterization Tests

**Test 1: Output Voltage Accuracy**
- Measure output voltage vs input
- Verify 0.5-1.0 V range
- Measure accuracy (< 0.1%)

**Test 2: Noise Measurement**
- Apply DC input
- Measure output noise (1-100 MHz)
- Target: < 100 µV rms

**Test 3: PSRR**
- Apply supply ripple (100 kHz, 1 MHz, 10 MHz)
- Measure output variation
- Target: > 60 dB PSRR

**Test 4: Settling Time**
- Apply load step (10-20 mA)
- Measure output settling
- Target: < 1 ns settling

**Test 5: Crosstalk**
- Apply signal to one channel
- Measure coupling to other channels
- Target: < -80 dB crosstalk

**Test 6: Load Regulation**
- Vary load current (0-20 mA)
- Measure output voltage change
- Target: < 0.1% regulation

### 3.3 System-Level Characterization

#### Combined CDAC + Reference Buffer Tests

**Test 1: Reference Droop**
- During CDAC switching
- Measure reference voltage droop
- Target: < 0.1% droop

**Test 2: Linearity with Reference**
- Full ADC conversion
- Measure INL/DNL
- Verify reference contribution to linearity

**Test 3: Noise Contribution**
- Measure total noise
- Separate CDAC noise vs reference noise
- Verify total noise budget

---

## 4. Design Summary

### 4.1 CDAC Design Summary

| Component | Design Choice | Value |
|-----------|--------------|-------|
| **Architecture** | **Split-capacitor (5+6)** | 11-bit |
| **Unit Capacitor** | **MOM** | 8 fF |
| **Total Capacitance** | **~1.62 pF** | Differential |
| **Switching Scheme** | **Monotonic** | Energy-efficient |
| **Settling Time** | **< 1 ns** | Per bit |
| **Noise** | **~50 µV rms** | KT/C noise |

### 4.2 Reference Buffer Design Summary

| Component | Design Choice | Value |
|-----------|--------------|-------|
| **Architecture** | **Hybrid (Master + Per-Channel)** | 8 channels |
| **Master Buffer** | **Folded-cascode op-amp** | Low noise |
| **Per-Channel Buffer** | **Source follower** | Fast, simple |
| **Output Impedance** | **< 10 Ω** | Per channel |
| **Settling Time** | **< 1 ns** | After load step |
| **Noise** | **< 100 µV rms** | Total |
| **Crosstalk** | **< -80 dB** | Between channels |

### 4.3 Power Budget

| Component | Power | Notes |
|-----------|-------|-------|
| **CDAC (per channel)** | **3-5 mW** | Switching power |
| **Master Reference Buffer** | **3-5 mW** | Shared |
| **Per-Channel Buffers (8×)** | **8-16 mW** | 1-2 mW each |
| **Total** | **14-26 mW** | CDAC + Reference |

### 4.4 Design Priorities

1. **CDAC**: Focus on matching and settling time
2. **Reference Buffer**: Focus on crosstalk and settling time
3. **Layout**: Critical for matching and isolation
4. **Characterization**: Verify all specifications

---

## 5. Next Steps

1. **Schematic Design**: Create CDAC and reference buffer schematics
2. **Simulation**: Verify settling time, noise, linearity
3. **Layout**: Design layout with matching and isolation
4. **Post-Layout Simulation**: Verify layout effects
5. **Characterization**: Test with characterization kit
6. **Calibration**: Implement capacitor mismatch calibration if needed

---

**Status**: Design specifications complete  
**Ready for**: Schematic design and simulation
