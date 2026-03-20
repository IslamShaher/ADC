# FVF Circuit Connections - Verification Needed

## Issue Reported
User reports that there are wire crossovers in the schematic that were incorrectly assumed to be connections.

## Standard Schematic Rules
- **Wires that cross**: NOT connected (unless there's a dot/node at intersection)
- **Wires with dot/node**: Connected
- **T-junction**: Connected (three wires meeting)

## Current Netlist (fvf_only.cir)

```spectre
// M3: PMOS diode-connected
M3 (vdd vout vout vdd) pch
//      ↑    ↑    ↑    ↑
//    Source Gate Drain Bulk
//    VDD    VOUT  VOUT  VDD

// M2: NMOS
M2 (vout vin vy vss) nch
//     ↑    ↑   ↑   ↑
//   Drain Gate Src Bulk
//   VOUT  VIN  Y   VSS

// IBIAS: Current source
IBIAS (vy vss) isource dc=20u
//        ↑   ↑
//      Top Bottom
//      Y   VSS
```

## Connections According to Netlist

1. **M3 Source** → VDD ✓
2. **M3 Gate** → VOUT ✓
3. **M3 Drain** → VOUT ✓ (diode-connected)
4. **M3 Bulk** → VDD ✓
5. **M2 Drain** → VOUT ✓
6. **M2 Gate** → VIN ✓
7. **M2 Source** → node Y ✓
8. **M2 Bulk** → VSS ✓
9. **IBIAS top** → node Y ✓
10. **IBIAS bottom** → VSS ✓

## Questions to Verify

1. Does M2 drain connect to VOUT, or does it just cross the wire from M3?
2. Does M3 gate connect to VOUT, or does it just cross?
3. Are there any other wires that appear to connect but actually just cross?

## Need to Check Figure 2b Carefully

Please review the actual figure and identify:
- Which wires are actually connected (have nodes/dots)
- Which wires just cross without connection
- Any connections I may have missed
