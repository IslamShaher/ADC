# Time-Interleaved SAR ADC - Complete Block Specifications

## System Overview

**Architecture**: 8-Channel Time-Interleaved SAR ADC  
**Total Sampling Rate**: 1280 MS/s  
**Resolution**: 11-12 bits  
**Target SFDR**: ≥ 70 dBc (system level)  
**Target SNDR**: ≥ 58 dB (system level)

---

## Block 1: Input Track-and-Hold (T/H) / Sample-and-Hold (S/H)

### Purpose
Sample the input signal and hold it for the SAR ADC conversion

### Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Input Bandwidth** | **≥ 640 MHz** | Must handle 320 MHz signal + harmonics |
| **Hold Bandwidth** | **≥ 1 GHz** | For fast settling |
| **Settling Time** | **< 500 ps** | To 0.1% accuracy |
| **Aperture Jitter** | **< 100 fs rms** | Critical for SNDR |
| **Hold Droop** | **< 0.1%** | During conversion time (~6 ns) |
| **Input Range** | **±0.5 V to ±1.0 V** | Differential (programmable) |
| **Input Impedance** | **> 1 kΩ** | To minimize loading |
| **THD** | **< -80 dBc** | For input signal |
| **Power** | **5-10 mW** | Per T/H stage |

### Design Considerations
- **Bootstrapped switch**: For low on-resistance and linearity
- **Hold capacitor**: 200-500 fF (trade-off: bandwidth vs droop)
- **Buffer**: Low-noise buffer after hold capacitor
- **Layout**: Minimize parasitic capacitance

### Reference Design
- Use bootstrapped sampling switch
- High-speed op-amp or source follower for buffer
- Careful layout to minimize parasitics

---

## Block 2: Per-Channel SAR ADC (8 channels)

### Purpose
Convert held sample to digital code using successive approximation

### Specifications (Per Channel)

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Resolution** | **11-12 bits** | |
| **Sampling Rate** | **160 MS/s** | Per channel |
| **Conversion Time** | **~6.25 ns** | 1/(160 MS/s) |
| **SFDR** | **≥ 72 dBc** | Per channel (margin for system) |
| **SNDR** | **≥ 60 dB** | At Nyquist (160 MHz) |
| **ENOB** | **≥ 9.5 bits** | Effective number of bits |
| **INL** | **< 1 LSB** | Integral non-linearity |
| **DNL** | **< 0.5 LSB** | Differential non-linearity |
| **Input Range** | **±0.5 V to ±1.0 V** | Differential (match T/H) |
| **Power** | **12-15 mW** | Per channel |
| **Latency** | **1 cycle** | 6.25 ns |

### Sub-Blocks of SAR ADC

#### 2.1 Comparator

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Resolution** | **< 0.5 LSB** | For 11-12 bit (0.5-1 mV) |
| **Propagation Delay** | **< 1 ns** | For 160 MS/s operation |
| **Input Offset** | **< 2 mV** | Pre-calibrated or auto-zero |
| **Input Noise** | **< 0.3 mV rms** | Thermal noise |
| **Kickback** | **< 10 mV** | Minimize charge injection |
| **Power** | **2-3 mW** | Per comparator |
| **Hysteresis** | **< 0.5 mV** | Minimize |

**Design**: StrongARM latch or dynamic comparator with pre-amplifier

#### 2.2 Capacitor DAC (CDAC)

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Type** | **Binary-weighted or Split-capacitor** | |
| **Total Capacitance** | **2-4 pF** | Trade-off: noise vs speed |
| **Capacitor Matching** | **< 0.1%** | For 11-12 bit (or calibrated) |
| **Unit Capacitor** | **5-10 fF** | |
| **Settling Time** | **< 1 ns** | Per bit decision |
| **Linearity** | **< 1 LSB INL** | After calibration |
| **Power** | **3-5 mW** | Switching power |

