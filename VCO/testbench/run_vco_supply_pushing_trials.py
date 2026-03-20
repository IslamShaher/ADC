#!/usr/bin/env python3
"""
Run 25+ trials for tb_vco_supply_pushing to achieve Kvdd < 50 MHz/V.
Varies: var_c, w_nmos, w_pmos, rad, l_nr, c_w. Records Kvdd and learnings.
"""
import subprocess
import numpy as np
from pathlib import Path

VM, PW, U, OPT = "192.168.1.11", "elc411", "root", "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO"
ROOT = Path(__file__).resolve().parents[2]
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

def run_sim_at_vdd(vdd, tb_content, trial_id, vdd_idx):
    """Run sim at one Vdd, copy raw to unique subdir to avoid overwrite, return freq."""
    tmp_tb = VCO_ROOT / "testbench" / "netlists" / "tb_vco_supply_pushing_trial.scs"
    mod = tb_content.replace("VDD (vdd 0) vsource dc=1.2 type=dc",
                             f"VDD (vdd 0) vsource dc={vdd} type=dc")
    tmp_tb.write_text(mod)
    run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists"', 30)
    run_cmd(f'pscp -pw {PW} {OPT} "{VCO_ROOT}/schematic/VCO_schematic.scs" {U}@{VM}:{VM_DIR}/schematic/', 30)
    run_cmd(f'pscp -pw {PW} {OPT} "{tmp_tb}" {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_supply_pushing.scs', 30)
    ok, _ = run_cmd(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii tb_vco_supply_pushing.scs 2>&1 | tail -5"', 300)
    # Copy to UNIQUE subdir per (trial, vdd) so we never overwrite between Vdd points
    unique_dir = VCO_ROOT / "testbench" / "results" / "tb_vco_supply_pushing" / f"trial{trial_id}_vdd{int(vdd*100)}"
    unique_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_supply_pushing.raw "{unique_dir}/" 2>nul', 60)
    for p in unique_dir.rglob("tran.tran"):
        t, vp, vn = parse_tran(str(p))
        return freq_hz(t, vp, vn)
    return None

def run_trial(params, trial_id):
    """Build tb with param overrides, run 3 vdd points, return (kvdd_mhz, f_nom_ghz, success)."""
    base_tb = (VCO_ROOT / "testbench" / "netlists" / "tb_vco_supply_pushing.scs").read_text()
    # Add param overrides before include (after the existing parameters line)
    overrides = []
    if "var_c" in params: overrides.append(f"var_c={params['var_c']}f")
    if "w_nmos" in params: overrides.append(f"w_nmos={params['w_nmos']}u")
    if "w_pmos" in params: overrides.append(f"w_pmos={params['w_pmos']}u")
    if "l_nr" in params: overrides.append(f"l_nr={params['l_nr']}")
    if not overrides:
        override_str = ""
    else:
        override_str = " " + " ".join(overrides)
    # Add param overrides to parameters line
    old_params = "parameters vctrl=0.6 vcm=0.4"
    new_params = old_params + override_str
    tb_content = base_tb.replace(old_params, new_params)
    vdd_vals = [1.08, 1.20, 1.32]
    freqs = []
    for vi, vdd in enumerate(vdd_vals):
        f = run_sim_at_vdd(vdd, tb_content, trial_id, vi)
        if f:
            freqs.append((vdd, f / 1e9))
    if len(freqs) < 2:
        return None, None, False
    vdd_arr = np.array([x[0] for x in freqs])
    f_arr = np.array([x[1] for x in freqs])
    kvdd_ghz_v = np.polyfit(vdd_arr, f_arr, 1)[0]
    kvdd_mhz = kvdd_ghz_v * 1000
    f_nom = np.interp(1.2, vdd_arr, f_arr)
    return abs(kvdd_mhz), f_nom, True

def main():
    # 25 trials: vary var_c, w_nmos, w_pmos, rad, l_nr
    trials = []
    for var_c in [20, 25, 30, 33, 40, 50, 60]:
        trials.append({"var_c": var_c})
    for w_nmos, w_pmos in [(8, 16), (10, 20), (12, 24), (6, 18), (14, 22)]:
        trials.append({"var_c": 33, "w_nmos": w_nmos, "w_pmos": w_pmos})
    for l_nr in [1, 2, 3]:
        trials.append({"var_c": 33, "l_nr": l_nr})
    for var_c, w in [(25, 8), (40, 12), (50, 10), (30, 14), (45, 10)]:
        trials.append({"var_c": var_c, "w_nmos": w, "w_pmos": max(16, 2 * w)})
    # Pad to 25+
    while len(trials) < 25:
        trials.append({"var_c": 33 + (len(trials) % 5) * 5})
    trials = trials[:26]

    print("=" * 60)
    print("VCO Supply Pushing - 25 Trials (Kvdd < 50 MHz/V)")
    print("=" * 60)
    results = []
    best_kvdd, best_params, best_f = None, None, None
    for i, p in enumerate(trials):
        name = "_".join(f"{k}={v}" for k, v in p.items())
        print(f"  Trial {i+1}/25 [{name}]...", end=" ", flush=True)
        kvdd, f_nom, ok = run_trial(p, i)  # i = trial_id for unique raw dirs
        if ok:
            results.append((p, kvdd, f_nom))
            print(f"Kvdd={kvdd:.0f} MHz/V f={f_nom:.2f} GHz", flush=True)
            if best_kvdd is None or kvdd < best_kvdd:
                best_kvdd, best_params, best_f = kvdd, p, f_nom
        else:
            print("FAILED", flush=True)

    print("\n" + "=" * 60)
    if best_kvdd is not None:
        spec_ok = best_kvdd < 50
        print(f"Best: Kvdd={best_kvdd:.1f} MHz/V @ {best_params}")
        print(f"f_nom={best_f:.2f} GHz")
        print("SPEC ACHIEVED" if spec_ok else "SPEC NOT ACHIEVED (Kvdd < 50)")
    else:
        print("All trials failed")
    print("=" * 60)
    return results

if __name__ == "__main__":
    main()
