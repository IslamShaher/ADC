#!/usr/bin/env python3
"""
Run tb_vco_supply_pushing: measure Kvdd = df/dVdd. Spec: Kvdd < 50 MHz/V.

Uses PSS (tb_vco_supply_pushing_pss.scs): run transient first to get f_est at each Vdd,
then run PSS with fund=f_est for steady-state. Kvdd = slope of f(Vdd).
(Pure PSS with fixed fund=10G doesn't compute f; transient-derived fund gives correct f.)
"""
import subprocess
import numpy as np
from pathlib import Path

VM, PW, U, OPT = "192.168.1.11", "elc411", "root", "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO"
ROOT = Path(__file__).resolve().parents[2]
VCO_ROOT = ROOT / "VCO"
TB_TRAN = "tb_vco_supply_pushing"
TB_PSS = "tb_vco_supply_pushing_pss"

def run_cmd(cmd, timeout=600):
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
        return None, None, None
    t = np.array(sigs.get('time', []))
    vp = np.array(sigs.get('voutp', []))
    vn = np.array(sigs.get('voutn', []))
    n = min(len(t), len(vp), len(vn))
    if n < 50: return None, None, None
    return t[:n], vp[:n], vn[:n]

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

def run_transient_at_vdd(vdd):
    """Run transient, return f from FFT."""
    tb = (VCO_ROOT / "testbench" / "netlists" / f"{TB_TRAN}.scs").read_text()
    tb = tb.replace("VDD (vdd 0) vsource dc=1.2 type=dc", f"VDD (vdd 0) vsource dc={vdd} type=dc")
    tmp = VCO_ROOT / "testbench" / "netlists" / f"{TB_TRAN}_vdd.scs"
    tmp.write_text(tb)
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists"', 30)
    run_cmd(f'pscp -pw {PW} {OPT} "{VCO_ROOT}/schematic/VCO_schematic.scs" {U}@{VM}:{VM_DIR}/schematic/', 30)
    run_cmd(f'pscp -pw {PW} {OPT} "{tmp}" {U}@{VM}:{VM_DIR}/testbench/netlists/{TB_TRAN}.scs', 30)
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii {TB_TRAN}.scs 2>&1 | tail -5"', 300)
    ud = VCO_ROOT / "testbench" / "results" / "tb_vco_supply_pushing" / f"vdd_{int(vdd*1000)}"
    ud.mkdir(parents=True, exist_ok=True)
    run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/{TB_TRAN}.raw "{ud}/" 2>nul', 60)
    for p in ud.rglob("tran.tran"):
        t, vp, vn = parse_tran(str(p))
        return freq_hz(t, vp, vn)
    return None

def run_pss_at_vdd(vdd, fund_ghz):
    """Run PSS with fund=fund_ghz, return f from pss.td.pss fundamental (or fund_ghz as fallback)."""
    tb = (VCO_ROOT / "testbench" / "netlists" / f"{TB_PSS}.scs").read_text()
    tb = tb.replace("VDD (vdd 0) vsource dc=1.2 type=dc", f"VDD (vdd 0) vsource dc={vdd} type=dc")
    tb = tb.replace("fund=10G", f"fund={fund_ghz}G")
    tmp = VCO_ROOT / "testbench" / "netlists" / f"{TB_PSS}_vdd.scs"
    tmp.write_text(tb)
    run_cmd(f'pscp -pw {PW} {OPT} "{tmp}" {U}@{VM}:{VM_DIR}/testbench/netlists/{TB_PSS}.scs', 30)
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; timeout 600 spectre -format psfascii {TB_PSS}.scs 2>&1 | tail -8"', 650)
    ud = VCO_ROOT / "testbench" / "results" / "tb_vco_supply_pushing" / f"pss_vdd_{int(vdd*1000)}"
    ud.mkdir(parents=True, exist_ok=True)
    run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/{TB_PSS}.raw "{ud}/" 2>nul', 60)
    for p in ud.rglob("pss.td.pss"):
        with open(p, encoding="utf-8") as f:
            for line in f:
                if '"fundamental"' in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        try:
                            return float(parts[-1])
                        except ValueError:
                            pass
    return fund_ghz * 1e9  # fallback

def run_sim_at_vdd(vdd, use_pss=True):
    """Transient for f_est, then PSS with that fund for steady-state f. Return f (Hz)."""
    f_tran = run_transient_at_vdd(vdd)
    if f_tran is None:
        return None
    fund_ghz = f_tran / 1e9
    if use_pss:
        f_pss = run_pss_at_vdd(vdd, fund_ghz)
        return f_pss  # PSS uses fund=f_tran, converges to steady state
    return f_tran

def main():
    vdd_vals = [1.08, 1.20, 1.32]  # Min, nominal, max for Kvdd
    freqs = []
    use_pss = True  # Transient->PSS for steady-state accuracy
    for vdd in vdd_vals:
        print(f"  VDD={vdd} V...", end=" ")
        f = run_sim_at_vdd(vdd, use_pss=use_pss)
        if f:
            freqs.append((vdd, f/1e9))
            print(f"{f/1e9:.3f} GHz")
        else:
            print("failed")
    if len(freqs) < 2:
        print("Insufficient data for Kvdd")
        return
    vdd_arr = np.array([x[0] for x in freqs])
    f_arr = np.array([x[1] for x in freqs])
    kvdd = np.polyfit(vdd_arr, f_arr, 1)[0]  # GHz/V -> MHz/V = *1000
    kvdd_mhz = kvdd * 1000
    print(f"\nKvdd = {kvdd_mhz:.1f} MHz/V")
    spec_ok = abs(kvdd_mhz) < 50
    print("SPEC ACHIEVED" if spec_ok else "SPEC NOT ACHIEVED (target < 50 MHz/V)")

if __name__ == "__main__":
    main()
