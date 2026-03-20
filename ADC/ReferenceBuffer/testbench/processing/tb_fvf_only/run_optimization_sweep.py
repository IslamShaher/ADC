#!/usr/bin/env python3
"""
Systematically test all optimization options for FVF circuit
Generate report with best options
"""

import subprocess
import sys
from pathlib import Path
import json
import time

# Base directory
BASE_DIR = Path(__file__).parent.parent.parent.parent
FVF_CIR = BASE_DIR / "ReferenceBuffer" / "fvf_only.cir"
TB_SCS = BASE_DIR / "ReferenceBuffer" / "testbench" / "netlists" / "tb_fvf_only.scs"
RUN_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "run_fvf_simulation.py"
ANALYZE_SCRIPT = BASE_DIR / "ReferenceBuffer" / "testbench" / "processing" / "tb_fvf_only" / "analyze_fvf_op_dc_ac.py"
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"

# Optimization options to test
OPTIMIZATION_OPTIONS = [
    # Option 1: Increase channel length
    {"name": "Opt1a_l1.2u", "l_pmos": "1.2u", "w_pmos": "180u", "ibias": "200u", "same_size": True},
    {"name": "Opt1b_l1.5u", "l_pmos": "1.5u", "w_pmos": "180u", "ibias": "200u", "same_size": True},
    {"name": "Opt1c_l2.0u", "l_pmos": "2.0u", "w_pmos": "180u", "ibias": "200u", "same_size": True},
    
    # Option 2: Higher bias current
    {"name": "Opt2a_ib300u", "l_pmos": "0.9u", "w_pmos": "180u", "ibias": "300u", "same_size": True},
    {"name": "Opt2b_ib400u", "l_pmos": "0.9u", "w_pmos": "180u", "ibias": "400u", "same_size": True},
    
    # Option 3: Width variations
    {"name": "Opt3a_w120u", "l_pmos": "0.9u", "w_pmos": "120u", "ibias": "200u", "same_size": True},
    {"name": "Opt3b_w150u", "l_pmos": "0.9u", "w_pmos": "150u", "ibias": "200u", "same_size": True},
    {"name": "Opt3c_w240u", "l_pmos": "0.9u", "w_pmos": "240u", "ibias": "200u", "same_size": True},
    
    # Option 4: Different sizes for M2 and M3 (requires circuit modification)
    # Will handle separately
    
    # Option 5: Balanced approach
    {"name": "Opt5_balanced", "l_pmos": "1.2u", "w_pmos": "150u", "ibias": "200u", "same_size": True},
    
    # Option 6: Combined approach
    {"name": "Opt6_combined", "l_pmos": "1.5u", "w_pmos": "150u", "ibias": "250u", "same_size": True},
]

def update_circuit_file(l_pmos, w_pmos, ibias):
    """Update fvf_only.cir with new parameters"""
    content = f"""// Flipped Voltage Follower (FVF) - Figure 2b from paper
// "A New Low-Voltage CMOS Unity-Gain Buffer"
// ISCAS 2006
//
// CORRECTED Circuit Description:
// - M2: PMOS source follower (Gate=IN, Source=OUT, Drain=node Y)
// - M3: PMOS device (Gate=node Y, Source=OUT, Drain=VDD)
// - Ib: Current source (Y to VSS)
//
// This circuit can source large current but sinking is limited by Ib
//
// Optimized Parameters:
// - pMOS: W/L = {w_pmos}/{l_pmos} μm
// - Bias current: Ib = {ibias}
// - Supply: VDD = 1.5V

simulator lang=spectre

subckt fvf_only vout vin vdd vss
    parameters w_pmos={w_pmos} l_pmos={l_pmos} ibias={ibias}
    
    // M2: PMOS source follower - main amplifying device
    // Gate at VIN, Source at VOUT (output), Drain at node Y
    // This is a source follower configuration
    M2 (vout vin vy vdd) pch l=l_pmos w=w_pmos m=1
    
    // M3: PMOS device - provides feedback/low output resistance
    // Gate at node Y (M2 drain), Source at VDD, Drain at VOUT (output)
    // NOT diode-connected! Gate is driven by node Y
    // For PMOS: Source (higher voltage) at VDD, Drain (lower voltage) at VOUT
    M3 (vout vy vdd vdd) pch l=l_pmos w=w_pmos m=1
    
    // Ib: Current source - sets bias current
    // Provides bias for M2
    // Top terminal at node Y (M2 drain), Bottom at VSS
    IBIAS (vy vss) isource dc=ibias type=dc
    
ends fvf_only
"""
    with open(FVF_CIR, 'w') as f:
        f.write(content)

