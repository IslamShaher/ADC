# Flipped Voltage Follower (FVF) Circuit Explanation

## Circuit from Paper: Figure 2b

### Circuit Topology

The Flipped Voltage Follower (FVF) is a key building block for low-voltage, low-power circuits.

### Device Connections

```
VDD ──→ [Source] M3 (PMOS) [Drain] ──→ VOUT
              |                    |
           [Gate] ────────────────┘ (diode-connected)
              |
           [Bulk] ──→ VDD

VOUT ──→ [Drain] M2 (NMOS) [Source] ──→ node Y ──→ IBIAS ──→ VSS
              |
           [Gate] ──→ VIN
              |
           [Bulk] ──→ VSS
```

### Key Features

1. **M3 (PMOS) is Diode-Connected**:
   - Source = VDD
   - Gate = Drain = VOUT
   - This creates negative feedback, reducing output resistance

2. **M2 (NMOS) is the Main Amplifying Device**:
   - Gate = VIN (input)
   - Drain = VOUT (output)
   - Source = node Y (biased by current source)

3. **Current Source Ib**:
   - Sets bias current through M2
   - Connected between node Y and VSS

### Operating Principle

**Quiescent Conditions:**
- M2 is biased by current source Ib
- M3 (diode-connected) sets VOUT based on M2's drain current
- VOUT ≈ VIN + VSG_M3 (small offset)
- All devices in saturation

**When VIN Increases:**
- VGS_M2 increases → M2 current increases
- M2 drain voltage (VOUT) tries to increase
- But M3 (diode-connected) clamps VOUT
- M3 current increases to match M2
- **Low output resistance**: Rout ≈ 1/(gm2·gm3·ro2)
- **Can source large current** to load

**When VIN Decreases:**
- VGS_M2 decreases → M2 current decreases
- But M2 current is limited by Ib (current source)
- M2 cannot sink more than Ib
- **Sinking capability limited by Ib**

### Output Resistance

The FVF provides very low output resistance due to the shunt feedback:
- **Rout ≈ 1/(gm2·gm3·ro2)**
- This is much lower than a simple source follower (Rout ≈ 1/gm)

### Advantages

1. **Low Output Resistance**: Very low Rout due to feedback
2. **High Sourcing Capability**: Can source large currents
3. **Low Voltage Operation**: Works with low supply voltages
4. **Simple Structure**: Only 2 transistors + current source

### Limitations

1. **Limited Sinking**: Can only sink current up to Ib
2. **Offset Voltage**: VOUT = VIN + VSG_M3 (PMOS threshold)

### Design Parameters (from Paper)

- **Technology**: 0.5μm CMOS
- **Supply**: VDD = 1.5V
- **nMOS (M2)**: W/L = 15/0.6 μm
- **pMOS (M3)**: W/L = 45/0.6 μm
- **Bias Current**: Ib = 20 μA

### Netlist Implementation

The netlist `fvf_only.cir` implements:
- **M3**: PMOS diode-connected (Source=VDD, Gate=Drain=VOUT)
- **M2**: NMOS (Gate=VIN, Drain=VOUT, Source=Y)
- **IBIAS**: Ideal current source (Y to VSS, 20μA)

### Comparison with Simple Source Follower

| Feature | Simple SF | FVF |
|---------|-----------|-----|
| Output Resistance | 1/gm | 1/(gm2·gm3·ro2) |
| Sourcing | Limited by Ib | High |
| Sinking | High | Limited by Ib |
| Complexity | Simple | Moderate |
| Voltage Headroom | VDD - Vth | VDD - VSG |

### Applications

The FVF is used in:
- Low-voltage op-amps
- Unity-gain buffers
- Current mirrors
- Low-power analog circuits
