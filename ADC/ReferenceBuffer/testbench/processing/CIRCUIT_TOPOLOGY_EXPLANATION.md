# Reference Buffer Circuit Topology Explanation

## Simple Text Diagram

```
                    VDD (1.0V)
                     |
                     |
        vref_master ─┼──→ [Gate] NMOS Source Follower (MN_CH)
        (INPUT)      │         │
                     │         ├──→ [Drain] ────→ VDD
                     │         │
                     │         └──→ [Source] ────→ vref_channel (OUTPUT)
                     │
                     │
                     └──→ [Gate] PMOS Current Source (MP_BIAS)
                            │
                            ├──→ [Source] ────→ VDD
                            │
                            └──→ [Drain] ────→ vref_channel (OUTPUT)
                                    
                            [Gate] ←─── vbias_p ←─── [Gate/Drain] PMOS Diode (MP_BIAS_REF)
                                                              │
                                                              ├──→ [Source] ────→ VDD
                                                              │
                                                              └──→ [Drain] ────→ IBIAS_REF (0.4mA) ────→ VSS
                     
                     vref_channel (OUTPUT)
                            │
                            ├──→ C_LOAD (50pF) ────→ VSS
                            │
                            └──→ C_DECOUPLE (500pF) ────→ VSS
                     
                     VSS (0V)
```

## Circuit Topology Breakdown

### Main Signal Path (Left to Right):
```
vref_master (INPUT) 
    ↓
[Gate of MN_CH] 
    ↓
NMOS Source Follower (MN_CH)
    ↓
[Source of MN_CH] 
    ↓
vref_channel (OUTPUT)
```

### Bias Circuit (Top to Bottom):
```
VDD
    ↓
[Source of MP_BIAS] 
    ↓
PMOS Current Source (MP_BIAS)
    ↓
[Drain of MP_BIAS] 
    ↓
vref_channel (OUTPUT)
    ↓
[Gate of MP_BIAS] ←─── vbias_p ←─── [Gate/Drain of MP_BIAS_REF]
    ↑                                      ↑
    │                                      │
    └──────────────────────────────────────┘
                    (Diode-connected)
                            │
                            ↓
                    [Source of MP_BIAS_REF]
                            │
                            ↓
                          VDD
                            │
                            ↓
                    IBIAS_REF (0.4mA)
                            │
                            ↓
                          VSS
```

## How It Works

### 1. **Source Follower (Main Buffer)**
- **Input**: `vref_master` drives the gate of NMOS (MN_CH)
- **Output**: Source of NMOS = `vref_channel`
- **Gain**: ~0.9x (Vout ≈ Vin - Vth)
- **Function**: Buffers the input signal with low output impedance

### 2. **PMOS Current Source (Bias)**
- **Function**: Provides constant bias current to the source follower
- **Connection**: 
  - Source → VDD
  - Drain → vref_channel (output)
  - Gate → vbias_p (from bias circuit)
- **Why PMOS?**: VSD = VDD - Vout is large enough for saturation (better biasing than NMOS sink)

### 3. **Bias Circuit**
- **MP_BIAS_REF**: Diode-connected PMOS (gate connected to drain)
- **Function**: Creates bias voltage `vbias_p` for the current source
- **IBIAS_REF**: Sets the bias current (0.4mA)
- **Result**: `vbias_p` controls how much current MP_BIAS supplies

### 4. **Load Capacitors**
- **C_LOAD**: Represents CDAC load (50pF)
- **C_DECOUPLE**: Local decoupling (500pF)
- **Function**: Provide AC ground and reduce noise

## Current Flow

```
VDD ──→ [MP_BIAS Source] ──→ [MP_BIAS Drain] ──→ vref_channel ──→ [MN_CH Source] ──→ [MN_CH Drain] ──→ VDD
         (PMOS supplies)      (bias current)      (output node)     (sinks current)   (to VDD)
```

**Key Point**: PMOS supplies current, NMOS sinks current. They balance at the output node.

## Voltage Levels

- **VDD**: 1.0V
- **VSS**: 0V
- **vref_master**: 0.75V (typical)
- **vref_channel**: ~0.35V (vref_master - Vth ≈ 0.75 - 0.4 = 0.35V)
- **vbias_p**: ~0.6V (set by diode-connected PMOS)

## Why This Topology?

1. **Source Follower**: Simple, fast, low output impedance
2. **PMOS Current Source**: Better biasing than NMOS sink (VSD > VSAT easier to achieve)
3. **Diode-Connected Bias**: Simple, stable bias generation
4. **Local Decoupling**: Reduces noise and improves settling

## Key Design Parameters

- **MN_CH**: W=50μm, L=0.6μm, Fingers=50 (large for high gm, low Rout)
- **MP_BIAS**: W=8μm, L=0.6μm, Fingers=8 (provides ~0.4mA bias)
- **MP_BIAS_REF**: W=8μm, L=0.6μm, Fingers=8 (diode-connected)
- **IBIAS_REF**: 0.4mA (sets bias current)
