# Unity-Gain Buffer Circuit Explanation

## Circuit from Paper: "A New Low-Voltage CMOS Unity-Gain Buffer"

### Circuit Topology (Figure 2c)

The circuit combines two building blocks:

1. **Common Drain Amplifier (Figure 2a)**: M1 - sinks current from load
2. **Flipped Voltage Follower (Figure 2b)**: M2, M3 - sources current to load

### Device Connections

```
VIN ──→ [Gate] M1 (NMOS) [Source] ──→ VOUT
              [Drain] ──→ VDD
              [Bulk] ──→ VSS

VDD ──→ [Source] M2 (PMOS) [Drain] ──→ node Y ──→ [Drain] Mb (NMOS) [Source] ──→ VSS
              [Gate] ──→ VOUT
              [Bulk] ──→ VDD

VDD ──→ [Source] M3 (PMOS) [Drain] ──→ VOUT
              [Gate] ──→ VOUT (same as M2 gate)
              [Bulk] ──→ VDD

VDD ──→ IBIAS_REF ──→ [Drain] MB_REF (NMOS, diode-connected) [Source] ──→ VSS
              [Gate] ──→ vbias_n ──→ [Gate] Mb
```

### Operating Principle

**Quiescent Conditions:**
- All transistors in saturation
- Current through M2 = Ib (set by Mb)
- Current through M1 ≈ Ib (mirrors M2 approximately)
- Total quiescent current ≈ 2Ib = 40μA
- VOUT ≈ VIN + VSG (small offset due to source follower)

**When VIN Increases (VIN > VOUT):**
- VSG_M2 decreases (VOUT tries to follow VIN)
- M2 remains in saturation (biased by fixed current Ib)
- VSD_M2 increases
- Large current flows through M3 (mirrors M2)
- Excess current (I_M3 - Ib) is delivered to load
- Output resistance ≈ 1/(gm2·gm3·ro2) (very low due to FVF feedback)

**When VIN Decreases (VIN < VOUT):**
- M2 tends to ohmic region
- M2 current fixed at Ib → VSD_M2 decreases
- M3 goes to cut-off (no sourcing)
- M1 (drain at VDD) remains in saturation
- M1 sinks large current from load
- Output resistance ≈ 1/gm1

### Key Features

1. **Class-AB Operation**: 
   - Can source/sink currents >> quiescent current (Ib)
   - Quiescent: 2Ib = 40μA
   - Peak current: >> 40μA (one order of magnitude higher)

2. **Low Voltage Operation**:
   - VDD_min = max{VSG + VSD + VS, VSG + VDS + V}
   - Can work with VDD as low as 1.2V (for 0.5μm technology)

3. **Low Output Resistance**:
   - When sourcing: Rout ≈ 1/(gm2·gm3·ro2) (very low!)
   - When sinking: Rout ≈ 1/gm1

4. **Good Linearity**:
   - Better than traditional class-AB buffers (Figure 1)
   - No translinear loop issues

5. **Robust to Mismatch**:
   - No differential input stage
   - No matched transistor pairs
   - Output mainly depends on M2

### Design Parameters (from Paper)

- **Technology**: 0.5μm CMOS standard
- **Supply Voltage**: VDD = 1.5V (minimum ≈ 1.2V)
- **nMOS W/L**: 15/0.6 μm
- **pMOS W/L**: 45/0.6 μm  
- **Bias Current**: Ib = 20 μA
- **Load Capacitance**: 18pF (including pads and probes)

### Expected Performance

- **DC Gain**: ≈ 0.95-0.98 (close to unity, small offset)
- **Bandwidth**: > 10 MHz (depends on load)
- **Slew Rate**: High (class-AB, measured 7 V/μs in paper)
- **Output Swing**: Limited but better than traditional buffers
- **Quiescent Power**: 2Ib × VDD = 40μA × 1.5V = 60μW
- **THD**: < -40 dB (from paper measurements)

### Netlist Implementation Notes

The netlist `unity_gain_buffer_fvf.cir` implements:
- **M1**: NMOS common drain (voltage follower)
- **M2**: PMOS in FVF cell (biased by Mb)
- **M3**: PMOS in FVF cell (mirrors M2, sources to load)
- **Mb**: NMOS current source (sets Ib = 20μA)
- **MB_REF**: Diode-connected NMOS (bias generation)
- **IBIAS_REF**: Ideal current source (20μA)

### Differences from Current Reference Buffer

The current reference buffer uses:
- Simple NMOS source follower + PMOS current source
- Fixed biasing (not class-AB)
- Limited current drive capability

The FVF buffer offers:
- Class-AB operation (high current drive)
- Lower output resistance
- Better for driving large capacitive loads
- More complex but better performance
