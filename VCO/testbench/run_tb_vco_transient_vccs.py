#!/usr/bin/env python3
"""
Run tb_vco_transient_vccs: VCCS-based VCO for differential swing + large amplitude.
Target: f ~10 GHz, differential swing (voutp - voutn) large, outputs 180° out-of-phase.
Uses VM for Spectre by default. Pass --local to run Spectre locally.
"""
import os
import sys
import subprocess
import numpy as np
from pathlib import Path

VM = "192.168.1.16"
PW = "elc411"
U = "root"
OPT = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO_vccs"
ROOT = Path(__file__).resolve().parents[2]
VCO_ROOT = ROOT / "VCO"
USE_LOCAL = "--local" in sys.argv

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
    return t, vp, vn, None

def freq_hz(t, vp, vn):
    if t is None: return None
    vd = vp - vn
    mid = len(t) // 2
    v = vd[mid:]
    dt = t[1] - t[0]
    f = np.fft.fft(v)
    freqs = np.fft.fftfreq(len(v), dt)
    pos = (freqs > 2e9) & (freqs < 15e9)
    if not np.any(pos): return None
    return freqs[pos][np.argmax(np.abs(f[pos]))]

def amplitude_stats(vp, vn):
    vd = vp - vn
    vcm = (vp + vn) / 2
    diff_pp = np.max(vd) - np.min(vd) if len(vd) else 0
    se_p_pp = np.max(vp) - np.min(vp) if len(vp) else 0
    se_n_pp = np.max(vn) - np.min(vn) if len(vn) else 0
    corr = np.corrcoef(vp, vn)[0, 1] if len(vp) > 1 and np.std(vp) > 1e-9 else 1.0
    return {"diff_pp_v": diff_pp, "se_p_pp_v": se_p_pp, "se_n_pp_v": se_n_pp, "corr": corr}

def run_sim():
    schematic = VCO_ROOT / "schematic" / "VCO_schematic_vccs.scs"
    tb = VCO_ROOT / "testbench" / "netlists" / "tb_vco_transient_vccs.scs"
    va = VCO_ROOT / "veriloga" / "vco_crosscoupled_gm_va.va"
    if not schematic.exists() or not tb.exists() or not va.exists():
        print("Missing schematic, tb, or veriloga")
        return None, None, None
    results_dir = VCO_ROOT / "testbench" / "results" / "tb_vco_transient_vccs"
    results_dir.mkdir(parents=True, exist_ok=True)

    if USE_LOCAL:
        netlist_dir = VCO_ROOT / "testbench" / "netlists"
        ok, out = run_cmd(f'cd "{netlist_dir}"; spectre -format psfascii tb_vco_transient_vccs.scs 2>&1', 300)
        raw_dir = netlist_dir / "tb_vco_transient_vccs.raw"
        if raw_dir.exists():
            import shutil
            for f in raw_dir.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(raw_dir)
                    (results_dir / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(f, results_dir / rel)
    else:
        run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists {VM_DIR}/veriloga"')
        run_cmd(f'pscp -pw {PW} {OPT} "{schematic}" {U}@{VM}:{VM_DIR}/schematic/')
        run_cmd(f'pscp -pw {PW} {OPT} "{tb}" {U}@{VM}:{VM_DIR}/testbench/netlists/')
        run_cmd(f'pscp -pw {PW} {OPT} "{va}" {U}@{VM}:{VM_DIR}/veriloga/')
        ok, out = run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii tb_vco_transient_vccs.scs 2>&1 | tail -40"', 300)
        run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_transient_vccs.raw "{results_dir}/" 2>nul')

    for p in results_dir.rglob("tran.tran"):
        t, vp, vn, _ = parse_tran(str(p))
        f = freq_hz(t, vp, vn)
        stats = amplitude_stats(vp, vn) if vp is not None else {}
        return f, stats, ok
    if not ok and out:
        print(out)
    return None, {}, ok

def main():
    iter_num = 0
    schematic_path = VCO_ROOT / "schematic" / "VCO_schematic_vccs.scs"
    while True:
        iter_num += 1
        print(f"\n--- Iteration {iter_num} ---")
        f_hz, stats, sim_ok = run_sim()
        if f_hz is None:
            print("Sim failed or no tran.tran found")
            if not sim_ok:
                print("Check Spectre log for errors (ahdl_include path, etc.)")
            if iter_num >= 20:
                print("Max iterations reached.")
                break
            continue
        f_ghz = f_hz / 1e9
        diff_pp = stats.get("diff_pp_v", 0) * 1000
        corr = stats.get("corr", 1)
        print(f"  f_osc = {f_ghz:.3f} GHz, diff_pp = {diff_pp:.2f} mV, corr(vp,vn) = {corr:.4f}")
        f_ok = 9.5 <= f_ghz <= 10.5
        diff_ok = diff_pp > 100
        anti_phase = corr < -0.5
        if f_ok and diff_ok and anti_phase:
            print("\n*** TARGET MET: f~10 GHz, large differential swing, 180° out-of-phase ***")
            break
        content = schematic_path.read_text()
        import re
        m = re.search(r'gm=(\d+)m Imax=(\d+)m', content)
        gm_val = int(m.group(1)) if m else 15
        Imax_val = int(m.group(2)) if m else 2
        if not sim_ok or (diff_pp < 50 and corr > 0):
            gm_val = min(30, gm_val + 5)
            content = re.sub(r'gm=\d+m', f'gm={gm_val}m', content)
            content = re.sub(r'Imax=\d+m', f'Imax={Imax_val}m', content)
            schematic_path.write_text(content)
            print(f"  Tweak: gm={gm_val}mS, Imax={Imax_val}mA (boost gain)")
        elif diff_pp < 100:
            Imax_val = min(5, Imax_val + 1)
            content = re.sub(r'Imax=\d+m', f'Imax={Imax_val}m', content)
            schematic_path.write_text(content)
            print(f"  Tweak: Imax={Imax_val}mA (larger swing)")
        elif not f_ok and f_ghz < 9.5:
            m2 = re.search(r'var_c=(\d+)f', content)
            v = int(m2.group(1)) if m2 else 33
            v = max(0, v - 3)
            content = re.sub(r'var_c=\d+f', f'var_c={v}f', content)
            schematic_path.write_text(content)
            print(f"  Tweak: var_c {v}f (higher f)")
        elif not f_ok and f_ghz > 10.5:
            m2 = re.search(r'var_c=(\d+)f', content)
            v = int(m2.group(1)) if m2 else 33
            v += 3
            content = re.sub(r'var_c=\d+f', f'var_c={v}f', content)
            schematic_path.write_text(content)
            print(f"  Tweak: var_c {v}f (lower f)")
        if iter_num >= 20:
            print("Max iterations reached.")
            break
    return f_ghz, stats

if __name__ == "__main__":
    main()
