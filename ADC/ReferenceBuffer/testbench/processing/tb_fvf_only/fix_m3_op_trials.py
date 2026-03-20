#!/usr/bin/env python3
"""
Systematic trials to fix M3 OP (gm/gds < 10).
Runs at least 10 trials with different parameter combinations.
"""
import sys
import subprocess
from pathlib import Path
import re

# Calculate paths correctly
# File is at: ADC/ReferenceBuffer/testbench/processing/tb_fvf_only/fix_m3_op_trials.py
# Scripts are at: ADC/scripts/automate_ADC_simulation.py
# Go up 5 levels: tb_fvf_only -> processing -> testbench -> ReferenceBuffer -> ADC
# Then go to workspace root and access ADC/scripts
ADC_DIR = Path(__file__).parent.parent.parent.parent.parent  # Gets to ADC
WORKSPACE_ROOT = ADC_DIR.parent  # Gets to workspace root
SCRIPTS_DIR = WORKSPACE_ROOT / "ADC" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
from automate_ADC_simulation import run_simulation

# BASE_DIR is workspace root for other paths
BASE_DIR = WORKSPACE_ROOT

# Use local parse function
def parse_psf_ascii_dc(file_path):
    """Parse PSF ASCII format DC results"""
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    # Find VALUE section
    in_value = False
    sweep_data = []
    
    for line in lines:
        line_stripped = line.strip()
        if line_stripped == "VALUE":
            in_value = True
            continue
        if in_value and line_stripped == "END":
            break
        if in_value:
            sweep_data.append(line_stripped)
    
    # Parse sweep points
    sweep_points = []
    current_point = {}
    
    for line in sweep_data:
        if line.startswith('"dc"'):
            if current_point:
                sweep_points.append(current_point)
            parts = line.split()
            if len(parts) >= 2:
                try:
                    dc_value = float(parts[1])
                    current_point = {'dc': dc_value}
                except ValueError:
                    continue
        elif line.startswith('"'):
            # Handle both device parameters (with ':') and node voltages (without ':')
            parts = line.split()
            if len(parts) >= 2:
                param_name = parts[0].strip('"')
                try:
                    value = float(parts[1])
                    current_point[param_name] = value
                except (ValueError, IndexError):
                    continue
    
    if current_point:
        sweep_points.append(current_point)
    
    return sweep_points

FVF_CIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "fvf_only.cir"
TB_FVF_ONLY = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
RESULTS_DIR = BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only"
VM_IP = "192.168.1.5"

def update_fvf_params(w_pmos, l_pmos, ibias, w_m3, l_m3):
    """Update fvf_only.cir with new parameters"""
    content = FVF_CIR.read_text()
    content = re.sub(r'parameters w_pmos=[\d.]+[mun]?', f'parameters w_pmos={w_pmos}', content)
    content = re.sub(r'l_pmos=[\d.]+[mun]?', f'l_pmos={l_pmos}', content)
    content = re.sub(r'ibias=[\d.]+[mun]?', f'ibias={ibias}', content)
    content = re.sub(r'w_m3=[\d.]+[mun]?', f'w_m3={w_m3}', content)
    content = re.sub(r'l_m3=[\d.]+[mun]?', f'l_m3={l_m3}', content)
    FVF_CIR.write_text(content)

def update_tb_params(w_pmos, l_pmos, ibias, w_m3, l_m3):
    """Update tb_fvf_only.scs with new parameters"""
    content = TB_FVF_ONLY.read_text()
    content = re.sub(r'parameters w_pmos=[\d.]+[mun]?', f'parameters w_pmos={w_pmos}', content)
    content = re.sub(r'l_pmos=[\d.]+[mun]?', f'l_pmos={l_pmos}', content)
    content = re.sub(r'ibias=[\d.]+[mun]?', f'ibias={ibias}', content)
    content = re.sub(r'w_m3=[\d.]+[mun]?', f'w_m3={w_m3}', content)
    content = re.sub(r'l_m3=[\d.]+[mun]?', f'l_m3={l_m3}', content)
    TB_FVF_ONLY.write_text(content)

