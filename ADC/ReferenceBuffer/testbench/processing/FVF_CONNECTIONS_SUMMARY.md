# Flipped Voltage Follower (FVF) - Connection Summary

## Circuit from Figure 2b

### Device Connections (Based on Figure)

```
M3 (PMOS):
  Source → VDD
  Gate  → VOUT (diode-connected)
  Drain → VOUT (diode-connected)
  Bulk  → VDD

M2 (NMOS):
  Gate  → VIN (input)
  Drain → VOUT (output)
  Source → node Y
  Bulk  → VSS

IBIAS (Current Source):
  Top terminal → node Y (M2 source)
  Bottom terminal → VSS
  Current = 20 μA
```

### Netlist Implementation

```spectre
// M3: PMOS diode-connected
M3 (vdd vout vout vdd) pch l=0.6u w=45u m=1
//      ↑    ↑    ↑    ↑
//    Source Gate Drain Bulk
//    (VDD) (VOUT) (VOUT) (VDD)

// M2: NMOS
M2 (vout vin vy vss) nch l=0.6u w=15u m=1
//     ↑    ↑   ↑   ↑
//   Drain Gate Src Bulk
//   (VOUT) (VIN) (Y) (VSS)

// IBIAS: Current source
IBIAS (vy vss) isource dc=20u type=dc
//        ↑   ↑
//      Top Bottom
//      (Y) (VSS)
```

### Key Understanding

1. **M3 is Diode-Connected**:
   - Gate and Drain are both connected to VOUT
   - This creates negative feedback
   - Provides very low output resistance

2. **M2 is the Main Amplifier**:
   - Gate receives input signal (VIN)
   - Drain is the output (VOUT)
   - Source is biased by current source (node Y)

3. **Current Source Sets Bias**:
   - IBIAS = 20 μA flows from node Y to VSS
   - This sets the quiescent current through M2

### Operating Modes

**Quiescent:**
- M2 current = IBIAS = 20 μA
- M3 (diode-connected) sets VOUT based on M2 drain current
- VOUT ≈ VIN + VSG_M3 (small offset)

**When VIN Increases:**
- VGS_M2 increases → M2 current increases
- M2 drain (VOUT) tries to increase
- M3 clamps VOUT (diode-connected feedback)
- M3 current increases to match
- **Low Rout ≈ 1/(gm2·gm3·ro2)**
- **Can source large current to load**

**When VIN Decreases:**
- VGS_M2 decreases → M2 current decreases
- But M2 current limited by IBIAS
- **Sinking capability limited by IBIAS**

### Advantages

- Very low output resistance (due to feedback)
- High sourcing capability
- Low voltage operation
- Simple structure (2 transistors + current source)

### Limitations

- Limited sinking (only up to IBIAS)
- Offset voltage (VOUT = VIN + VSG_M3)
