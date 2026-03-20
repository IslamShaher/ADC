#!/usr/bin/env python3
"""
Optimize FVF circuit for better operating point and DC gain
Properly clears results and updates parameters for each test
"""

import subprocess
import sys
import shutil
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_BASE = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only"
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"

# Comprehensive optimization options focused on OP and DC gain
OPTIMIZATION_OPTIONS = [
    # Baseline
    {"name": "Baseline", "l": "0.9u", "w": "180u", "ib": "200u", "priority": 1},
    
    # Channel length variations (reduce gds)
    {"name": "L1.2u", "l": "1.2u", "w": "180u", "ib": "200u", "priority": 2},
    {"name": "L1.5u", "l": "1.5u", "w": "180u", "ib": "200u", "priority": 2},
    {"name": "L2.0u", "l": "2.0u", "w": "180u", "ib": "200u", "priority": 2},
    {"name": "L2.5u", "l": "2.5u", "w": "180u", "ib": "200u", "priority": 3},
    {"name": "L3.0u", "l": "3.0u", "w": "180u", "ib": "200u", "priority": 3},
    
    # Bias current variations (increase gm, improve VDS)
    {"name": "IB250u", "l": "0.9u", "w": "180u", "ib": "250u", "priority": 2},
    {"name": "IB300u", "l": "0.9u", "w": "180u", "ib": "300u", "priority": 2},
    {"name": "IB400u", "l": "0.9u", "w": "180u", "ib": "400u", "priority": 3},
    {"name": "IB500u", "l": "0.9u", "w": "180u", "ib": "500u", "priority": 3},
    
    # Width variations (balance gm and gds)
    {"name": "W120u", "l": "0.9u", "w": "120u", "ib": "200u", "priority": 2},
    {"name": "W150u", "l": "0.9u", "w": "150u", "ib": "200u", "priority": 2},
    {"name": "W240u", "l": "0.9u", "w": "240u", "ib": "200u", "priority": 3},
    {"name": "W300u", "l": "0.9u", "w": "300u", "ib": "200u", "priority": 3},
    
    # Combined: Long channel + higher current
    {"name": "L1.5u_IB300u", "l": "1.5u", "w": "180u", "ib": "300u", "priority": 1},
    {"name": "L2.0u_IB250u", "l": "2.0u", "w": "180u", "ib": "250u", "priority": 1},
    {"name": "L1.5u_W150u", "l": "1.5u", "w": "150u", "ib": "200u", "priority": 2},
    
    # Extreme: Very long channel
    {"name": "L4.0u", "l": "4.0u", "w": "180u", "ib": "200u", "priority": 3},
    {"name": "L3.0u_IB300u", "l": "3.0u", "w": "180u", "ib": "300u", "priority": 2},
]

def update_params_robust(l, w, ib):
    """Update parameters using line-by-line replacement with verification"""
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and ('w_pmos' in line or 'l_pmos' in line or 'ibias' in line):
            # Replace each parameter individually
            line = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', line)
            line = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', line)
            line = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', line)
        new_lines.append(line)
    
    with open(FVF_CIR, 'w') as f:
        f.writelines(new_lines)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    for line in lines:
        if 'parameters' in line and ('w_pmos' in line or 'l_pmos' in line or 'ibias' in line):
            line = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', line)
            line = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', line)
            line = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', line)
        new_lines.append(line)
    
    with open(TB_SCS, 'w') as f:
        f.writelines(new_lines)
    
    # Verify
    with open(FVF_CIR, 'r') as f:
        content = f.read()
        if f'w_pmos={w}' not in content or f'l_pmos={l}' not in content or f'ibias={ib}' not in content:
            raise ValueError(f"Parameter update failed! Expected w={w}, l={l}, ib={ib}")

def clear_results():
    """Clear results directory completely - but keep the base directory structure"""
    if RESULTS_BASE.exists():
        # Remove only contents, not the directory itself
        for item in RESULTS_BASE.iterdir():
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
    else:
        RESULTS_BASE.mkdir(parents=True, exist_ok=True)

def run_simulation():
    """Run simulation and return (success, stdout, stderr)"""
    result = subprocess.run([sys.executable, str(RUN_SCRIPT)], 
                          capture_output=True, text=True, cwd=BASE_DIR, timeout=600)
    return result.returncode == 0, result.stdout, result.stderr

