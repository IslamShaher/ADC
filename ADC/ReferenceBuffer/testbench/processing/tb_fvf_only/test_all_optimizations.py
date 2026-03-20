#!/usr/bin/env python3
"""
Test all optimization options for FVF circuit
Simplified approach: modify files and run analysis
"""

import subprocess
import sys
from pathlib import Path
import re

# Get script directory
SCRIPT_DIR = Path(__file__).parent
BASE_DIR = SCRIPT_DIR.parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
ANALYZE_SCRIPT = SCRIPT_DIR / "analyze_fvf_op_dc_ac.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"

# Optimization options
OPTIONS = [
    {"name": "Baseline", "l": "0.9u", "w": "180u", "ib": "200u"},
    {"name": "Opt1a_l1.2u", "l": "1.2u", "w": "180u", "ib": "200u"},
    {"name": "Opt1b_l1.5u", "l": "1.5u", "w": "180u", "ib": "200u"},
    {"name": "Opt1c_l2.0u", "l": "2.0u", "w": "180u", "ib": "200u"},
    {"name": "Opt2a_ib300u", "l": "0.9u", "w": "180u", "ib": "300u"},
    {"name": "Opt2b_ib400u", "l": "0.9u", "w": "180u", "ib": "400u"},
    {"name": "Opt3a_w120u", "l": "0.9u", "w": "120u", "ib": "200u"},
    {"name": "Opt3b_w150u", "l": "0.9u", "w": "150u", "ib": "200u"},
    {"name": "Opt3c_w240u", "l": "0.9u", "w": "240u", "ib": "200u"},
    {"name": "Opt5_balanced", "l": "1.2u", "w": "150u", "ib": "200u"},
    {"name": "Opt6_combined", "l": "1.5u", "w": "150u", "ib": "250u"},
]

def update_files(l, w, ib):
    """Update circuit and testbench files"""
    # Update fvf_only.cir
    with open(FVF_CIR, 'r') as f:
        content = f.read()
    
    content = re.sub(r'parameters w_pmos=[\d.]+u l_pmos=[\d.]+u ibias=[\d.]+u', 
                     f'parameters w_pmos={w} l_pmos={l} ibias={ib}',
                     content)
    
    with open(FVF_CIR, 'w') as f:
        f.write(content)
    
    # Update testbench
    with open(TB_SCS, 'r') as f:
        content = f.read()
    
    content = re.sub(r'parameters w_pmos=[\d.]+u l_pmos=[\d.]+u ibias=[\d.]+u',
                     f'parameters w_pmos={w} l_pmos={l} ibias={ib}',
                     content)
    
    with open(TB_SCS, 'w') as f:
        f.write(content)