def update_testbench(l_pmos, w_pmos, ibias):
    """Update tb_fvf_only.scs with new parameters"""
    content = f"""// Testbench for Flipped Voltage Follower (FVF) - Figure 2b
// From: "A New Low-Voltage CMOS Unity-Gain Buffer" (ISCAS 2006)

simulator lang=spectre

// Include PDK models
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmos_25

// Include FVF subcircuit
include "fvf_only.cir"

// Parameters
parameters vdd=1.5 vss=0.0 vin_dc=0.75 vin_ac=1m
parameters w_pmos={w_pmos} l_pmos={l_pmos} ibias={ibias}
parameters cload=18p  // From paper: 18pF including pads and probes

// Supplies
VDD (vdd 0) vsource dc=vdd type=dc
VSS (vss 0) vsource dc=vss type=dc

// Input: DC + AC for small-signal analysis
// Use separate DC and AC sources (workaround for older Spectre)
VIN_DC (vin_dc 0) vsource dc=vin_dc type=dc
VIN_AC (vin_dc vin) vsource type=sine dc=0 ampl=vin_ac freq=1Meg
RIN (vin vin_dc) resistor r=1

// Flipped Voltage Follower
XFVF (vout vin vdd vss) fvf_only \\
    w_pmos=w_pmos l_pmos=l_pmos ibias=ibias

// Load capacitance
C_LOAD (vout 0) capacitor c=cload

// Measurement resistor
R_MEAS (vout 0) resistor r=1Meg

// DC Analysis: Transfer characteristic and operating point
dc dc dev=VIN_DC param=dc start=0.3 stop=1.2 step=0.05

// AC Analysis: Frequency response
ac ac start=1k stop=100Meg dec=100

// Transient Analysis: Step response
tran tran stop=10u

// Save key nodes
save vin vout vy

// Save device operating point parameters for biasing check
// M2: PMOS source follower
save XFVF.M2:vds XFVF.M2:vgs XFVF.M2:vbs XFVF.M2:vdsat XFVF.M2:vsat
save XFVF.M2:gm XFVF.M2:gds XFVF.M2:gmb XFVF.M2:ids
save XFVF.M2:vd XFVF.M2:vs XFVF.M2:vg XFVF.M2:vb

// M3: PMOS device
save XFVF.M3:vds XFVF.M3:vgs XFVF.M3:vbs XFVF.M3:vdsat XFVF.M3:vsat
save XFVF.M3:gm XFVF.M3:gds XFVF.M3:gmb XFVF.M3:ids
save XFVF.M3:vd XFVF.M3:vs XFVF.M3:vg XFVF.M3:vb
"""
    with open(TB_SCS, 'w') as f:
        f.write(content)

def run_simulation():
    """Run simulation using the run script"""
    result = subprocess.run(
        [sys.executable, str(RUN_SCRIPT)],
        capture_output=True,
        text=True,
        cwd=BASE_DIR
    )
    return result.returncode == 0

