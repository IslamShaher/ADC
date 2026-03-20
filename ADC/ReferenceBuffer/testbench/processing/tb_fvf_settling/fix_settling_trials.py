#!/usr/bin/env python3
"""
Systematic trials to fix settling time (< 1ns).
Runs at least 10 trials with different parameter combinations.
"""
import sys
import subprocess
from pathlib import Path
import re

# Calculate paths correctly
ADC_DIR = Path(__file__).parent.parent.parent.parent.parent
WORKSPACE_ROOT = ADC_DIR.parent
SCRIPTS_DIR = WORKSPACE_ROOT / "ADC" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
from automate_ADC_simulation import run_command, VM_HOST, VM_PASSWORD, SSH_OPTS

BASE_DIR = WORKSPACE_ROOT
FVF_CIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "fvf_only.cir"
TB_SETTLING = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_settling_cdac.scs"
RESULTS_DIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_settling_cdac"

# Import existing working parser
SETTLING_PROC_DIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "processing" / "tb_fvf_settling"
sys.path.insert(0, str(SETTLING_PROC_DIR))
from analyze_fvf_settling import parse_psf_ascii_tran, calculate_settling_time

# Use existing parse_psf_ascii_tran and calculate_settling_time functions from analyze_fvf_settling.py

def update_fvf_params(w_pmos, l_pmos, ibias, w_m3, l_m3):
    """Update fvf_only.cir with new parameters"""
    content = FVF_CIR.read_text()
    content = re.sub(r'parameters w_pmos=[\d.]+[mun]?', f'parameters w_pmos={w_pmos}', content)
    content = re.sub(r'l_pmos=[\d.]+[mun]?', f'l_pmos={l_pmos}', content)
    content = re.sub(r'ibias=[\d.]+[mun]?', f'ibias={ibias}', content)
    content = re.sub(r'w_m3=[\d.]+[mun]?', f'w_m3={w_m3}', content)
    content = re.sub(r'l_m3=[\d.]+[mun]?', f'l_m3={l_m3}', content)
    FVF_CIR.write_text(content)

def interp_value(t_arr, v_arr, t_query):
    """Linear interpolate v_arr at t_query (assumes t_arr ascending)"""
    for i in range(len(t_arr) - 1):
        if t_arr[i] <= t_query <= t_arr[i + 1]:
            dt = t_arr[i + 1] - t_arr[i]
            if dt < 1e-18:
                return v_arr[i]
            f = (t_query - t_arr[i]) / dt
            return v_arr[i] + f * (v_arr[i + 1] - v_arr[i])
    return v_arr[-1] if t_query >= t_arr[-1] else v_arr[0]

def update_tb_params(w_pmos, l_pmos, ibias, w_m3, l_m3):
    """Update tb_fvf_settling_cdac.scs with new parameters"""
    content = TB_SETTLING.read_text()
    content = re.sub(r'parameters w_pmos=[\d.]+[mun]?', f'parameters w_pmos={w_pmos}', content)
    content = re.sub(r'l_pmos=[\d.]+[mun]?', f'l_pmos={l_pmos}', content)
    content = re.sub(r'ibias=[\d.]+[mun]?', f'ibias={ibias}', content)
    content = re.sub(r'w_m3=[\d.]+[mun]?', f'w_m3={w_m3}', content)
    content = re.sub(r'l_m3=[\d.]+[mun]?', f'l_m3={l_m3}', content)
    TB_SETTLING.write_text(content)