def run_sim_and_analyze():
    """Run simulation and extract results"""
    # Run simulation
    run_script = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"
    result = subprocess.run([sys.executable, str(run_script)], 
                          capture_output=True, text=True, cwd=BASE_DIR)
    
    if result.returncode != 0:
        return None
    
    # Analyze results
    if not RESULTS_DIR.exists():
        return None
    
    result = subprocess.run([sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
                          capture_output=True, text=True, cwd=SCRIPT_DIR)
    
    return result.stdout

def parse_results(output):
    """Parse analysis output to extract metrics"""
    metrics = {}
    
    # M2 metrics
    m2_match = re.search(r'M2.*?gm/gds\s+=\s+([\d.]+)', output, re.DOTALL)
    if m2_match:
        metrics['M2_gm_gds'] = float(m2_match.group(1))
        metrics['M2_ok'] = metrics['M2_gm_gds'] > 10
    
    m2_margin = re.search(r'M2.*?Margin\s+=\s+([-\d.]+)\s+V', output, re.DOTALL)
    if m2_margin:
        metrics['M2_margin'] = float(m2_margin.group(1))
        metrics['M2_sat'] = metrics['M2_margin'] > 0
    
    m2_gds = re.search(r'M2.*?gds\s+=\s+([\d.]+)\s+μS', output, re.DOTALL)
    if m2_gds:
        metrics['M2_gds'] = float(m2_gds.group(1))
    
    # M3 metrics
    m3_match = re.search(r'M3.*?gm/gds\s+=\s+([\d.]+)', output, re.DOTALL)
    if m3_match:
        metrics['M3_gm_gds'] = float(m3_match.group(1))
        metrics['M3_ok'] = metrics['M3_gm_gds'] > 10
    
    return metrics

def main():
    print("="*70)
    print("FVF Circuit Optimization - Testing All Options")
    print("="*70)
    
    results = []
    
    for i, opt in enumerate(OPTIONS, 1):
        print(f"\n[{i}/{len(OPTIONS)}] Testing {opt['name']}")
        print(f"  l_pmos={opt['l']}, w_pmos={opt['w']}, ibias={opt['ib']}")
        
        # Update files
        update_files(opt['l'], opt['w'], opt['ib'])
        
        # Run simulation and analyze
        print("  Running simulation...")
        output = run_sim_and_analyze()
        
        if output:
            metrics = parse_results(output)
            result = {**opt, **metrics}
            results.append(result)
            
            if metrics.get('M2_gm_gds'):
                status = "✅" if metrics.get('M2_ok') else "❌"
                print(f"  M2 gm/gds: {metrics['M2_gm_gds']:.2f} {status}")
        else:
            print("  ❌ Failed")
            results.append({**opt, 'success': False})
    
    # Generate report
    print("\n" + "="*70)
    print("OPTIMIZATION RESULTS SUMMARY")
    print("="*70)
    
    successful = [r for r in results if r.get('M2_gm_gds')]
    successful.sort(key=lambda x: x.get('M2_gm_gds', 0), reverse=True)
    
    print("\nTop Results (sorted by M2 gm/gds):")
    print("-" * 70)
    print(f"{'Option':<20} {'l_pmos':<8} {'w_pmos':<8} {'ibias':<8} {'M2 gm/gds':<12} {'M2 margin':<12} {'Status':<10}")
    print("-" * 70)
    
    for r in successful:
        status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
        margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
        print(f"{r['name']:<20} {r['l']:<8} {r['w']:<8} {r['ib']:<8} {r['M2_gm_gds']:<12.2f} {margin:<12} {status:<10}")
    
    # Best option
    if successful:
        best = successful[0]
        print(f"\n{'='*70}")
        print("BEST OPTION:")
        print(f"  Name: {best['name']}")
        print(f"  Parameters: l_pmos={best['l']}, w_pmos={best['w']}, ibias={best['ib']}")
        print(f"  M2 gm/gds: {best['M2_gm_gds']:.2f}", end="")
        if best.get('M2_ok'):
            print(" ✅ (TARGET ACHIEVED!)")
        else:
            print(" ❌ (still below 10)")
        if best.get('M2_margin'):
            print(f"  M2 margin: {best['M2_margin']:.4f} V", end="")
            if best.get('M2_sat'):
                print(" ✅ (saturation)")
            else:
                print(" ❌ (triode)")
    
    # Save results
    report_file = SCRIPT_DIR / "OPTIMIZATION_REPORT.md"
    with open(report_file, 'w') as f:
        f.write("# FVF Circuit Optimization Report\n\n")
        f.write("## Summary\n\n")
        f.write(f"Tested {len(OPTIONS)} optimization options.\n\n")
        f.write("## Top Results\n\n")
        f.write("| Option | l_pmos | w_pmos | ibias | M2 gm/gds | M2 margin | Status |\n")
        f.write("|--------|--------|--------|-------|-----------|-----------|--------|\n")
        for r in successful:
            status = "✅ PASS" if r.get('M2_ok') else "❌ FAIL"
            margin = f"{r.get('M2_margin', 0):.4f}" if r.get('M2_margin') else "N/A"
            f.write(f"| {r['name']} | {r['l']} | {r['w']} | {r['ib']} | {r['M2_gm_gds']:.2f} | {margin} | {status} |\n")
        
        if successful:
            best = successful[0]
            f.write(f"\n## Best Option\n\n")
            f.write(f"- **Name**: {best['name']}\n")
            f.write(f"- **Parameters**: l_pmos={best['l']}, w_pmos={best['w']}, ibias={best['ib']}\n")
            f.write(f"- **M2 gm/gds**: {best['M2_gm_gds']:.2f}")
            if best.get('M2_ok'):
                f.write(" ✅ (TARGET ACHIEVED!)\n")
            else:
                f.write(" ❌ (still below 10)\n")
    
    print(f"\n\nFull report saved to: {report_file}")

if __name__ == "__main__":
    main()