def extract_metrics_from_output(output):
    """Extract metrics from analysis script output - improved parsing"""
    metrics = {}
    lines = output.split('\n')
    
    # Find M2 section
    m2_start = None
    for i, line in enumerate(lines):
        if "M2 (PMOS Source Follower):" in line or "M2" in line and "PMOS" in line:
            m2_start = i
            break
    
    if m2_start is not None:
        # Parse M2 metrics from the section
        for j in range(m2_start + 1, min(m2_start + 25, len(lines))):
            line = lines[j].strip()
            
            # Skip section headers
            if "---" in line or "M3" in line:
                break
            
            # Parse VDS
            if "VDS" in line and "=" in line and "VDSAT" not in line and "Margin" not in line:
                try:
                    parts = line.split('=')
                    if len(parts) > 1:
                        vds_str = parts[1].strip().split()[0]
                        metrics['M2_VDS'] = float(vds_str)
                except:
                    pass
            
            # Parse VDSAT
            if "VDSAT" in line and "=" in line:
                try:
                    parts = line.split('=')
                    if len(parts) > 1:
                        vdsat_str = parts[1].strip().split()[0]
                        metrics['M2_VDSAT'] = float(vdsat_str)
                except:
                    pass
            
            # Parse Margin
            if "Margin" in line and "=" in line:
                try:
                    parts = line.split('=')
                    if len(parts) > 1:
                        margin_str = parts[1].strip().split()[0]
                        metrics['M2_margin'] = float(margin_str)
                        metrics['M2_sat'] = metrics['M2_margin'] > 0
                except:
                    pass
            
            # Parse gm/gds
            if "gm/gds" in line and "=" in line:
                try:
                    parts = line.split('=')
                    if len(parts) > 1:
                        ratio_str = parts[1].strip().split()[0]
                        metrics['M2_gm_gds'] = float(ratio_str)
                        metrics['M2_ok'] = metrics['M2_gm_gds'] > 10
                except:
                    pass
            
            # Parse gds
            if "gds" in line and "=" in line and "μS" in line and "gm/gds" not in line:
                try:
                    parts = line.split('=')
                    if len(parts) > 1:
                        gds_str = parts[1].strip().split()[0]
                        metrics['M2_gds'] = float(gds_str)
                except:
                    pass
            
            # Parse gm
            if "gm" in line and "=" in line and "μS" in line and "gm/gds" not in line:
                try:
                    parts = line.split('=')
                    if len(parts) > 1:
                        gm_str = parts[1].strip().split()[0]
                        metrics['M2_gm'] = float(gm_str)
                except:
                    pass
    
    # Parse DC gain
    for i, line in enumerate(lines):
        if "DC Transfer:" in line or ("DC gain" in line.lower() and "=" in line):
            for j in range(i, min(i+5, len(lines))):
                if "Gain" in lines[j] and "=" in lines[j]:
                    try:
                        parts = lines[j].split('=')
                        if len(parts) > 1:
                            gain_str = parts[1].strip().split()[0]
                            metrics['DC_gain'] = float(gain_str)
                            break
                    except:
                        pass
    
    return metrics if metrics else None

def extract_metrics():
    """Extract operating point and DC gain metrics"""
    # Try multiple possible result directory structures
    possible_dirs = [
        RESULTS_BASE / "tb_fvf_only.raw",
        RESULTS_BASE / "tb_fvf_only" / "tb_fvf_only.raw",
        RESULTS_BASE / "raw",
        RESULTS_BASE,  # Sometimes results are directly in base
    ]
    
    raw_dir = None
    for pd in possible_dirs:
        if pd.exists():
            # Check for dc.dc file
            dc_file = pd / "dc.dc"
            if dc_file.exists():
                raw_dir = pd
                break
            # Also check subdirectories
            for subdir in pd.iterdir():
                if subdir.is_dir() and (subdir / "dc.dc").exists():
                    raw_dir = subdir
                    break
            if raw_dir:
                break
    
    if not raw_dir:
        # List what actually exists for debugging
        if RESULTS_BASE.exists():
            print(f"  Debug: Results base exists: {RESULTS_BASE}")
            all_files = list(RESULTS_BASE.rglob("*"))
            if all_files:
                print(f"  Debug: Found {len(all_files)} items")
                for item in all_files[:10]:  # Show first 10
                    print(f"    {item.name} ({'dir' if item.is_dir() else 'file'})")
            else:
                print("  Debug: Results base is empty")
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(raw_dir)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
    
    if result.returncode != 0:
        return None
    
    output = result.stdout
    metrics = {}
    
    # Parse M2 metrics
    lines = output.split('\n')
    for i, line in enumerate(lines):
        if "M2 (PMOS Source Follower):" in line:
            for j in range(i+1, min(i+20, len(lines))):
                if "VDS" in lines[j] and "=" in lines[j] and "VDSAT" not in lines[j]:
                    try:
                        vds = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_VDS'] = vds
                    except:
                        pass
                if "VDSAT" in lines[j] and "=" in lines[j]:
                    try:
                        vdsat = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_VDSAT'] = vdsat
                    except:
                        pass
                if "Margin" in lines[j] and "=" in lines[j]:
                    try:
                        margin = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_margin'] = margin
                        metrics['M2_sat'] = margin > 0
                    except:
                        pass
                if "gm/gds" in lines[j] and "=" in lines[j]:
                    try:
                        ratio = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_gm_gds'] = ratio
                        metrics['M2_ok'] = ratio > 10
                    except:
                        pass
                if "gds" in lines[j] and "μS" in lines[j] and "gm/gds" not in lines[j]:
                    try:
                        gds = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_gds'] = gds
                    except:
                        pass
                if "gm" in lines[j] and "μS" in lines[j] and "gm/gds" not in lines[j]:
                    try:
                        gm = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['M2_gm'] = gm
                    except:
                        pass
        
        # Parse DC gain
        if "DC Transfer:" in line or "DC gain" in line.lower():
            for j in range(i, min(i+5, len(lines))):
                if "Gain" in lines[j] and "=" in lines[j]:
                    try:
                        gain = float(lines[j].split('=')[1].strip().split()[0])
                        metrics['DC_gain'] = gain
                    except:
                        pass
    
    return metrics if metrics else None