def extract_settling_time(results_dir):
    """Extract settling time from transient analysis"""
    try:
        # Results are copied as: results_dir/tb_fvf_settling_cdac.raw/tran.tran
        # But pscp -r copies the entire directory structure
        # So we need to search for tran.tran recursively
        tran_files = list(results_dir.rglob("tran.tran"))
        
        if not tran_files:
            # Try direct paths
            possible_paths = [
                results_dir / "tb_fvf_settling_cdac.raw" / "tran.tran",
                results_dir / "tran.tran",
            ]
            for path in possible_paths:
                if path.exists():
                    tran_files = [path]
                    break
        
        if not tran_files:
            print(f"  Debug: No tran.tran found in {results_dir}")
            if results_dir.exists():
                print(f"  Debug: Directory contents: {list(results_dir.iterdir())}")
            return None, None, None
        
        tran_file = tran_files[0]
        print(f"  Using tran file: {tran_file}")
        
        time_data, vout_data, _, _, _ = parse_psf_ascii_tran(tran_file)
        
        if not time_data or not vout_data:
            print(f"  Debug: Empty data - time={len(time_data)}, vout={len(vout_data)}")
            return None, None, None
        
        print(f"  Parsed {len(time_data)} data points")
        
        # For CDAC testbench, switch happens at t=1ns (vctrl_delay=1n)
        # User wants: error at 1ns AFTER switch (i.e., at t=2ns total)
        switch_time = 1e-9  # 1ns
        target_time = 2e-9  # exactly 1ns after switch
        switch_idx = 0
        
        for i, t in enumerate(time_data):
            if t >= switch_time and switch_idx == 0:
                switch_idx = i
                break
        
        # Initial value (before switch, around t=0.5ns)
        initial_end_idx = max(0, switch_idx - 50)
        if initial_end_idx == 0:
            initial_end_idx = 1
        initial_value = sum(vout_data[:initial_end_idx]) / initial_end_idx if initial_end_idx > 0 else vout_data[0]
        
        # Final value (last 20% of data, after full settling)
        final_start_idx = int(len(vout_data) * 0.8)
        final_value = sum(vout_data[final_start_idx:]) / (len(vout_data) - final_start_idx)
        
        step_size = abs(final_value - initial_value)
        
        if step_size < 1e-6:
            print(f"  Debug: No significant step (step_size={step_size*1e6:.3f}uV)")
            return None, initial_value, final_value
        
        # Calculate error at 1ns after switch (at t=2ns)
        # Use interpolation to get vout at EXACTLY t=2ns (adaptive time step may not have point at 2ns)
        vout_at_1ns = interp_value(time_data, vout_data, target_time)
        
        # Use absolute error (LSB/4) instead of percentage for small steps
        # For 11-bit ADC with VREF=0.7V: LSB = 0.7V / 2^11 = 0.3418mV, LSB/4 = 0.0855mV
        vref = 0.7  # V
        nbits = 11
        lsb = vref / (2**nbits)
        lsb_4 = lsb / 4
        target_error_v = lsb_4
        error_at_1ns_abs = abs(vout_at_1ns - final_value)  # Absolute error in Volts
        error_at_1ns_lsb = error_at_1ns_abs / lsb  # Error in LSB units
        error_at_1ns_lsb4 = error_at_1ns_abs / lsb_4  # Error in LSB/4 units
        
        # Also calculate percentage for reference (but use absolute for spec check)
        error_at_1ns_percent = (error_at_1ns_abs / step_size * 100) if step_size > 1e-6 else 0
        
        print(f"  Error at 1ns: {error_at_1ns_abs*1e6:.3f}uV ({error_at_1ns_lsb4:.3f} LSB/4) (target: < 1 LSB/4 = {target_error_v*1e6:.3f}uV)")
        print(f"  VOUT at t=2ns: {vout_at_1ns:.6f}V, Final: {final_value:.6f}V")
        
        # Also calculate settling time for reference
        settling_time = None
        for i in range(switch_idx, len(time_data)):
            error = abs(vout_data[i] - final_value) / step_size if step_size > 0 else 0
            if error < 0.001:  # 0.1%
                settling_time = time_data[i] - switch_time
                break
        
        # Return error at 1ns in LSB/4 units (store as negative to distinguish from settling time)
        error_metric = -error_at_1ns_lsb4  # Negative LSB/4 units
        
        return error_metric, initial_value, final_value
    
    except Exception as e:
        print(f"  Error extracting settling time: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None

def run_trial(trial_num, w_pmos, l_pmos, ibias, w_m3, l_m3):
    """Run a single trial"""
    print(f"\n{'='*70}")
    print(f"TRIAL {trial_num}: w_pmos={w_pmos}, l_pmos={l_pmos}, ibias={ibias}, w_m3={w_m3}, l_m3={l_m3}")
    print(f"{'='*70}")
    
    # Update netlists
    update_fvf_params(w_pmos, l_pmos, ibias, w_m3, l_m3)
    update_tb_params(w_pmos, l_pmos, ibias, w_m3, l_m3)
    
    # Clean results
    if RESULTS_DIR.exists():
        import shutil
        shutil.rmtree(RESULTS_DIR)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Copy files to VM and run simulation
    print("Copying files to VM and running simulation...")
    try:
        # Copy subcircuit to VM
        vm_subcircuit = f"/tmp/{FVF_CIR.name}"
        cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{FVF_CIR.absolute()}" {VM_HOST}:{vm_subcircuit}'
        success1, _ = run_command(cmd, f"Copying {FVF_CIR.name}", timeout=60)
        if not success1:
            print(f"❌ Trial {trial_num} failed: Could not copy subcircuit")
            return None
        
        # Copy testbench to VM
        vm_testbench = f"/tmp/{TB_SETTLING.name}"
        cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{TB_SETTLING.absolute()}" {VM_HOST}:{vm_testbench}'
        success2, _ = run_command(cmd, f"Copying {TB_SETTLING.name}", timeout=60)
        if not success2:
            print(f"❌ Trial {trial_num} failed: Could not copy testbench")
            return None
        
        # Run simulation
        netlist_name = TB_SETTLING.name
        log_file = f"/tmp/{netlist_name}.log"
        results_dir_vm = f"/tmp/{netlist_name.replace('.scs', '.raw')}"
        cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp && source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true && cadence && timeout 600 spectre -format psfascii {vm_testbench} > {log_file} 2>&1; echo $? > /tmp/sim_status.txt; tail -50 {log_file}"'
        success3, output = run_command(cmd, "Running Spectre simulation", timeout=600)
        
        if not success3:
            print(f"❌ Trial {trial_num} failed: Simulation command failed")
            return None
        
        # Check if simulation completed
        if "spectre completes" not in output.lower() and "completed" not in output.lower():
            check_cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "ls -ld {results_dir_vm} 2>/dev/null"'
            check_success, check_output = run_command(check_cmd, "Checking results", timeout=30)
            if not (check_success and netlist_name.replace('.scs', '.raw') in check_output):
                print(f"❌ Trial {trial_num} failed: Simulation did not complete")
                return None
        
        # Copy results back
        cmd = f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:{results_dir_vm} "{RESULTS_DIR}/"'
        success4, _ = run_command(cmd, "Copying simulation results", timeout=120)
        
        cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST}:{log_file} "{RESULTS_DIR}/"'
        success5, _ = run_command(cmd, "Copying simulation log", timeout=30)
        
        if not (success4 or success5):
            print(f"❌ Trial {trial_num} failed: Could not copy results")
            return None
        
    except Exception as e:
        print(f"❌ Trial {trial_num} failed: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    # Extract results
    settling_time, initial_value, final_value = extract_settling_time(RESULTS_DIR)
    
    if settling_time is None:
        print(f"⚠️  Trial {trial_num}: Could not extract settling time")
        return None
    
    # settling_time is actually error_at_1ns_lsb4 (negative value)
    if settling_time is None:
        error_at_1ns_lsb4 = None
        pass_spec = False
    else:
        error_at_1ns_lsb4 = -settling_time  # Convert back from negative (in LSB/4 units)
        pass_spec = error_at_1ns_lsb4 < 1.0  # < 1 LSB/4 error at 1ns
    
    result = {
        'trial': trial_num,
        'w_pmos': w_pmos,
        'l_pmos': l_pmos,
        'ibias': ibias,
        'w_m3': w_m3,
        'l_m3': l_m3,
        'error_at_1ns_lsb4': error_at_1ns_lsb4,
        'initial_value': initial_value,
        'final_value': final_value,
        'pass': pass_spec
    }
    
    # Print result
    print(f"\nResults:")
    if error_at_1ns_lsb4 is not None:
        print(f"  Error at 1ns: {error_at_1ns_lsb4:.3f} LSB/4 {'✅' if pass_spec else '❌'} (target: < 1 LSB/4)")
    else:
        print(f"  Error at 1ns: N/A")
    if initial_value and final_value:
        step_size = abs(final_value - initial_value)
        print(f"  Initial: {initial_value:.4f}V, Final: {final_value:.4f}V, Step: {step_size*1e3:.2f}mV")
    print(f"  Status: {'✅ PASS' if pass_spec else '❌ FAIL'}")
    
    return result

def main():
    print("="*70)
    print("ERROR AT 1NS OPTIMIZATION TRIALS - Systematic Parameter Sweep")
    print("="*70)
    print("\nTarget: Error at 1ns after switch < 1 LSB/4 (0.0855mV for 11-bit ADC)")
    print("Current: w_pmos=600u, l_pmos=2.0u, ibias=1.5m, w_m3=800u, l_m3=2.0u")
    print("Note: Reducing PMOS sizes (user feedback: PMOS too large)")
    
    # Define trial scenarios - REDUCED PMOS sizes (user said PMOS is too large)
    trials = [
        # Trial 1: Reduce w_pmos, increase ibias
        (400, 2.0, 2.0, 800, 2.0),
        
        # Trial 2: Further reduce w_pmos, higher ibias
        (300, 2.0, 2.5, 800, 2.0),
        
        # Trial 3: Small w_pmos, moderate ibias
        (400, 2.0, 1.5, 800, 2.0),
        
        # Trial 4: Very small w_pmos, high ibias
        (300, 2.0, 3.0, 800, 2.0),
        
        # Trial 5: Small w_pmos, very high ibias
        (350, 2.0, 3.5, 800, 2.0),
        
        # Trial 6: Moderate w_pmos, high ibias
        (500, 2.0, 2.5, 800, 2.0),
        
        # Trial 7: Small w_pmos, moderate ibias
        (350, 2.0, 2.0, 800, 2.0),
        
        # Trial 8: Very small w_pmos, moderate ibias
        (250, 2.0, 2.5, 800, 2.0),
        
        # Trial 9: Small w_pmos, high ibias
        (300, 2.0, 3.5, 800, 2.0),
        
        # Trial 10: Moderate w_pmos, very high ibias
        (450, 2.0, 4.0, 800, 2.0),
        
        # Trial 11: Small w_pmos, adjust w_m3
        (350, 2.0, 3.0, 600, 2.0),
        
        # Trial 12: Very small w_pmos, adjust w_m3
        (300, 2.0, 3.0, 600, 2.0),
        
        # Trial 13: Small w_pmos, longer l_pmos
        (350, 2.5, 3.0, 800, 2.0),
        
        # Trial 14: Very small w_pmos, longer l_pmos
        (300, 2.5, 3.5, 800, 2.0),
        
        # Trial 15: Balanced small
        (400, 2.0, 3.0, 700, 2.0),
    ]
    
    results = []
    
    for i, (w_pmos, l_pmos, ibias, w_m3, l_m3) in enumerate(trials, 1):
        # Format parameters with units
        w_pmos_str = f"{w_pmos}u"
        l_pmos_str = f"{l_pmos}u"
        ibias_str = f"{ibias}m"
        w_m3_str = f"{w_m3}u"
        l_m3_str = f"{l_m3}u"
        
        result = run_trial(i, w_pmos_str, l_pmos_str, ibias_str, w_m3_str, l_m3_str)
        if result:
            results.append(result)
            
            # Stop if we found a solution
            if result['pass']:
                print(f"\n{'='*70}")
                print(f"✅ SUCCESS! Trial {i} achieved settling time < 1ns")
                print(f"{'='*70}")
                break
    
    # Summary
    print(f"\n{'='*70}")
    print("TRIAL SUMMARY")
    print(f"{'='*70}")
    print(f"{'Trial':<6} {'w_pmos':<8} {'l_pmos':<8} {'ibias':<8} {'w_m3':<8} {'l_m3':<8} {'Error@1ns (LSB/4)':<20} {'Status':<8}")
    print("-"*80)
    
    for r in results:
        status = "✅ PASS" if r['pass'] else "❌ FAIL"
        error_lsb4 = r['error_at_1ns_lsb4'] if r['error_at_1ns_lsb4'] is not None else 999.0
        print(f"{r['trial']:<6} {r['w_pmos']:<8} {r['l_pmos']:<8} {r['ibias']:<8} {r['w_m3']:<8} {r['l_m3']:<8} {error_lsb4:<20.3f} {status:<8}")
    
    # Best result (lowest error)
    if results:
        valid_results = [r for r in results if r['error_at_1ns_lsb4'] is not None]
        if valid_results:
            best = min(valid_results, key=lambda x: x['error_at_1ns_lsb4'])
            print(f"\nBest result: Trial {best['trial']}")
            print(f"  Parameters: w_pmos={best['w_pmos']}, l_pmos={best['l_pmos']}, ibias={best['ibias']}, w_m3={best['w_m3']}, l_m3={best['l_m3']}")
            print(f"  Error at 1ns: {best['error_at_1ns_lsb4']:.3f} LSB/4")
            if best['pass']:
                print(f"  ✅ SPEC ACHIEVED!")
            else:
                print(f"  ❌ Spec not achieved, but best so far")

if __name__ == "__main__":
    main()
