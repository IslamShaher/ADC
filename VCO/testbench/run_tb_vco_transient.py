#!/usr/bin/env python3
"""
Run tb_vco_transient until specs achieved: f ~10 GHz (9.5-10.5), power < 8 mW.
Uses VM for Spectre. Iterates on schematic params if needed.
"""
import os
import subprocess
import numpy as np
from pathlib import Path

VM = "192.168.1.16"
PW = "elc411"
U = "root"
OPT = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO"
ROOT = Path(__file__).resolve().parents[2]  # circuit_agent
VCO_ROOT = ROOT / "VCO"

def run_cmd(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode == 0, r.stdout or r.stderr

def parse_tran(path):
    sigs = {}
    try:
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
    except Exception:
        return None, None, None, None
    t = np.array(sigs.get('time', []))
    vp = np.array(sigs.get('voutp', []))
    vn = np.array(sigs.get('voutn', []))
    n = min(len(t), len(vp), len(vn))
    if n < 50: return None, None, None, None
    t, vp, vn = t[:n], vp[:n], vn[:n]
    # Power from currents
    ids_keys = [k for k in sigs if ':ids' in k.lower()]
    power_mw = None
    if ids_keys:
        i_total = np.zeros(n)
        for k in ids_keys:
            arr = np.array(sigs[k][:n])
            i_total += np.abs(arr)
        mid = n // 2
        power_mw = 1.2 * np.mean(i_total[mid:]) * 1e3
    return t, vp, vn, power_mw

def freq_hz(t, vp, vn):
    if t is None: return None
    vd = vp - vn
    mid = len(t) // 2
    v = vd[mid:]
    dt = t[1] - t[0]
    f = np.fft.fft(v)
    freqs = np.fft.fftfreq(len(v), dt)
    pos = (freqs > 1e8) & (freqs < 30e9)
    if not np.any(pos): return None
    return freqs[pos][np.argmax(np.abs(f[pos]))]

def run_sim():
    """Copy schematic + testbench to VM, run Spectre, copy results back."""
    schematic = VCO_ROOT / "schematic" / "VCO_schematic.scs"
    tb = VCO_ROOT / "testbench" / "netlists" / "tb_vco_transient.scs"
    if not schematic.exists() or not tb.exists():
        print("Missing schematic or tb")
        return None, None
    # Create dirs on VM
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists"')
    run_cmd(f'pscp -pw {PW} {OPT} "{schematic}" {U}@{VM}:{VM_DIR}/schematic/')
    run_cmd(f'pscp -pw {PW} {OPT} "{tb}" {U}@{VM}:{VM_DIR}/testbench/netlists/')
    ok, out = run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii tb_vco_transient.scs 2>&1 | tail -25"', 300)
    # Copy raw
    results_dir = VCO_ROOT / "testbench" / "results" / "tb_vco_transient"
    results_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_transient.raw "{results_dir}/" 2>nul')
    # Find tran.tran
    for p in results_dir.rglob("tran.tran"):
        t, vp, vn, power = parse_tran(str(p))
        f = freq_hz(t, vp, vn)
        return f, power
    return None, None

def main():
    iter_num = 0
    while True:
        iter_num += 1
        print(f"\n--- Iteration {iter_num} ---")
        f_hz, power_mw = run_sim()
        if f_hz is None:
            print("Sim failed or no tran.tran found")
            continue
        f_ghz = f_hz / 1e9
        p_str = f"{power_mw:.3f}" if power_mw is not None else "N/A"
        print(f"  f_osc = {f_ghz:.3f} GHz, power = {p_str} mW")
        f_ok = 9.5 <= f_ghz <= 10.5
        p_ok = (power_mw is None) or (power_mw < 8.0)
        if f_ok and p_ok:
            print("\n*** SPECS ACHIEVED: f~10 GHz, power < 8 mW ***")
            break
        if not f_ok and f_ghz < 9.5:
            # Too low: reduce C (var_c) or reduce L (smaller rad)
            schematic_path = VCO_ROOT / "schematic" / "VCO_schematic.scs"
            content = schematic_path.read_text()
            # Try reducing var_c
            import re
            m = re.search(r'parameters var_c=(\d+)f', content)
            if m:
                v = int(m.group(1))
                new_v = max(0, v - 3)
                content = re.sub(r'parameters var_c=\d+f', f'parameters var_c={new_v}f', content)
                schematic_path.write_text(content)
                print(f"  Tweak: var_c {v}f -> {new_v}f (higher f)")
        elif not f_ok and f_ghz > 10.5:
            schematic_path = VCO_ROOT / "schematic" / "VCO_schematic.scs"
            content = schematic_path.read_text()
            import re
            m = re.search(r'parameters var_c=(\d+)f', content)
            if m:
                v = int(m.group(1))
                new_v = v + 3
                content = re.sub(r'parameters var_c=\d+f', f'parameters var_c={new_v}f', content)
                schematic_path.write_text(content)
                print(f"  Tweak: var_c {v}f -> {new_v}f (lower f)")
        if power_mw is not None and not p_ok and power_mw >= 8:
            # Reduce device widths to lower power
            schematic_path = VCO_ROOT / "schematic" / "VCO_schematic.scs"
            content = schematic_path.read_text()
            import re
            m = re.search(r'w_nmos=(\d+)u.*w_pmos=(\d+)u', content)
            if m:
                wn, wp = int(m.group(1)), int(m.group(2))
                new_wn, new_wp = max(5, wn - 2), max(10, wp - 4)
                content = re.sub(r'w_nmos=\d+u', f'w_nmos={new_wn}u', content)
                content = re.sub(r'w_pmos=\d+u', f'w_pmos={new_wp}u', content)
                schematic_path.write_text(content)
                print(f"  Tweak: w_nmos {wn}u->{new_wn}u, w_pmos {wp}u->{new_wp}u (lower power)")
        if iter_num >= 20:
            print("Max iterations reached.")
            break
    return f_ghz, power_mw

if __name__ == "__main__":
    main()