**Design**:
- Binary-weighted: 2^11 = 2048 unit caps (or split-capacitor array
- Split-capacitor: Reduces total capacitance
- MOM (Metal-Oxide-Metal) or MIM capacitors
- Dummy capacitors for matching

#### 2.3 SAR Logic / Control

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Clock Frequency** | **160 MHz** | Per channel |
| **Bit Decisions** | **11-12 bits** | |
| **State Machine** | **Sequential** | Standard SAR algorithm |
| **Power** | **2-3 mW** | Digital logic |
| **Area** | **Minimize** | Digital standard cells |

**Design**:
- Standard digital logic
- State machine for bit decisions
- Control signals for CDAC switching

#### 2.4 Reference Voltage

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Voltage** | **0.5-1.0 V** | Differential (programmable) |
| **Noise** | **< 100 µV rms** | Reference noise |
| **Stability** | **< 0.1%** | During conversion |
| **Settling Time** | **< 1 ns** | After CDAC switching |
| **Source Impedance** | **< 10 Ω** | Low impedance |

**Note**: Reference is typically shared or per-channel (see Reference Buffer block)

---

## Block 3: Clock Generation and Distribution

### Purpose
Generate 8-phase clocks for time-interleaving (160 MHz each, 45° phase shift)

### Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Master Clock** | **1280 MHz** | Input clock |
| **Output Clocks** | **8× 160 MHz** | One per channel |
| **Phase Spacing** | **45°** | 360°/8 = 45° |
| **Phase Accuracy** | **< 0.5°** | Critical for timing skew |
| **Clock Skew** | **< 1 ps** | Between channels (target) |
| **Clock Jitter** | **< 100 fs rms** | Affects SNDR |
| **Duty Cycle** | **50% ± 2%** | |
| **Rise/Fall Time** | **< 100 ps** | Fast edges |
| **Power** | **5-10 mW** | Clock generation + distribution |

### Sub-Blocks

#### 3.1 Clock Divider

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Input** | **1280 MHz** | Master clock |
| **Output** | **160 MHz** | Base clock |
| **Division Ratio** | **8** | |
| **Jitter Addition** | **< 50 fs rms** | Minimize jitter |
| **Power** | **1-2 mW** | |

**Design**: Synchronous divider (D flip-flops)

#### 3.2 Phase Generator / Phase Rotator

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Input** | **160 MHz** | Base clock |
| **Outputs** | **8 phases** | 0°, 45°, 90°, ..., 315° |
| **Phase Accuracy** | **< 0.5°** | Critical |
| **Phase Resolution** | **< 0.1°** | For calibration |
| **Jitter** | **< 50 fs rms** | Per phase |
| **Power** | **3-5 mW** | |

**Design Options**:
1. **Delay-Locked Loop (DLL)**: Generate 8 phases from DLL
2. **Ring Oscillator**: 8-stage ring oscillator
3. **Programmable Delay Lines**: For calibration

**Recommended**: DLL with programmable delay for calibration

#### 3.3 Clock Distribution Tree

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Skew** | **< 500 fs** | Between channels |
| **Jitter** | **< 50 fs rms** | Added jitter |
| **Fan-out** | **8 channels** | |
| **Power** | **2-3 mW** | Buffers |

**Design**:
- H-tree or balanced tree
- Matched routing lengths
- Buffer stages for drive strength

---

## Block 4: Reference Buffer

### Purpose
Provide stable, low-noise reference voltage to all SAR ADCs

### Specifications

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

### Design Options

#### Option 1: Shared Reference Buffer
- Single buffer drives all 8 channels
- Lower power, but higher crosstalk risk
- Requires careful distribution network

#### Option 2: Per-Channel Reference Buffers
- 8 separate buffers (one per channel)
- Better isolation, lower crosstalk
- Higher power, but better performance

#### Option 3: Hybrid (Recommended)
- Master reference + per-channel buffers
- Best isolation with reasonable power

### Reference Buffer Architecture

```
Reference Input (Vref)
    ↓
[Master Reference Buffer]
    ↓
    ├─→ [Buffer Ch0] ─→ SAR ADC Ch0
    ├─→ [Buffer Ch1] ─→ SAR ADC Ch1
    ├─→ [Buffer Ch2] ─→ SAR ADC Ch2
    ├─→ [Buffer Ch3] ─→ SAR ADC Ch3
    ├─→ [Buffer Ch4] ─→ SAR ADC Ch4
    ├─→ [Buffer Ch5] ─→ SAR ADC Ch5
    ├─→ [Buffer Ch6] ─→ SAR ADC Ch6
    └─→ [Buffer Ch7] ─→ SAR ADC Ch7
```

### Per-Channel Buffer Specs

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Output Current** | **10-20 mA** | Per channel |
| **Noise** | **< 50 µV rms** | Per buffer |
| **Crosstalk** | **< -80 dB** | Isolation |
| **Power** | **1-2 mW** | Per buffer |
| **Bandwidth** | **> 500 MHz** | For fast settling |

**Design**: Op-amp based buffer or source follower with gain

---

## Block 5: Time-Interleaving MUX / Output Merger

### Purpose
Combine outputs from 8 channels into single 1280 MS/s stream

### Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Inputs** | **8× 11-12 bit @ 160 MS/s** | Per channel |
| **Output** | **11-12 bit @ 1280 MS/s** | Combined |
| **Latency** | **< 1 cycle** | 1/1280 MHz = 781 ps |
| **Glitch** | **< 0.5 LSB** | Minimize switching glitches |
| **Power** | **3-5 mW** | Digital MUX |

### Design
- 8:1 digital MUX
- Clocked at 1280 MHz
- Careful timing to avoid glitches
- May need output register for timing

---

## Block 6: Background Calibration Engine

### Purpose
Calibrate offset, gain, and timing skew mismatches between channels

### Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Calibration Types** | **Offset, Gain, Timing Skew** | |
| **Calibration Method** | **Background** | During normal operation |
| **Convergence Time** | **< 1 ms** | For initial calibration |
| **Update Rate** | **Continuous** | Background updates |
| **Power** | **5-10 mW** | Calibration logic |
| **Area** | **Minimize** | Digital logic |

### Sub-Blocks

#### 6.1 Offset Calibration

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Target Mismatch** | **< 0.5 LSB** | After calibration |
| **Calibration Range** | **±10 LSB** | Initial offset range |
| **Resolution** | **0.1 LSB** | Calibration step |
| **Method** | **Average output with zero input** | |
| **Update Rate** | **Continuous** | Background |

**Implementation**:
- Measure average output per channel
- Subtract offset digitally
- Or adjust DAC reference

#### 6.2 Gain Calibration

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Target Mismatch** | **< 0.1%** | After calibration |
| **Calibration Range** | **±5%** | Initial gain range |
| **Resolution** | **0.01%** | Calibration step |
| **Method** | **Test signal or dither** | |
| **Update Rate** | **Periodic** | Every few ms |

**Implementation**:
- Apply known test signal
- Measure gain per channel
- Scale outputs digitally
- Or adjust reference voltage

#### 6.3 Timing Skew Calibration ⚠️ CRITICAL

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Target Skew** | **< 1 ps** | After calibration |
| **Calibration Range** | **±50 ps** | Initial skew range |
| **Resolution** | **< 0.1 ps** | Calibration step |
| **Method** | **Test signal (sine) or dither** | |
| **Update Rate** | **Continuous** | Background |

**Implementation**:
- Apply test signal (sine wave) or use dither
- Measure phase difference between channels
- Adjust clock phase per channel
- Use programmable delay lines or DLL

**Critical**: This is the most important calibration for SFDR!

#### 6.4 Calibration Controller

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **State Machine** | **Multi-state** | Offset, gain, timing |
| **Convergence Algorithm** | **LMS or gradient descent** | |
| **Memory** | **Per-channel registers** | Store calibration values |
| **Power** | **2-3 mW** | Digital logic |

---

## Block 7: Digital Output Processing

### Purpose
Process calibrated outputs, format data

### Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Input** | **11-12 bit @ 1280 MS/s** | From MUX |
| **Output** | **11-12 bit @ 1280 MS/s** | To digital baseband |
| **Format** | **Parallel or serial** | Interface dependent |
| **Latency** | **Minimize** | For real-time processing |
| **Power** | **2-5 mW** | Digital logic |

### Functions
- Apply calibration corrections (offset, gain)
- Format output data
- Optional: Decimation, filtering
- Interface to digital baseband

---

## Block 8: Power Management

### Purpose
Provide power supplies, bias currents, power gating

### Specifications

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Supply Voltage** | **0.8-1.2 V** | Core (process dependent) |
| **I/O Voltage** | **1.8 V or 3.3 V** | Interface |
| **Current Consumption** | **80-120 mA** | Total (at 1 V) |
| **Power Gating** | **Optional** | For low-power modes |
| **Bias Currents** | **Stable** | For analog blocks |

### Sub-Blocks
- Voltage regulators (if needed)
- Bias current generators
- Power gating switches
- Decoupling capacitors

---

## Complete System Power Budget

| Block | Power | Notes |
|-------|-------|-------|
| **Input T/H** | 5-10 mW | |
| **8× SAR ADCs** | 96-120 mW | 12-15 mW each |
| **Clock Generation** | 5-10 mW | |
| **Reference Buffer** | 10-15 mW | |
| **Time-Interleaving MUX** | 3-5 mW | |
| **Calibration Engine** | 5-10 mW | |
| **Digital Processing** | 2-5 mW | |
| **Power Management** | 2-5 mW | |
| **Total** | **128-180 mW** | Target: 80-120 mW (optimize) |

---

## Complete System Specifications Summary

| Parameter | Specification | Notes |
|-----------|--------------|-------|
| **Total Sampling Rate** | **1280 MS/s** | |
| **Resolution** | **11-12 bits** | |
| **Number of Channels** | **8** | |
| **Per-Channel Rate** | **160 MS/s** | |
| **System SFDR** | **≥ 70 dBc** | After calibration |
| **System SNDR** | **≥ 58 dB** | At Nyquist |
| **Input Bandwidth** | **≥ 640 MHz** | |
| **Input Range** | **±0.5 to ±1.0 V** | Differential |
| **Total Power** | **80-120 mW** | Target (optimize) |
| **Process** | **14-28 nm CMOS** | |

---

## Design Priority

### Phase 1: Critical Blocks (Start Here)
1. **Per-Channel SAR ADC** - Core functionality
2. **Clock Generation** - Timing critical
3. **Reference Buffer** - Linearity critical

### Phase 2: Integration
4. **Time-Interleaving MUX** - Combine channels
5. **Input T/H** - Sample input

### Phase 3: Calibration
6. **Timing Skew Calibration** ⚠️ Most critical
7. **Offset Calibration**
8. **Gain Calibration**

### Phase 4: Optimization
9. **Digital Processing** - Output formatting
10. **Power Management** - Power optimization

---

## Key Design Challenges Summary

1. **Timing Skew Calibration** ⚠️ CRITICAL
   - Target: < 1 ps
   - Most important for SFDR

2. **Reference Buffer Crosstalk**
   - Target: < -80 dB
   - Affects linearity

3. **Clock Phase Accuracy**
   - Target: < 0.5° phase error
   - Affects timing skew

4. **Capacitor Matching**
   - Target: < 0.1% or calibrated
   - Affects INL/DNL

5. **Layout Symmetry**
   - All channels identical
   - Matched routing

---

**Status**: Complete block-by-block specifications  
**Next Step**: Begin design of per-channel SAR ADC