def extract_m3_op(results_dir):
    """Extract M3 operating point from DC analysis"""
    try:
        # Try to find operating point from DC sweep at VIN=0.06V
        dc_file = results_dir / "tb_fvf_only.raw" / "dc.dc"
        if not dc_file.exists():
            return None, None, None, None
        
        sweep_points = parse_psf_ascii_dc(dc_file)
        if not sweep_points:
            return None, None, None, None
        
        # Find point closest to VIN=0.06V
        target_vin = 0.06
        closest = None
        min_diff = float('inf')
        
        for point in sweep_points:
            vin = point.get('vin', point.get('dc', 0))
            if vin is None:
                continue
            diff = abs(vin - target_vin)
            if diff < min_diff:
                min_diff = diff
                closest = point
        
        if closest is None:
            return None, None, None, None
        
        # Extract M3 parameters from DC sweep (saved as XFVF.M3:gm, etc.)
        vout = closest.get('vout', 0)
        m3_gm = closest.get('XFVF.M3:gm')
        m3_gds = closest.get('XFVF.M3:gds')
        m3_vds = closest.get('XFVF.M3:vds')
        m3_vdsat = closest.get('XFVF.M3:vdsat')
        
        if m3_gm is not None and m3_gds is not None and m3_gds != 0:
            m3_gm_gds = abs(m3_gm / m3_gds)
        else:
            m3_gm_gds = None
        
        return m3_gm_gds, m3_vds, m3_vdsat, vout
    
    except Exception as e:
        print(f"Error extracting M3 OP: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None, None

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
        # Import helper functions
        from automate_ADC_simulation import run_command, VM_HOST, VM_PASSWORD, SSH_OPTS
        
        # Copy subcircuit to VM
        vm_subcircuit = f"/tmp/{FVF_CIR.name}"
        cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{FVF_CIR.absolute()}" {VM_HOST}:{vm_subcircuit}'
        success1, _ = run_command(cmd, f"Copying {FVF_CIR.name}", timeout=60)
        if not success1:
            print(f"❌ Trial {trial_num} failed: Could not copy subcircuit")
            return None
        
        # Copy testbench to VM
        vm_testbench = f"/tmp/{TB_FVF_ONLY.name}"
        cmd = f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{TB_FVF_ONLY.absolute()}" {VM_HOST}:{vm_testbench}'
        success2, _ = run_command(cmd, f"Copying {TB_FVF_ONLY.name}", timeout=60)
        if not success2:
            print(f"❌ Trial {trial_num} failed: Could not copy testbench")
            return None
        
        # Run simulation
        netlist_name = TB_FVF_ONLY.name
        log_file = f"/tmp/{netlist_name}.log"
        results_dir_vm = f"/tmp/{netlist_name.replace('.scs', '.raw')}"
        cmd = f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "cd /tmp && source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true && cadence && timeout 600 spectre -format psfascii {vm_testbench} > {log_file} 2>&1; echo $? > /tmp/sim_status.txt; tail -50 {log_file}"'
        success3, output = run_command(cmd, "Running Spectre simulation", timeout=600)
        
        if not success3:
            print(f"❌ Trial {trial_num} failed: Simulation command failed")
            return None
        
        # Check if simulation completed
        if "spectre completes" not in output.lower() and "completed" not in output.lower():
            # Check if results directory exists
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
    m3_gm_gds, m3_vds, m3_vdsat, vout = extract_m3_op(RESULTS_DIR)
    
    if m3_gm_gds is None:
        print(f"⚠️  Trial {trial_num}: Could not extract M3 OP")
        return None
    
    # Check if M3 is in saturation
    if m3_vds is not None and m3_vdsat is not None:
        # For PMOS: |VDS| > |VDSAT| for saturation
        margin = abs(m3_vds) - abs(m3_vdsat)
        in_sat = margin > 0
    else:
        margin = None
        in_sat = None
    
    result = {
        'trial': trial_num,
        'w_pmos': w_pmos,
        'l_pmos': l_pmos,
        'ibias': ibias,
        'w_m3': w_m3,
        'l_m3': l_m3,
        'm3_gm_gds': m3_gm_gds,
        'm3_vds': m3_vds,
        'm3_vdsat': m3_vdsat,
        'm3_margin': margin,
        'm3_in_sat': in_sat,
        'vout': vout,
        'pass': m3_gm_gds >= 10 and (in_sat if in_sat is not None else True)
    }
    
    # Print result
    print(f"\nResults:")
    print(f"  M3 gm/gds: {m3_gm_gds:.2f} {'✅' if m3_gm_gds >= 10 else '❌'}")
    if m3_vds is not None and m3_vdsat is not None:
        print(f"  M3 VDS: {m3_vds:.4f}V, VDSAT: {m3_vdsat:.4f}V")
        print(f"  M3 Margin: {margin:.4f}V {'✅' if in_sat else '❌'}")
    print(f"  VOUT: {vout:.4f}V {'✅' if vout and 0.67 <= vout <= 0.73 else '❌'}")
    print(f"  Status: {'✅ PASS' if result['pass'] else '❌ FAIL'}")
    
    return result

def main():
    print("="*70)
    print("M3 OP FIX TRIALS - Systematic Parameter Sweep")
    print("="*70)
    print("\nTarget: M3 gm/gds >= 10 (currently 0.00, M3 in triode)")
    print("Current: w_pmos=600u, l_pmos=2.0u, ibias=1.8m, w_m3=800u, l_m3=2.0u")
    
    # Define trial scenarios
    trials = [
        # Trial 1: Decrease ibias (reduce current, may help M3)
        (600, 2.0, 1.5, 800, 2.0),
        
        # Trial 2: Further decrease ibias
        (600, 2.0, 1.2, 800, 2.0),
        
        # Trial 3: Increase l_m3 (reduce gds)
        (600, 2.0, 1.8, 800, 2.5),
        
        # Trial 4: Increase l_m3 more
        (600, 2.0, 1.8, 800, 3.0),
        
        # Trial 5: Decrease ibias + increase l_m3
        (600, 2.0, 1.5, 800, 2.5),
        
        # Trial 6: Decrease ibias + increase l_m3 more
        (600, 2.0, 1.2, 800, 3.0),
        
        # Trial 7: Increase w_m3 (if PDK allows)
        (600, 2.0, 1.8, 900, 2.0),
        
        # Trial 8: Increase w_m3 + l_m3
        (600, 2.0, 1.8, 900, 2.5),
        
        # Trial 9: Decrease w_pmos (change OP point)
        (500, 2.0, 1.8, 800, 2.0),
        
        # Trial 10: Decrease w_pmos + increase l_m3
        (500, 2.0, 1.5, 800, 2.5),
        
        # Trial 11: Increase l_pmos (reduce M2 current)
        (600, 2.5, 1.8, 800, 2.0),
        
        # Trial 12: Increase l_pmos + decrease ibias
        (600, 2.5, 1.5, 800, 2.5),
        
        # Trial 13: Combination: lower w_pmos, lower ibias, longer l_m3
        (500, 2.0, 1.2, 800, 3.0),
        
        # Trial 14: Try larger w_m3 if previous worked
        (600, 2.0, 1.5, 1000, 2.5),
        
        # Trial 15: Conservative: small changes
        (600, 2.0, 1.6, 800, 2.2),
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
                print(f"✅ SUCCESS! Trial {i} achieved M3 gm/gds >= 10")
                print(f"{'='*70}")
                break
    
    # Summary
    print(f"\n{'='*70}")
    print("TRIAL SUMMARY")
    print(f"{'='*70}")
    print(f"{'Trial':<6} {'w_pmos':<8} {'l_pmos':<8} {'ibias':<8} {'w_m3':<8} {'l_m3':<8} {'M3 gm/gds':<12} {'Status':<8}")
    print("-"*70)
    
    for r in results:
        status = "✅ PASS" if r['pass'] else "❌ FAIL"
        print(f"{r['trial']:<6} {r['w_pmos']:<8} {r['l_pmos']:<8} {r['ibias']:<8} {r['w_m3']:<8} {r['l_m3']:<8} {r['m3_gm_gds']:<12.2f} {status:<8}")
    
    # Best result
    if results:
        best = max(results, key=lambda x: x['m3_gm_gds'] if x['m3_gm_gds'] else 0)
        print(f"\nBest result: Trial {best['trial']}")
        print(f"  Parameters: w_pmos={best['w_pmos']}, l_pmos={best['l_pmos']}, ibias={best['ibias']}, w_m3={best['w_m3']}, l_m3={best['l_m3']}")
        print(f"  M3 gm/gds: {best['m3_gm_gds']:.2f}")
        if best['pass']:
            print(f"  ✅ SPEC ACHIEVED!")
        else:
            print(f"  ❌ Spec not achieved, but best so far")

if __name__ == "__main__":
    main()
