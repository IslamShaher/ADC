# FVF Simulation Ready

## Testbench: `tb_fvf_only.scs`

### Analyses Configured:

1. **DC Analysis**:
   - Sweep VIN from 0.3V to 1.2V in 50mV steps
   - Extracts device operating point parameters

2. **AC Analysis**:
   - Frequency sweep: 1kHz to 100MHz
   - 100 points per decade
   - Small-signal gain and phase

3. **Transient Analysis**:
   - Step response
   - Stop time: 10μs

### Device Parameters Saved:

For M2 and M3:
- `vds`, `vgs`, `vbs` - terminal voltages
- `vdsat`, `vsat` - saturation voltages
- `gm`, `gds`, `gmb` - transconductances
- `ids` - drain current
- `vd`, `vs`, `vg`, `vb` - terminal voltages

### Processing Script:

`analyze_fvf_op_dc_ac.py` will:
1. Extract DC operating point at VIN = 0.75V
2. Check gm/gds ratio (should be > 10)
3. Check VDS vs VDSAT (should be in saturation)
4. Calculate DC gain
5. Process AC results (when available)

### To Run:

```bash
python ADC/ReferenceBuffer/testbench/processing/run_fvf_simulation.py
```

Or manually:
1. Copy `fvf_only.cir` and `tb_fvf_only.scs` to VM
2. Run Spectre simulation
3. Copy results back
4. Run `analyze_fvf_op_dc_ac.py` on results

### Expected Results:

- **DC Gain**: Close to unity (~0.95-0.98)
- **gm/gds**: > 10 for both devices
- **VDS > VDSAT**: Both devices in saturation
- **AC Bandwidth**: > 10 MHz (depends on load)