def main():
    print("="*70)
    print("FVF Circuit Optimization - Operating Point & DC Gain")
    print("="*70)
    print(f"\nTesting {len(OPTIMIZATION_OPTIONS)} optimization options...")
    print("Each test will:")
    print("  1. Clear old results")
    print("  2. Update parameters")
    print("  3. Run fresh simulation")
    print("  4. Extract metrics")
    print()
    
    # Sort by priority (lower = higher priority)
    options_sorted = sorted(OPTIMIZATION_OPTIONS, key=lambda x: x['priority'])
    
    results = []
    
    for i, opt in enumerate(options_sorted, 1):
        print(f"\n[{i}/{len(options_sorted)}] Testing {opt['name']}")
        print(f"  Parameters: l={opt['l']}, w={opt['w']}, ib={opt['ib']}")
        
        try:
            # Update parameters
            update_params_robust(opt['l'], opt['w'], opt['ib'])
            print("  ✓ Parameters updated")
        except Exception as e:
            print(f"  ❌ Parameter update failed: {e}")
            results.append({**opt, 'error': str(e)})
            continue
        
        # Clear old results
        clear_results()
        print("  ✓ Results cleared")
        
        # Run simulation
        print("  Running simulation (this may take 1-2 minutes)...")
        sim_success, sim_output, sim_stderr = run_simulation()
        if not sim_success:
            print("  ❌ Simulation failed")
            results.append({**opt, 'success': False})
            continue
        print("  ✓ Simulation completed")
        
        # Extract metrics from simulation output first (run_fvf_simulation.py already runs analysis)
        print("  Extracting metrics from simulation output...")
        metrics = extract_metrics_from_output(sim_output)
        
        # Also try from stderr (sometimes output goes there)
        if not metrics:
            metrics = extract_metrics_from_output(sim_stderr)
        
        # If not in output, wait and check results directory
        if not metrics:
            import time
            print("  Waiting for results to be copied...")
            time.sleep(5)  # Wait for file copy
            
            # Check for results in expected location (run_fvf_simulation.py copies to results_dir / testbench.stem.raw)
            possible_dirs = [
                RESULTS_BASE / "tb_fvf_only.raw",
                RESULTS_BASE / "tb_fvf_only" / "tb_fvf_only.raw",
                BASE_DIR / "ADC" / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw",
            ]
            
            raw_dir = None
            for pd in possible_dirs:
                if pd.exists() and (pd / "dc.dc").exists():
                    raw_dir = pd
                    print(f"  ✓ Found results at: {raw_dir}")
                    break
            
            # If found, analyze
            if raw_dir:
                print("  Analyzing results...")
                result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(raw_dir)],
                                      capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
                if result.returncode == 0:
                    metrics = extract_metrics_from_output(result.stdout)
                    if metrics:
                        print(f"  ✓ Metrics extracted from results directory")
            
            # Last resort: search for any dc.dc file
            if not metrics and RESULTS_BASE.exists():
                print("  Searching for results files...")
                for item in RESULTS_BASE.rglob("dc.dc"):
                    raw_dir = item.parent
                    print(f"  Found dc.dc at: {raw_dir}, analyzing...")
                    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(raw_dir)],
                                          capture_output=True, text=True, cwd=SCRIPT_DIR, timeout=60)
                    if result.returncode == 0:
                        metrics = extract_metrics_from_output(result.stdout)
                        if metrics:
                            print(f"  ✓ Metrics extracted from {raw_dir}")
                            break
        
        if metrics:
            result = {**opt, **metrics}
            results.append(result)
            
            # Print key metrics
            if metrics.get('M2_gm_gds'):
                status = "✅" if metrics.get('M2_ok') else "❌"
                print(f"  M2 gm/gds: {metrics['M2_gm_gds']:.2f} {status}")
            if metrics.get('M2_margin'):
                sat_status = "✅" if metrics.get('M2_sat') else "❌"
                print(f"  M2 margin: {metrics['M2_margin']:.4f} V {sat_status}")
            if metrics.get('DC_gain'):
                print(f"  DC gain: {metrics['DC_gain']:.4f} V/V")
        else:
            print("  ❌ Could not extract metrics")
            results.append({**opt, 'success': False})
    
    # Generate comprehensive report
    print("\n" + "="*70)
    print("OPTIMIZATION RESULTS SUMMARY")
    print("="*70)
    
    successful = [r for r in results if r.get('M2_gm_gds') is not None]
    
    if successful:
        # Sort by M2_gm_gds (descending)
        successful.sort(key=lambda x: x.get('M2_gm_gds', 0), reverse=True)
        
        print(f"\n{'Option':<20} {'l':<8} {'w':<8} {'ib':<8} {'gm/gds':<10} {'margin':<10} {'DC gain':<10} {'Status':<10}")
        print("-" * 90)
        
        for r in successful:
            status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
            margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
            dc_gain = f"{r.get('DC_gain', 0):.4f}" if r.get('DC_gain') else "N/A"
            print(f"{r['name']:<20} {r['l']:<8} {r['w']:<8} {r['ib']:<8} {r['M2_gm_gds']:<10.2f} {margin:<10} {dc_gain:<10} {status:<10}")
        
        # Best options
        print("\n" + "="*70)
        print("BEST OPTIONS")
        print("="*70)
        
        # Best gm/gds
        best_gm_gds = successful[0]
        print(f"\n1. Best M2 gm/gds: {best_gm_gds['name']}")
        print(f"   Parameters: l={best_gm_gds['l']}, w={best_gm_gds['w']}, ib={best_gm_gds['ib']}")
        print(f"   M2 gm/gds: {best_gm_gds['M2_gm_gds']:.2f}", end="")
        if best_gm_gds.get('M2_ok'):
            print(" ✅ (TARGET ACHIEVED!)")
        else:
            print(" ❌ (target: > 10)")
        if best_gm_gds.get('M2_margin'):
            print(f"   M2 margin: {best_gm_gds['M2_margin']:.4f} V", end="")
            if best_gm_gds.get('M2_sat'):
                print(" ✅ (saturation)")
            else:
                print(" ❌ (triode)")
        
        # Best DC gain
        dc_gain_results = [r for r in successful if r.get('DC_gain')]
        if dc_gain_results:
            dc_gain_results.sort(key=lambda x: x.get('DC_gain', 0), reverse=True)
            best_dc = dc_gain_results[0]
            print(f"\n2. Best DC gain: {best_dc['name']}")
            print(f"   Parameters: l={best_dc['l']}, w={best_dc['w']}, ib={best_dc['ib']}")
            print(f"   DC gain: {best_dc['DC_gain']:.4f} V/V")
        
        # Check if values actually differ
        gm_gds_values = [r['M2_gm_gds'] for r in successful]
        unique_values = len(set([round(v, 2) for v in gm_gds_values]))
        
        if unique_values == 1:
            print(f"\n⚠️  NOTE: All gm/gds values are similar ({gm_gds_values[0]:.2f})")
            print("   This suggests a fundamental topology limitation")
        else:
            print(f"\n✓ Values vary - optimization is working!")
            print(f"   Range: {min(gm_gds_values):.2f} to {max(gm_gds_values):.2f}")
    
    # Save detailed report
    report_file = SCRIPT_DIR / "OPTIMIZATION_RESULTS_DETAILED.md"
    with open(report_file, 'w') as f:
        f.write("# FVF Optimization Results - Detailed Report\n\n")
        f.write(f"Tested {len(OPTIMIZATION_OPTIONS)} optimization options.\n\n")
        f.write("## All Results\n\n")
        f.write("| Option | l | w | ib | M2 gm/gds | M2 margin | DC gain | Status |\n")
        f.write("|--------|---|---|----|-----------|-----------|---------|--------|\n")
        for r in successful:
            status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
            margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
            dc_gain = f"{r.get('DC_gain', 0):.4f}" if r.get('DC_gain') else "N/A"
            f.write(f"| {r['name']} | {r['l']} | {r['w']} | {r['ib']} | {r['M2_gm_gds']:.2f} | {margin} | {dc_gain} | {status} |\n")
    
    print(f"\n\nDetailed report saved to: {report_file}")
    
    return results

if __name__ == "__main__":
    main()
