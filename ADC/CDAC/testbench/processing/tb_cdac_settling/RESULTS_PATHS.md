# CDAC Settling Testbench - Results Paths

## 📊 Generated Plots

### Waveform Plots
- **PNG**: `ADC/CDAC/testbench/processing/tb_cdac_settling/cdac_settling_waveforms.png`
- **PDF**: `ADC/CDAC/testbench/processing/tb_cdac_settling/cdac_settling_waveforms.pdf`

**Plot Contents:**
1. **Full Transient** - Differential output over entire simulation (0-5 ns)
2. **Zoomed Settling** - First 2 ns with error bands and settling time marker
3. **Single-Ended Outputs** - Vcmp_p_lsb and Vcmp_n_lsb vs time
4. **Switch Currents** - MSB switch drain currents (SW_MSB_P_HI, SW_MSB_P_LO, SW_MSB_N_HI, SW_MSB_N_LO)
5. **Switch Node Voltages** - Vmsb_p_sw and Vmsb_n_sw with clock overlay
6. **Summary Statistics** - Key metrics and settling time analysis

## 📁 Simulation Results

### Raw Simulation Data
- **Directory**: `ADC/CDAC/testbench/results/tb_cdac_settling/`
- **PSF File**: `ADC/CDAC/testbench/results/tb_cdac_settling/tb_cdac_settling.raw/tran.tran`
- **Log File**: `ADC/CDAC/testbench/results/tb_cdac_settling/tb_cdac_settling.scs.log`

### Processed Measurements
- **Settling Measurements**: `ADC/CDAC/testbench/processing/tb_cdac_settling/settling_measurements.txt`

## 📈 Current Results Summary

### Settling Time Analysis
- **Measured Settling Time**: 3.657 ns
- **Target Specification**: < 1.0 ns
- **Status**: ✗ FAIL (exceeds by 2.657 ns)

### Signal Characteristics
- **Time Range**: 0.000 ns to 5.000 ns
- **Data Points**: 78
- **Differential Voltage Range**: 0.000 mV to 0.240 mV
- **Step Size**: 0.240 mV

### Available Signals in Results
- `time` - Time axis
- `vcmp_p_lsb` - Positive side comparator input
- `vcmp_n_lsb` - Negative side comparator input
- `voutp`, `voutn` - CDAC output nodes
- `vmsb_p_sw`, `vmsb_n_sw` - MSB switch node voltages
- `vclk`, `vclk_bar` - Clock signals
- `vrefp`, `vrefn`, `vcm` - Reference voltages
- `SW_MSB_P_HI:ids`, `SW_MSB_P_LO:ids` - Positive side switch currents
- `SW_MSB_N_HI:ids`, `SW_MSB_N_LO:ids` - Negative side switch currents

## 🔧 Scripts

### Plotting Script
- **Path**: `ADC/CDAC/testbench/processing/tb_cdac_settling/plot_settling.py`
- **Usage**: `python ADC/CDAC/testbench/processing/tb_cdac_settling/plot_settling.py`

### Measurement Extraction Script
- **Path**: `ADC/CDAC/testbench/processing/tb_cdac_settling/extract_settling.py`
- **Usage**: `python ADC/CDAC/testbench/processing/tb_cdac_settling/extract_settling.py`

## 📍 Quick Access Paths

### Windows Paths (Absolute)
- **Plots PNG**: `C:\Users\Eslam\Desktop\circuit_agent\ADC\CDAC\testbench\processing\tb_cdac_settling\cdac_settling_waveforms.png`
- **Plots PDF**: `C:\Users\Eslam\Desktop\circuit_agent\ADC\CDAC\testbench\processing\tb_cdac_settling\cdac_settling_waveforms.pdf`
- **Results**: `C:\Users\Eslam\Desktop\circuit_agent\ADC\CDAC\testbench\results\tb_cdac_settling\`
- **Processing**: `C:\Users\Eslam\Desktop\circuit_agent\ADC\CDAC\testbench\processing\tb_cdac_settling\`

### Relative Paths (from workspace root)
- **Plots**: `ADC/CDAC/testbench/processing/tb_cdac_settling/cdac_settling_waveforms.{png,pdf}`
- **Results**: `ADC/CDAC/testbench/results/tb_cdac_settling/`
- **Processing**: `ADC/CDAC/testbench/processing/tb_cdac_settling/`

## 📝 Notes

- All plots are generated in high resolution (300 DPI PNG, vector PDF)
- Plots include settling time markers and error bands (±0.1%)
- Switch currents use logarithmic scale for better visualization
- Summary statistics panel shows key metrics at a glance

## 🔄 Regenerating Plots

To regenerate plots after new simulation:
```bash
python ADC/CDAC/testbench/processing/tb_cdac_settling/plot_settling.py
```