def extract_results():
    """Extract operating point results"""
    result = subprocess.run(
        [sys.executable, str(ANALYZE_SCRIPT), str(RESULTS_DIR)],
        capture_output=True,
        text=True,
        cwd=BASE_DIR
    )
    
    # Parse output to extract key metrics
    output = result.stdout
    metrics = {}
    
    # Extract M2 metrics
    if "M2 (PMOS Source Follower):" in output:
        lines = output.split('\n')
        for i, line in enumerate(lines):
            if "M2 (PMOS Source Follower):" in line:
                # Parse next few lines
                for j in range(i+1, min(i+20, len(lines))):
                    if "VDS" in lines[j] and "=" in lines[j]:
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
                    if "Margin" in lines[j]:
                        try:
                            margin_str = lines[j].split('=')[1].strip().split()[0]
                            margin = float(margin_str)
                            metrics['M2_margin'] = margin
                            metrics['M2_saturation'] = "✅" in lines[j] or margin > 0
                        except:
                            pass
                    if "gm/gds" in lines[j]:
                        try:
                            ratio_str = lines[j].split('=')[1].strip().split()[0]
                            ratio = float(ratio_str)
                            metrics['M2_gm_gds'] = ratio
                            metrics['M2_gm_gds_ok'] = ratio > 10
                        except:
                            pass
                    if "gds" in lines[j] and "μS" in lines[j]:
                        try:
                            gds_str = lines[j].split('=')[1].strip().split()[0]
                            gds = float(gds_str)
                            metrics['M2_gds'] = gds
                        except:
                            pass
    
    # Extract M3 metrics
    if "M3 (PMOS Device):" in output:
        lines = output.split('\n')
        for i, line in enumerate(lines):
            if "M3 (PMOS Device):" in line:
                for j in range(i+1, min(i+20, len(lines))):
                    if "gm/gds" in lines[j]:
                        try:
                            ratio_str = lines[j].split('=')[1].strip().split()[0]
                            ratio = float(ratio_str)
                            metrics['M3_gm_gds'] = ratio
                            metrics['M3_gm_gds_ok'] = ratio > 10
                        except:
                            pass
    
    return metrics

def main():
    print("="*70)
    print("FVF Circuit Optimization Sweep")
    print("="*70)
    print(f"\nTesting {len(OPTIMIZATION_OPTIONS)} optimization options...\n")
    
    results = []
    
    for i, opt in enumerate(OPTIMIZATION_OPTIONS, 1):
        print(f"\n[{i}/{len(OPTIMIZATION_OPTIONS)}] Testing {opt['name']}")
        print(f"  Parameters: l_pmos={opt['l_pmos']}, w_pmos={opt['w_pmos']}, ibias={opt['ibias']}")
        
        # Update files
        update_circuit_file(opt['l_pmos'], opt['w_pmos'], opt['ibias'])
        update_testbench(opt['l_pmos'], opt['w_pmos'], opt['ibias'])
        
        # Run simulation
        print("  Running simulation...")
        success = run_simulation()
        
        if not success:
            print(f"  ❌ Simulation failed for {opt['name']}")
            results.append({
                'name': opt['name'],
                'success': False,
                **opt
            })
            continue
        
        # Extract results
        print("  Extracting results...")
        metrics = extract_results()
        
        result = {
            'name': opt['name'],
            'success': True,
            **opt,
            **metrics
        }
        results.append(result)
        
        # Print summary
        if metrics.get('M2_gm_gds'):
            print(f"  M2 gm/gds: {metrics['M2_gm_gds']:.2f}", end="")
            if metrics.get('M2_gm_gds_ok'):
                print(" ✅")
            else:
                print(" ❌")
        
        time.sleep(1)  # Brief pause between simulations
    
    # Save results
    results_file = Path(__file__).parent / "optimization_results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    # Generate report
    print("\n" + "="*70)
    print("Optimization Results Summary")
    print("="*70)
    
    # Sort by M2_gm_gds (descending)
    successful = [r for r in results if r.get('success') and r.get('M2_gm_gds')]
    successful.sort(key=lambda x: x.get('M2_gm_gds', 0), reverse=True)
    
    print("\nTop Results (sorted by M2 gm/gds):")
    print("-" * 70)
    for r in successful[:5]:
        print(f"\n{r['name']}:")
        print(f"  Parameters: l={r['l_pmos']}, w={r['w_pmos']}, ibias={r['ibias']}")
        if r.get('M2_gm_gds'):
            print(f"  M2 gm/gds: {r['M2_gm_gds']:.2f}", end="")
            if r.get('M2_gm_gds_ok'):
                print(" ✅ (target achieved!)")
            else:
                print(" ❌")
        if r.get('M2_margin'):
            print(f"  M2 margin: {r['M2_margin']:.4f} V", end="")
            if r.get('M2_saturation'):
                print(" ✅ (saturation)")
            else:
                print(" ❌ (triode)")
        if r.get('M2_gds'):
            print(f"  M2 gds: {r['M2_gds']:.2f} μS")
    
    print(f"\n\nFull results saved to: {results_file}")
    
    return results

if __name__ == "__main__":
    main()
