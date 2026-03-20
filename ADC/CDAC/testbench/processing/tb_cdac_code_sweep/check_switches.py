#!/usr/bin/env python3
"""Check switch operation from simulation results"""

import os
import re
import sys
import json
import time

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

def check_switch_operation(result_file):
    """Check if switches are working by examining switch node voltages"""
    if not os.path.exists(result_file):
        print(f"File not found: {result_file}")
        return
    
    with open(result_file, 'r') as f:
        content = f.read()
    
    # Extract voltages
    times = [float(x) for x in re.findall(r'"time"\s+([\d.eE+-]+)', content)]
    vmsb_ctrl = [float(x) for x in re.findall(r'"vmsb_ctrl"\s+([\d.eE+-]+)', content)]
    vlsb_ctrl = [float(x) for x in re.findall(r'"vlsb_ctrl"\s+([\d.eE+-]+)', content)]
    vmsb_p_sw = [float(x) for x in re.findall(r'"vmsb_p_sw"\s+([\d.eE+-]+)', content)]
    vlsb_p_sw = [float(x) for x in re.findall(r'"vlsb_p_sw"\s+([\d.eE+-]+)', content)]
    voutp = [float(x) for x in re.findall(r'"voutp"\s+([\d.eE+-]+)', content)]
    voutn = [float(x) for x in re.findall(r'"voutn"\s+([\d.eE+-]+)', content)]
    vcmp_p = [float(x) for x in re.findall(r'"vcmp_p_lsb"\s+([\d.eE+-]+)', content)]
    vcmp_n = [float(x) for x in re.findall(r'"vcmp_n_lsb"\s+([\d.eE+-]+)', content)]
    vrefp = [float(x) for x in re.findall(r'"vrefp"\s+([\d.eE+-]+)', content)]
    vrefn = [float(x) for x in re.findall(r'"vrefn"\s+([\d.eE+-]+)', content)]
    vcm = [float(x) for x in re.findall(r'"vcm"\s+([\d.eE+-]+)', content)]
    
    if len(times) == 0:
        print("No data found")
        return

    # Identify the control "step" time index (first time vmsb_ctrl crosses ~0.5V)
    step_idx = None
    if vmsb_ctrl and times and len(vmsb_ctrl) == len(times):
        for i in range(1, len(vmsb_ctrl)):
            if vmsb_ctrl[i-1] < 0.5 and vmsb_ctrl[i] >= 0.5:
                step_idx = i
                break
    if step_idx is None and vlsb_ctrl and times and len(vlsb_ctrl) == len(times):
        for i in range(1, len(vlsb_ctrl)):
            if vlsb_ctrl[i-1] < 0.5 and vlsb_ctrl[i] >= 0.5:
                step_idx = i
                break
    t_step_s = times[step_idx] if step_idx is not None else None
    # sample 200ps after detected step (nearest index)
    after_idx = None
    if t_step_s is not None:
        target_t = t_step_s + 200e-12
        # find nearest index
        best = None
        for i, t in enumerate(times):
            dt = abs(t - target_t)
            if best is None or dt < best[0]:
                best = (dt, i)
        after_idx = best[1] if best else None

    # Debug: persist final values (runtime evidence for switch node levels)
    _dbg(
        hypothesisId="H4",
        location="check_switches.py:check_switch_operation",
        message="Final extracted node voltages",
        data={
            "result_file": result_file,
            "n_time": len(times),
            "t_final_s": times[-1] if times else None,
            "t_step_s_detected": t_step_s,
            "idx_step": step_idx,
            "idx_after_200ps": after_idx,
            "vrefp_final": vrefp[-1] if vrefp else None,
            "vrefn_final": vrefn[-1] if vrefn else None,
            "vcm_final": vcm[-1] if vcm else None,
            "vmsb_ctrl_final": vmsb_ctrl[-1] if vmsb_ctrl else None,
            "vlsb_ctrl_final": vlsb_ctrl[-1] if vlsb_ctrl else None,
            "vmsb_p_sw_final": vmsb_p_sw[-1] if vmsb_p_sw else None,
            "vlsb_p_sw_final": vlsb_p_sw[-1] if vlsb_p_sw else None,
            "vcmp_p_final": vcmp_p[-1] if vcmp_p else None,
            "vcmp_n_final": vcmp_n[-1] if vcmp_n else None,
            "vmsb_p_sw_at_step": vmsb_p_sw[step_idx] if (step_idx is not None and vmsb_p_sw and len(vmsb_p_sw) > step_idx) else None,
            "vmsb_p_sw_200ps_after": vmsb_p_sw[after_idx] if (after_idx is not None and vmsb_p_sw and len(vmsb_p_sw) > after_idx) else None,
            "vlsb_p_sw_at_step": vlsb_p_sw[step_idx] if (step_idx is not None and vlsb_p_sw and len(vlsb_p_sw) > step_idx) else None,
            "vlsb_p_sw_200ps_after": vlsb_p_sw[after_idx] if (after_idx is not None and vlsb_p_sw and len(vlsb_p_sw) > after_idx) else None,
        },
    )
    
    print("="*70)
    print("Switch Operation Check")
    print("="*70)
    print(f"Time points: {len(times)}")
    print(f"Final time: {times[-1]*1e9:.3f} ns")
    print()
    
    if vmsb_ctrl:
        print(f"vmsb_ctrl: {vmsb_ctrl[-1]:.3f} V (should be 0.0 or 1.0)")
    if vlsb_ctrl:
        print(f"vlsb_ctrl: {vlsb_ctrl[-1]:.3f} V (should be 0.0 or 1.0)")
    print()
    
    if vmsb_p_sw:
        print(f"vmsb_p_sw: {vmsb_p_sw[-1]:.3f} V")
        if vmsb_ctrl:
            if vmsb_ctrl[-1] > 0.5:
                print("  → Should be ~1.0V (connected to Vrefp via SW_MSB_P_HI)")
            else:
                print("  → Should be ~0.0V (connected to Vrefn via SW_MSB_P_LO)")
    
    if vlsb_p_sw:
        print(f"vlsb_p_sw: {vlsb_p_sw[-1]:.3f} V")
        if vlsb_ctrl:
            if vlsb_ctrl[-1] > 0.5:
                print("  → Should be ~1.0V (connected to Vrefp via SW_LSB_P_HI)")
            else:
                print("  → Should be ~0.5V (connected to Vcm via SW_LSB_P_LO)")
    print()
    
    if voutp and voutn:
        print(f"voutp: {voutp[-1]:.3f} V")
        print(f"voutn: {voutn[-1]:.3f} V")
    
    if vcmp_p and vcmp_n:
        vdiff = (vcmp_p[-1] - vcmp_n[-1]) * 1e3
        print(f"vcmp_p_lsb: {vcmp_p[-1]:.3f} V")
        print(f"vcmp_n_lsb: {vcmp_n[-1]:.3f} V")
        print(f"Vdiff: {vdiff:.3f} mV")
    
    print()
    print("="*70)
    print("Diagnosis:")
    print("="*70)
    
    if vmsb_ctrl and vmsb_p_sw:
        if vmsb_ctrl[-1] > 0.5 and vmsb_p_sw[-1] < 0.9:
            print("⚠ MSB switch NOT working: vmsb_ctrl=HIGH but vmsb_p_sw is not ~1.0V")
        elif vmsb_ctrl[-1] < 0.5 and vmsb_p_sw[-1] > 0.1:
            print("⚠ MSB switch NOT working: vmsb_ctrl=LOW but vmsb_p_sw is not ~0.0V")
        else:
            print("✓ MSB switch appears to be working")
    
    if vlsb_ctrl and vlsb_p_sw:
        if vlsb_ctrl[-1] > 0.5 and vlsb_p_sw[-1] < 0.9:
            print("⚠ LSB switch NOT working: vlsb_ctrl=HIGH but vlsb_p_sw is not ~1.0V")
        elif vlsb_ctrl[-1] < 0.5 and (vlsb_p_sw[-1] < 0.4 or vlsb_p_sw[-1] > 0.6):
            print("⚠ LSB switch NOT working: vlsb_ctrl=LOW but vlsb_p_sw is not ~0.5V (Vcm)")
        else:
            print("✓ LSB switch appears to be working")

if __name__ == '__main__':
    if len(sys.argv) > 1:
        result_file = sys.argv[1]
    else:
        # Default to code 1024
        script_dir = os.path.dirname(os.path.abspath(__file__))
        result_file = os.path.join(script_dir, '../../results/tb_cdac_code_1024/tb_cdac_code_1024.raw/tran.tran')
    
    check_switch_operation(result_file)
