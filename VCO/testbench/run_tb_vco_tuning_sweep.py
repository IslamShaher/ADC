#!/usr/bin/env python3
"""
Run tb_vco_tuning_sweep: f vs Vctrl, Kvco. Spec: Kvco 50-150 MHz/V.
"""
import subprocess
import numpy as np
from pathlib import Path

VM, PW, U, OPT = "192.168.1.11", "elc411", "root", "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO"
VCO_ROOT = Path(__file__).resolve().parents[1]  # VCO folder

def run_cmd(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode == 0, r.stdout or r.stderr

def parse_tran(path):
    sigs = {}
    with open(path, encoding="utf-8") as f:
        in_v = False
        for line in f:
            s = line.strip()
            if s == "VALUE": in_v = True; continue
            if in_v and s == "END": break
            if not in_v: continue
            p = s.split()
            if len(p) < 2: continue
            try: v = float(p[1])
            except: continue
            k = p[0].strip('"').lower()
            sigs.setdefault(k, []).append(v)
    t = np.array(sigs.get('time', []))
    vp = np.array(sigs.get('voutp', []))
    vn = np.array(sigs.get('voutn', []))
    n = min(len(t), len(vp), len(vn))
    if n < 50: return None, None, None
    return t[:n], vp[:n], vn[:n]

def freq_hz(t, vp, vn):
    vd = vp - vn
    mid = len(t) // 2
    v = vd[mid:]
    dt = t[1] - t[0]
    f = np.fft.fft(v)
    freqs = np.fft.fftfreq(len(v), dt)
    pos = (freqs > 1e8) & (freqs < 30e9)
    if not np.any(pos): return None
    return freqs[pos][np.argmax(np.abs(f[pos]))]

def run_sim_at_vctrl(vctrl):
    tb_content = (VCO_ROOT / "testbench" / "netlists" / "tb_vco_tuning_sweep.scs").read_text()
    tb_content = tb_content.replace("VCTRL (vctrl 0) vsource dc=0.6 type=dc",
                                    f"VCTRL (vctrl 0) vsource dc={vctrl} type=dc")
    tmp = VCO_ROOT / "testbench" / "netlists" / "tb_vco_tuning_sweep_tmp.scs"
    tmp.write_text(tb_content)
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists"')
    run_cmd(f'pscp -pw {PW} {OPT} "{VCO_ROOT}/schematic/VCO_schematic.scs" {U}@{VM}:{VM_DIR}/schematic/')
    run_cmd(f'pscp -pw {PW} {OPT} "{tmp}" {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_tuning_sweep.scs')
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii tb_vco_tuning_sweep.scs 2>&1 | tail -5"', 300)
    results_dir = VCO_ROOT / "testbench" / "results" / "tb_vco_tuning_sweep"
    results_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_tuning_sweep.raw "{results_dir}/" 2>nul')
    for p in results_dir.rglob("tran.tran"):
        t, vp, vn = parse_tran(str(p))
        return freq_hz(t, vp, vn)
    return None

def main():
    vctrl_vals = [0.3, 0.5, 0.6, 0.8, 1.0, 1.2]
    data = []
    for vctrl in vctrl_vals:
        print(f"  Vctrl={vctrl} V...", end=" ")
        f = run_sim_at_vctrl(vctrl)
        if f:
            data.append((vctrl, f/1e9))
            print(f"{f/1e9:.3f} GHz")
        else:
            print("failed")
    if len(data) < 2:
        print("Insufficient data")
        return
    v_arr = np.array([x[0] for x in data])
    f_arr = np.array([x[1] for x in data])
    kvco = np.polyfit(v_arr, f_arr, 1)[0] * 1000  # MHz/V
    print(f"\nKvco = {kvco:.1f} MHz/V; tuning range {f_arr.min():.2f}-{f_arr.max():.2f} GHz")
    spec_ok = 50 <= abs(kvco) <= 150
    print("SPEC ACHIEVED" if spec_ok else "SPEC NOT ACHIEVED (50-150 MHz/V)")

if __name__ == "__main__":
    main()
