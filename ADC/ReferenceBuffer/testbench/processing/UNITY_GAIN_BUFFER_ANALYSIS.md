# Unity-Gain Buffer Circuit Analysis

## Circuit from Paper: "A New Low-Voltage CMOS Unity-Gain Buffer"

### Circuit Topology

The circuit combines:
1. **Common Drain Amplifier (M1)**: NMOS voltage follower - sinks current from load
2. **Flipped Voltage Follower (M2, M3)**: PMOS pair - sources current to load
3. **Bias Circuit (Mb, MB_REF)**: NMOS current source for FVF

### Circuit Connections

```
VDD (1.5V)
  |
  ├──→ [Source] M2 (PMOS) [Drain] ──→ node Y ──→ [Drain] Mb (NMOS) [Source] ──→ VSS
  |         |                                    |
  |      [Gate] ──→ VOUT                        |
  |                                              |
  ├──→ [Source] M3 (PMOS) [Drain] ─────────────┘
  |         |
  |      [Gate] ──→ VOUT
  |
  └──→ [Drain] M1 (NMOS) [Source] ──→ VOUT
              |
           [Gate] ──→ VIN
              |
           [Bulk] ──→ VSS
```

### Device Functions

1. **M1 (NMOS)**: 
   - Common drain amplifier
   - Sinks current when VIN decreases
   - Output resistance ≈ 1/gm1

2. **M2 (PMOS)**:
   - Part of FVF cell
   - Biased by current source Mb (Ib = 20μA)
   - When VIN increases, VSG_M2 decreases, VSD_M2 increases
   - Forces large current through M3

3. **M3 (PMOS)**:
   - Mirrors current from M2
   - Sources current to load when VIN increases
   - Shares gate and source with M2

4. **Mb (NMOS)**:
   - Current source for FVF cell
   - Sets bias current Ib = 20μA

### Operating Principle

**Quiescent Conditions:**
- All transistors in saturation
- Current through M2 = Ib
- Current through M1 ≈ Ib (mirrors M2)
- Total quiescent current = 2Ib = 40μA
- VOUT = VIN + VSG (small offset)

**When VIN Increases:**
- VSG_M2 decreases
- M2 remains in saturation (biased by Ib)
- VSD_M2 increases
- Large current flows through M3 → delivered to load
- Output resistance ≈ 1/(gm2·gm3·ro2) (very low!)

**When VIN Decreases:**
- M2 tends to ohmic region
- M2 current fixed at Ib → VSD_M2 decreases
- M3 goes to cut-off
- M1 (drain at VDD) remains in saturation
- M1 sinks large current from load
- Output resistance ≈ 1/gm1

### Design Parameters (from Paper)

- **Technology**: 0.5μm CMOS
- **Supply Voltage**: VDD = 1.5V (minimum ≈ 1.2V)
- **nMOS W/L**: 15/0.6 μm
- **pMOS W/L**: 45/0.6 μm
- **Bias Current**: Ib = 20 μA
- **Load Capacitance**: 18pF (including pads and probes)

### Key Features

1. **Class-AB Operation**: Can source/sink currents >> quiescent current
2. **Low Voltage**: Works with VDD as low as 1.2V
3. **Low Output Resistance**: Very low Rout due to FVF feedback
4. **Good Linearity**: Better than traditional class-AB buffers
5. **Robust to Mismatch**: No differential input, no matched pairs

### Expected Performance

- **DC Gain**: ≈ 0.95-0.98 (close to unity)
- **Bandwidth**: > 10 MHz (depends on load)
- **Slew Rate**: High (class-AB operation)
- **Output Swing**: Limited but better than traditional buffers at low voltage
- **Quiescent Power**: 2Ib × VDD = 40μA × 1.5V = 60μW

### Netlist Implementation

The netlist `unity_gain_buffer_fvf.cir` implements:
- M1: NMOS common drain
- M2, M3: PMOS FVF pair
- Mb: NMOS current source
- MB_REF: Diode-connected NMOS for bias generation
- IBIAS_REF: Ideal current source (20μA)

### Testbench

`tb_unity_gain_buffer_fvf.scs` includes:
- DC sweep: Transfer characteristic
- AC analysis: Frequency response
- Transient analysis: Step response
- Device parameter extraction
