#!/usr/bin/env python3
"""
Full CDAC Code Sweep - Run Simulations and Extract Results
- Run DC and transient simulations for each code
- Extract DC output and settling time
- Compare with expected values
- Generate comprehensive table
"""

import os
import sys
import subprocess
import numpy as np
import pandas as pd
import re
import time
import json

# Add parent directory to path for automation script
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../scripts'))
try:
    from automate_ADC_simulation import run_simulation
    HAS_AUTOMATION = True
except ImportError:
    HAS_AUTOMATION = False
    print("Warning: automate_ADC_simulation not available. Using direct simulation calls.")

# region agent log
_DEBUG_LOG_PATH = r"C:\Users\Eslam\Desktop\circuit_agent\.cursor\debug.log"
_DEBUG_RUN_ID = os.environ.get("ADC_DEBUG_RUN_ID", "pre")
def _dbg(hypothesisId: str, location: str, message: str, data=None, runId: str = "pre"):
    try:
        payload = {
            "id": f"log_{int(time.time()*1000)}_{os.getpid()}",
            "timestamp": int(time.time()*1000),
            "runId": runId if runId != "pre" else _DEBUG_RUN_ID,
            "hypothesisId": hypothesisId,
            "location": location,
            "message": message,
            "data": data or {},
        }
        with open(_DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass
# endregion

def calculate_expected_output(code, vrefp=1.0, vrefn=0.0, vcm=0.5):
    """
    Calculate an *ideal* differential DAC expectation (midscale-centered).
    For an N=11 code (0..2047): midscale=1024 => Vdiff=0.
    Vdiff_fullscale ~= +/- (vrefp-vrefn).
    """
    vref_range = vrefp - vrefn
    mid = 1024.0
    vout_diff = ((code - mid) / mid) * vref_range
    vout_p = vcm + 0.5 * vout_diff
    vout_n = vcm - 0.5 * vout_diff
    vout_single = 0.5 * (vout_p + vout_n)  # == vcm
    return vout_single, vout_diff

def create_netlist_for_code(code, template_path, output_path):
    """Create netlist for a specific code"""
    code_msb = (code >> 6) & 0x1F
    code_lsb = code & 0x3F
    
    # Read template
    with open(template_path, 'r') as f:
        content = f.read()

    # Debug: capture the exact switch line (pin order evidence) + whether template contains expected instances
    # Hypotheses covered:
    # - H1: MOS pin order wrong (gate/source swapped)
    # - H2: wrong/old template used (missing updated instance names)
    sw_line = None
    for name in ("SW_MSB_P_HI", "SW_MSB_P_HI_N", "SW_MSB_P_HI_N (", "SW_MSB_P_HI_N\t", "SW_MSB_P_HI_N "):
        m = re.search(rf"^({re.escape(name)}.*)$", content, flags=re.MULTILINE)
        if m:
            sw_line = m.group(1).strip()
            break
    if sw_line is None:
        m2 = re.search(r"^(SW_MSB_.*)$", content, flags=re.MULTILINE)
        sw_line = m2.group(1).strip() if m2 else None
    pins = None
    if sw_line and "(" in sw_line and ")" in sw_line:
        inside = sw_line.split("(", 1)[1].split(")", 1)[0]
        pins = [p for p in inside.split() if p]
    _dbg(
        hypothesisId="H1_H2",
        location="run_full_code_sweep.py:create_netlist_for_code",
        message="Template snapshot for switch instance + inferred pins",
        data={
            "code": code,
            "code_msb": code_msb,
            "code_lsb": code_lsb,
            "template_path": template_path,
            "output_path": output_path,
            "found_sw_line": sw_line,
            "found_sw_pins": pins,
            "pin_role_assumption": "Spectre MOS order is (drain gate source bulk) per DEVICE_DEFINITION_FIXES.md",
            "assumed_gate_pin_index": 1,
            "assumed_gate_node": pins[1] if pins and len(pins) > 1 else None,
        },
    )
    
    # Replace code parameters (legacy template)
    content = re.sub(r'parameters code_msb=\d+', f'parameters code_msb={code_msb}', content)
    content = re.sub(r'parameters code_lsb=\d+', f'parameters code_lsb={code_lsb}', content)

    # Replace per-bit parameters (full-bits template): b0..b10
    # We use bit i = (code >> i) & 1. This is a placeholder; polarity/midscale behavior depends on real SAR scheme.
    for i in range(11):
        bi = (code >> i) & 0x1
        content = re.sub(rf'\bb{i}\s*=\s*[\d.eE+-]+', f"b{i}={float(bi)}", content)
    
    # FIXED: Proper code-to-switch mapping for split-capacitor CDAC (legacy coarse template)
    # 
    # The testbench uses simplified structure with single MSB and LSB capacitors.
    # For proper operation, we need to map code to switch states.
    #
    # Key insight: The output voltage depends on charge redistribution.
    # For code = 0: All switches to Vrefn/Vcm → Output = 0
    # For code > 0: Switches to Vrefp contribute positive voltage
    #
    # Since we can't represent all codes with single switches, we use:
    # - MSB switch: Controls whether MSB array contributes
    # - LSB switch: Controls whether LSB array contributes
    #
    # For testing key codes:
    # Code 0: MSB→Vrefn, LSB→Vcm → 0 output
    # Code 1-63: MSB→Vrefn, LSB→Vrefp → Small positive output
    # Code 64-1023: MSB→Vrefp, LSB→Vcm or Vrefp → Medium output  
    # Code 1024-2047: MSB→Vrefp, LSB→Vrefp → Large output
    #
    # Map code to switch states:
    if code == 0:
        msb_ctrl = 0.0  # MSB to Vrefn
        lsb_ctrl = 0.0  # LSB to Vcm
    elif code_msb == 0:
        # Codes 1-63: Only LSB contributes
        msb_ctrl = 0.0  # MSB to Vrefn
        lsb_ctrl = 1.0  # LSB to Vrefp
    elif code_lsb == 0:
        # Codes 64, 128, 256, 512, 1024: Only MSB contributes
        msb_ctrl = 1.0  # MSB to Vrefp
        lsb_ctrl = 0.0  # LSB to Vcm
    else:
        # Codes with both MSB and LSB: Both contribute
        msb_ctrl = 1.0  # MSB to Vrefp
        lsb_ctrl = 1.0  # LSB to Vrefp

    # Set the transient step target levels (template uses PWL stepping)
    # NOTE: msb_level and lsb_level are on the SAME 'parameters ...' line in the template,
    # so lsb_level must be replaced by matching the token itself (not 'parameters lsb_level=...').
    content = re.sub(r'\bmsb_level\s*=\s*[\d.eE+-]+', f'msb_level={msb_ctrl}', content)
    content = re.sub(r'\blsb_level\s*=\s*[\d.eE+-]+', f'lsb_level={lsb_ctrl}', content)

    # Debug: verify our DC control sources were actually substituted (if not, the run is meaningless)
    vsrc_lines = {}
    for vname in ("V_MSB_CTRL", "V_MSB_CTRL_BAR", "V_LSB_CTRL", "V_LSB_CTRL_BAR"):
        mm = re.search(rf"^{vname}.*$", content, flags=re.MULTILINE)
        vsrc_lines[vname] = mm.group(0).strip() if mm else None
    # Also capture the parameters line containing msb_level/lsb_level to prove substitution
    mparams = re.search(r"^parameters .*\\bmsb_level\\b.*\\blsb_level\\b.*$", content, flags=re.MULTILINE)
    _dbg(
        hypothesisId="H2",
        location="run_full_code_sweep.py:create_netlist_for_code",
        message="Post-substitution control sources / levels",
        data={"code": code, "msb_level": msb_ctrl, "lsb_level": lsb_ctrl, "vsrc_lines": vsrc_lines, "params_line": mparams.group(0).strip() if mparams else None},
    )
    
    # Save modified netlist
    with open(output_path, 'w') as f:
        f.write(content)
    
    return code_msb, code_lsb

def extract_dc_output(result_file):
    """Extract DC output from simulation results"""
    if not result_file or not os.path.exists(result_file):
        return None, None
    
    try:
        # Try to parse PSF ASCII format
        with open(result_file, 'r') as f:
            content = f.read()
        
        # Extract from transient final value.
        # Prefer comparator nodes if present, else fall back to voutp/voutn (full-bits template).
        pairs = [
            ("vcmp_p_lsb", "vcmp_n_lsb"),
            ("voutp", "voutn"),
        ]
        for p_name, n_name in pairs:
            p_pat = rf'"{re.escape(p_name)}"\s+([\d.eE+-]+)'
            n_pat = rf'"{re.escape(n_name)}"\s+([\d.eE+-]+)'
            p_vals = [float(x) for x in re.findall(p_pat, content)]
            n_vals = [float(x) for x in re.findall(n_pat, content)]
            if p_vals and n_vals:
                # For Vout-vs-code curve, use last sample at final time.
                # Still compute tail ripple diagnostics for settling debugging.
                p_last = float(p_vals[-1])
                n_last = float(n_vals[-1])
                win = min(200, len(p_vals), len(n_vals))
                p_tail = np.array(p_vals[-win:], dtype=float)
                n_tail = np.array(n_vals[-win:], dtype=float)
                vdiff_tail = p_tail - n_tail
                vdiff_pp = float(np.max(vdiff_tail) - np.min(vdiff_tail)) if len(vdiff_tail) else None
                _dbg(
                    hypothesisId="H5",
                    location="run_full_code_sweep.py:extract_dc_output",
                    message="Extracted final outputs",
                    data={
                        "result_file": result_file,
                        "p_sig": p_name,
                        "n_sig": n_name,
                        "tail_win": win,
                        "p_last": p_last,
                        "n_last": n_last,
                        "vdiff_pp": vdiff_pp,
                    },
                )
                vout_diff = p_last - n_last
                vout_single = (p_last + n_last) / 2.0
                return vout_single, vout_diff
        
    except Exception as e:
        print(f"  Warning: Could not extract DC output: {e}")
    
    return None, None

def extract_settling_time(result_file, final_value, accuracy=0.001, hold_time_ns=0.5):
    """Extract settling time from transient results

    Uses a time-based criterion: first time after the switching event where the
    waveform enters the error band and stays within it for hold_time_ns.
    """
    if not result_file or not os.path.exists(result_file):
        return None
    
    try:
        with open(result_file, 'r') as f:
            content = f.read()
        
        # Extract time and voltage
        time_pattern = r'"time"\s+([\d.eE+-]+)'
        vcmp_p_pattern = r'"vcmp_p_lsb"\s+([\d.eE+-]+)'
        vcmp_n_pattern = r'"vcmp_n_lsb"\s+([\d.eE+-]+)'
        voutp_pattern = r'"voutp"\s+([\d.eE+-]+)'
        voutn_pattern = r'"voutn"\s+([\d.eE+-]+)'
        vreset_pattern = r'"vreset"\s+([\d.eE+-]+)'
        vdone_pattern = r'"vdone"\s+([\d.eE+-]+)'
        
        times = [float(x) for x in re.findall(time_pattern, content)]
        vcmp_p = [float(x) for x in re.findall(vcmp_p_pattern, content)]
        vcmp_n = [float(x) for x in re.findall(vcmp_n_pattern, content)]
        voutp = [float(x) for x in re.findall(voutp_pattern, content)]
        voutn = [float(x) for x in re.findall(voutn_pattern, content)]
        vreset = [float(x) for x in re.findall(vreset_pattern, content)]
        vdone = [float(x) for x in re.findall(vdone_pattern, content)]

        vdiff = None
        if len(times) > 0 and len(vcmp_p) > 0 and len(vcmp_n) > 0 and len(vcmp_p) == len(times) and len(vcmp_n) == len(times):
            vdiff = np.array(vcmp_p) - np.array(vcmp_n)
        elif len(times) > 0 and len(voutp) > 0 and len(voutn) > 0 and len(voutp) == len(times) and len(voutn) == len(times):
            vdiff = np.array(voutp) - np.array(voutn)

        if vdiff is not None:
            times = np.array(times) * 1e9  # Convert to ns

            # Start settling search after switching event if vreset exists
            start_idx = 0
            if vdone and len(vdone) == len(times):
                # prefer "conversion done" marker rising through 0.5V
                for i in range(1, len(vdone)):
                    if vdone[i-1] < 0.5 and vdone[i] >= 0.5:
                        start_idx = i
                        break
            elif vreset and len(vreset) == len(times):
                # detect reset deassert (vreset falling through 0.5V)
                for i in range(1, len(vreset)):
                    if vreset[i-1] > 0.5 and vreset[i] <= 0.5:
                        start_idx = i
                        break
            
            # Find settling time
            step_size = abs(final_value - vdiff[start_idx])
            error_band = max(step_size * accuracy, 1e-6)  # >= 1uV band to avoid N/A on tiny steps

            # Time-based hold window (robust to timestep density differences)
            entered = False
            max_hold_ns = 0.0
            first_enter_ns = None
            for i in range(start_idx, len(vdiff)):
                if abs(vdiff[i] - final_value) > error_band:
                    continue
                entered = True
                if first_enter_ns is None:
                    first_enter_ns = float(times[i] - times[start_idx]) if start_idx else float(times[i])
                t0 = times[i]
                # find index where window >= hold_time_ns
                j = i
                while j < len(times) and (times[j] - t0) < hold_time_ns:
                    if abs(vdiff[j] - final_value) > error_band:
                        break
                    j += 1
                # Track best contiguous in-band duration for diagnostics
                hold_ns = float(times[j-1] - t0) if j > i else 0.0
                if hold_ns > max_hold_ns:
                    max_hold_ns = hold_ns
                # If we did NOT break early, then all samples in [i, j-1] are within band.
                # If j is now at/after the hold window boundary, declare settled.
                if j < len(times) and (times[j] - t0) >= hold_time_ns:
                    return times[i] - (times[start_idx] if start_idx else 0.0)
                if j >= len(times) and (times[-1] - t0) >= hold_time_ns:
                    return times[i] - (times[start_idx] if start_idx else 0.0)

            # Debug: explain N/A (never entered band vs entered but couldn't hold)
            try:
                _dbg(
                    hypothesisId="H6",
                    location="run_full_code_sweep.py:extract_settling_time",
                    message="Settling not found",
                    data={
                        "result_file": result_file,
                        "accuracy": accuracy,
                        "hold_time_ns": hold_time_ns,
                        "start_idx": int(start_idx),
                        "t_start_ns": float(times[start_idx]) if len(times) > start_idx else None,
                        "step_size_V": float(step_size),
                        "error_band_V": float(error_band),
                        "entered_band": bool(entered),
                        "first_enter_after_step_ns": first_enter_ns,
                        "max_contiguous_in_band_ns": float(max_hold_ns),
                        "final_value_V": float(final_value),
                        "vdiff_start_V": float(vdiff[start_idx]),
                        "vdiff_final_V": float(vdiff[-1]),
                        "abs_err_final_V": float(abs(vdiff[-1] - final_value)),
                        "sim_stop_ns": float(times[-1]),
                    },
                )
            except Exception:
                pass
        
    except Exception as e:
        print(f"  Warning: Could not extract settling time: {e}")
    
    return None

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    netlist_dir = os.path.join(script_dir, '../../netlists')
    results_base_dir = os.path.join(script_dir, '../../results')
    # Default to full-bits template if present; fallback to legacy coarse template
    template_path = os.path.join(netlist_dir, 'tb_cdac_code_sweep_fullbits.scs')
    if not os.path.exists(template_path):
        template_path = os.path.join(netlist_dir, 'tb_cdac_code_sweep.scs')
    
    # Test codes - key points for 11-bit CDAC
    # Optional CLI:
    # - single code:                 1024
    # - comma-separated list:        0,64,1024
    # - range (inclusive):           0:63
    # - range with step (inclusive): 0:2047:8
    arg_tag = None
    if len(sys.argv) > 1:
        raw = sys.argv[1].strip()
        # Windows-safe tag for filenames
        arg_tag = re.sub(r'[^0-9A-Za-z_,-]+', '_', raw)[:80]
        if ":" in raw and "," not in raw:
            parts = [p.strip() for p in raw.split(":")]
            if len(parts) not in (2, 3):
                raise ValueError("Range format must be start:end or start:end:step")
            start = int(parts[0])
            end = int(parts[1])
            step = int(parts[2]) if len(parts) == 3 else 1
            if step <= 0:
                raise ValueError("Step must be > 0")
            if end < start:
                raise ValueError("End must be >= start")
            test_codes = list(range(start, end + 1, step))
        else:
            parts = [p.strip() for p in raw.split(",") if p.strip()]
            test_codes = [int(p) for p in parts]
    else:
        test_codes = [0, 1, 16, 32, 64, 128, 256, 512, 1024, 2047]
    
    results = []
    
    print("="*70)
    print("CDAC Full Code Sweep Analysis")
    print("="*70)
    print(f"Testing {len(test_codes)} codes")
    print(f"Template: {template_path}")
    print()
    
    for idx, code in enumerate(test_codes):
        code_msb = (code >> 6) & 0x1F
        code_lsb = code & 0x3F
        
        # Calculate expected
        vout_single_exp, vout_diff_exp = calculate_expected_output(code)
        
        print(f"[{idx+1}/{len(test_codes)}] Code {code:4d} (MSB={code_msb:2d}, LSB={code_lsb:2d}): ", end='', flush=True)
        
        # Create netlist for this code
        netlist_file = os.path.join(netlist_dir, f'tb_cdac_code_{code}.scs')
        create_netlist_for_code(code, template_path, netlist_file)
        
        # Run simulation
        try:
            # Use automation script directly
            import subprocess
            script_path = os.path.join(os.path.dirname(__file__), '../../../../scripts/automate_ADC_simulation.py')
            if not os.path.exists(script_path):
                # Try alternative path
                script_path = os.path.join(os.path.dirname(__file__), '../../../scripts/automate_ADC_simulation.py')
            
            if os.path.exists(script_path):
                print(f"Running simulation...", end='', flush=True)
                cmd = f'python "{script_path}" "{netlist_file}"'
                result = subprocess.run(cmd, shell=True, timeout=600, capture_output=True, text=True)
                if result.returncode == 0:
                    print(" ✓", end='', flush=True)
                else:
                    print(f" ✗", end='', flush=True)
                    _dbg(
                        hypothesisId="H3",
                        location="run_full_code_sweep.py:main",
                        message="Simulation failed; skipping result extraction to avoid stale data",
                        data={
                            "code": code,
                            "returncode": result.returncode,
                            "stderr_tail": (result.stderr or "")[-800:],
                            "stdout_tail": (result.stdout or "")[-800:],
                        },
                    )
                
                # Determine result directory
                result_base = os.path.join(results_base_dir, f'tb_cdac_code_{code}')
                result_dir = result_base
                # IMPORTANT: even if the wrapper returns non-zero, a valid raw may still exist.
                # We'll decide based on local artifact presence instead of return code alone.
            else:
                print(f"Automation script not found, skipping simulation")
                result_dir = None
            
            # Extract results
            if result_dir:
                result_file = os.path.join(result_dir, f'tb_cdac_code_{code}.raw', 'tran.tran')
                if not os.path.exists(result_file):
                    # Try alternative paths
                    alt_paths = [
                        os.path.join(results_base_dir, f'tb_cdac_code_{code}', f'tb_cdac_code_{code}.raw', 'tran.tran'),
                        os.path.join(results_base_dir, f'tb_cdac_code_{code}', 'tran.tran'),
                    ]
                    for alt_path in alt_paths:
                        if os.path.exists(alt_path):
                            result_file = alt_path
                            break
                # If wrapper failed but artifact exists, proceed (and log)
                if 'result' in locals() and result.returncode != 0 and os.path.exists(result_file):
                    _dbg(
                        hypothesisId="H3",
                        location="run_full_code_sweep.py:main",
                        message="Wrapper returned non-zero but local result exists; proceeding with extraction",
                        data={"code": code, "result_file": result_file, "returncode": result.returncode},
                    )
                if not os.path.exists(result_file):
                    result_file = None
            else:
                result_file = None
            
            # Extract DC output (from final value of transient)
            vout_single_sim, vout_diff_sim = extract_dc_output(result_file)
            
            # Extract settling time
            settling_time = None
            if vout_diff_sim is not None:
                settling_time = extract_settling_time(result_file, vout_diff_sim)
            
            # Calculate errors
            if vout_diff_sim is not None:
                error_mv = (vout_diff_sim - vout_diff_exp) * 1e3
                # For Vdiff, 1 LSB ~ (vrefp-vrefn)/1024
                lsb_size = 1000.0 / 1024.0  # mV, assuming vrefp-vrefn = 1.0 V
                error_lsb = error_mv / lsb_size
                
                settling_str = f"{settling_time:.3f}" if settling_time is not None else "NotSettled"
                print(f"Vout={vout_diff_sim*1e3:.3f} mV, Error={error_mv:.3f} mV ({error_lsb:.3f} LSB), Settling={settling_str} ns")
            else:
                print("Simulation completed but could not extract results")
                error_mv = None
                error_lsb = None
            
        except Exception as e:
            print(f"Error: {e}")
            vout_diff_sim = None
            vout_single_sim = None
            settling_time = None
            error_mv = None
            error_lsb = None
        
        results.append({
            'Code': code,
            'Code_MSB': code_msb,
            'Code_LSB': code_lsb,
            'Code_Binary': f"{code:011b}",
            'Vout_Diff_Expected_mV': vout_diff_exp * 1e3,
            'Vout_Single_Expected_mV': vout_single_exp * 1e3,
            'Vout_Diff_Simulated_mV': vout_diff_sim * 1e3 if vout_diff_sim else None,
            'Vout_Single_Simulated_mV': vout_single_sim * 1e3 if vout_single_sim else None,
            'Error_mV': error_mv,
            'Error_LSB': error_lsb,
            'Settling_Time_ns': settling_time,
        })
        
        # Small delay between simulations
        time.sleep(0.5)
    
    # Create DataFrame
    df = pd.DataFrame(results)
    
    # Save results
    # Save results (range-specific if arg used)
    base_name = 'cdac_code_sweep_full_results.csv' if not arg_tag else f'cdac_code_sweep_{arg_tag}_results.csv'
    output_csv = os.path.join(script_dir, base_name)
    df.to_csv(output_csv, index=False)
    
    # Print summary table
    print("\n" + "="*70)
    print("CDAC Code Sweep Results Summary")
    print("="*70)
    
    # Format table for display
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', None)
    pd.set_option('display.max_colwidth', None)
    
    # Create formatted table
    print("\nComparison Table:")
    print("-" * 120)
    print(f"{'Code':<6} {'MSB':<4} {'LSB':<4} {'Expected(mV)':<15} {'Simulated(mV)':<15} {'Error(mV)':<12} {'Error(LSB)':<12} {'Settling(ns)':<12}")
    print("-" * 120)
    
    for _, row in df.iterrows():
        exp = f"{row['Vout_Diff_Expected_mV']:.3f}" if pd.notna(row['Vout_Diff_Expected_mV']) else "N/A"
        sim = f"{row['Vout_Diff_Simulated_mV']:.3f}" if pd.notna(row['Vout_Diff_Simulated_mV']) else "N/A"
        err_mv = f"{row['Error_mV']:.3f}" if pd.notna(row['Error_mV']) else "N/A"
        err_lsb = f"{row['Error_LSB']:.3f}" if pd.notna(row['Error_LSB']) else "N/A"
        settling = f"{row['Settling_Time_ns']:.3f}" if pd.notna(row['Settling_Time_ns']) else "NotSettled"
        
        print(f"{row['Code']:<6} {row['Code_MSB']:<4} {row['Code_LSB']:<4} {exp:<15} {sim:<15} {err_mv:<12} {err_lsb:<12} {settling:<12}")
    
    print("-" * 120)
    
    # Statistics
    if df['Error_mV'].notna().any():
        max_error = df['Error_mV'].abs().max()
        max_error_lsb = df['Error_LSB'].abs().max()
        avg_error = df['Error_mV'].abs().mean()
        
        print(f"\nStatistics:")
        print(f"  Max Error: {max_error:.3f} mV ({max_error_lsb:.3f} LSB)")
        print(f"  Avg Error: {avg_error:.3f} mV")
    
    if df['Settling_Time_ns'].notna().any():
        max_settling = df['Settling_Time_ns'].max()
        min_settling = df['Settling_Time_ns'].min()
        avg_settling = df['Settling_Time_ns'].mean()
        
        print(f"  Settling Time: Min={min_settling:.3f} ns, Max={max_settling:.3f} ns, Avg={avg_settling:.3f} ns")
    
    print(f"\n✓ Full results saved to: {output_csv}")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
