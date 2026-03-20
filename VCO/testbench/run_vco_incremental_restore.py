#!/usr/bin/env python3
"""
Incremental VCO device restoration flow on VM (192.168.1.16):
  0) Baseline all-VCCS
  1) Replace NMOS differential pair (MN1/MN2) with kit devices
  2) Replace PMOS differential pair (MP1/MP2) with kit devices

At each step:
  - Run transient
  - Check f_osc, diff swing, anti-phase correlation
  - Check OP proxies: vgs, vds, vdsat, gm, gds
  - If degraded, tune parameters and rerun
"""
import re
import subprocess
from pathlib import Path

import numpy as np

VM = "192.168.1.16"
PW = "elc411"
U = "root"
OPT = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR = "/tmp/VCO_inc_restore"

ROOT = Path(__file__).resolve().parents[2]
VCO_ROOT = ROOT / "VCO"
RESULTS_ROOT = VCO_ROOT / "testbench" / "results"

TB_NAME = "tb_vco_incremental_tran.scs"


def run_cmd(cmd, timeout=240):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode == 0, (r.stdout or "") + (r.stderr or "")


def write_tb(tb_path: Path, schematic_rel: str, vcm: float):
    tb = f"""simulator lang=spectre
ahdl_include "../../veriloga/vco_crosscoupled_gm_va.va"
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmos_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmvar
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmvar_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfind
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rtmom

parameters vdd=1.2 vctrl=0.6 vcm={vcm}
VDD (vdd 0) vsource dc=vdd type=dc
VCTRL (vctrl 0) vsource dc=vctrl type=dc
VCM (vcm 0) vsource dc=vcm type=dc

include "{schematic_rel}"

ic voutp=0.61 voutn=0.59
tran tran stop=80n start=0 step=2p
save voutp voutn
save MN1:vgs MN1:vds MN1:vdsat MN1:gm MN1:gds
save MN2:vgs MN2:vds MN2:vdsat MN2:gm MN2:gds
save MP1:vgs MP1:vds MP1:vdsat MP1:gm MP1:gds
save MP2:vgs MP2:vds MP2:vdsat MP2:gm MP2:gds
"""
    tb_path.write_text(tb, encoding="utf-8")


def parse_tran(path: Path):
    sigs = {}
    in_value = False
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s == "VALUE":
            in_value = True
            continue
        if in_value and s == "END":
            break
        if not in_value:
            continue
        parts = s.split()
        if len(parts) < 2:
            continue
        key = parts[0].strip('"').lower()
        try:
            val = float(parts[1])
        except ValueError:
            continue
        sigs.setdefault(key, []).append(val)
    return sigs


def mean_last_half(arr):
    if arr is None or len(arr) < 4:
        return None
    a = np.array(arr)
    return float(np.mean(a[len(a) // 2 :]))


def metrics_from_sigs(sigs):
    t = np.array(sigs.get("time", []))
    vp = np.array(sigs.get("voutp", []))
    vn = np.array(sigs.get("voutn", []))
    n = min(len(t), len(vp), len(vn))
    if n < 100:
        return None
    t, vp, vn = t[:n], vp[:n], vn[:n]
    mid = n // 2
    vd = vp - vn
    diff_pp = float(np.max(vd[mid:]) - np.min(vd[mid:]))
    corr = float(np.corrcoef(vp[mid:], vn[mid:])[0, 1])
    dt = t[1] - t[0]
    v = vd[mid:]
    ff = np.fft.fft(v)
    freqs = np.fft.fftfreq(len(v), dt)
    pos = (freqs > 2e9) & (freqs < 15e9)
    if not np.any(pos):
        return None
    f_osc = float(freqs[pos][np.argmax(np.abs(ff[pos]))])
    return {"f_ghz": f_osc / 1e9, "diff_pp_v": diff_pp, "corr": corr}


def op_report(sigs, devs):
    rep = {}
    for d in devs:
        rep[d] = {
            "vgs": mean_last_half(sigs.get(f"{d.lower()}:vgs")),
            "vds": mean_last_half(sigs.get(f"{d.lower()}:vds")),
            "vdsat": mean_last_half(sigs.get(f"{d.lower()}:vdsat")),
            "gm": mean_last_half(sigs.get(f"{d.lower()}:gm")),
            "gds": mean_last_half(sigs.get(f"{d.lower()}:gds")),
        }
    return rep


def run_once(schematic_name: str, step_tag: str, vcm: float):
    tb_local = VCO_ROOT / "testbench" / "netlists" / TB_NAME
    write_tb(tb_local, f"../../schematic/{schematic_name}", vcm)

    files_to_copy = [
        VCO_ROOT / "testbench" / "netlists" / TB_NAME,
        VCO_ROOT / "veriloga" / "vco_crosscoupled_gm_va.va",
        VCO_ROOT / "schematic" / schematic_name,
    ]
    run_cmd(
        f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists {VM_DIR}/veriloga"',
        60,
    )
    for fp in files_to_copy:
        vm_sub = "schematic" if "schematic" in str(fp) else ("veriloga" if str(fp).endswith(".va") else "testbench/netlists")
        run_cmd(f'pscp -pw {PW} {OPT} "{fp}" {U}@{VM}:{VM_DIR}/{vm_sub}/', 60)

    ok, out = run_cmd(
        f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii {TB_NAME}"',
        300,
    )
    if not ok:
        print(out)
        return None, None

    result_dir = RESULTS_ROOT / f"tb_vco_incremental_{step_tag}"
    result_dir.mkdir(parents=True, exist_ok=True)
    run_cmd(
        f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/{TB_NAME[:-4]}.raw "{result_dir}/" 2>nul',
        120,
    )
    tran = result_dir / f"{TB_NAME[:-4]}.raw" / "tran.tran"
    if not tran.exists():
        return None, None
    sigs = parse_tran(tran)
    return metrics_from_sigs(sigs), sigs


def set_param(path: Path, name: str, value: str):
    txt = path.read_text(encoding="utf-8")
    txt2 = re.sub(rf"{name}=\S+", f"{name}={value}", txt)
    path.write_text(txt2, encoding="utf-8")


def step1_restore_nmos():
    sch = VCO_ROOT / "schematic" / "VCO_schematic_step1_nmos.scs"
    vcm = 0.6
    for it in range(1, 13):
        met, sigs = run_once("VCO_schematic_step1_nmos.scs", "step1", vcm)
        if not met:
            continue
        print(f"[step1 it{it}] f={met['f_ghz']:.3f}GHz diff_pp={met['diff_pp_v']*1e3:.1f}mV corr={met['corr']:.3f}")
        op = op_report(sigs, ["MN1", "MN2"])
        print("[step1 op]", op)
        ok = (9.5 <= met["f_ghz"] <= 10.5) and (met["diff_pp_v"] > 1.2) and (met["corr"] < -0.9)
        if ok:
            return True, met, op
        if met["f_ghz"] < 9.5:
            m = re.search(r"var_c=(\d+)f", sch.read_text(encoding="utf-8"))
            if m:
                set_param(sch, "var_c", f"{max(5,int(m.group(1))-2)}f")
        elif met["f_ghz"] > 10.5:
            m = re.search(r"var_c=(\d+)f", sch.read_text(encoding="utf-8"))
            if m:
                set_param(sch, "var_c", f"{int(m.group(1))+2}f")
        if met["diff_pp_v"] < 1.2:
            m = re.search(r"m_nmos=(\d+)", sch.read_text(encoding="utf-8"))
            if m:
                set_param(sch, "m_nmos", f"{min(60,int(m.group(1))+2)}")
        if op["MN1"]["vds"] is not None and op["MN1"]["vdsat"] is not None and op["MN1"]["vds"] < op["MN1"]["vdsat"]:
            vcm = min(0.75, vcm + 0.03)
    return False, None, None


def step2_restore_pmos():
    sch = VCO_ROOT / "schematic" / "VCO_schematic_step2_fullmos.scs"
    # Seed from step1 values where possible
    step1_txt = (VCO_ROOT / "schematic" / "VCO_schematic_step1_nmos.scs").read_text(encoding="utf-8")
    m_var = re.search(r"var_c=(\d+)f", step1_txt)
    m_mn = re.search(r"m_nmos=(\d+)", step1_txt)
    if m_var:
        set_param(sch, "var_c", f"{m_var.group(1)}f")
    if m_mn:
        set_param(sch, "m_nmos", f"{m_mn.group(1)}")

    vcm = 0.6
    for it in range(1, 15):
        met, sigs = run_once("VCO_schematic_step2_fullmos.scs", "step2", vcm)
        if not met:
            continue
        print(f"[step2 it{it}] f={met['f_ghz']:.3f}GHz diff_pp={met['diff_pp_v']*1e3:.1f}mV corr={met['corr']:.3f}")
        op = op_report(sigs, ["MN1", "MN2", "MP1", "MP2"])
        print("[step2 op]", op)
        ok = (9.5 <= met["f_ghz"] <= 10.5) and (met["diff_pp_v"] > 0.8) and (met["corr"] < -0.85)
        if ok:
            return True, met, op
        txt = sch.read_text(encoding="utf-8")
        if met["f_ghz"] < 9.5:
            m = re.search(r"var_c=(\d+)f", txt)
            if m:
                set_param(sch, "var_c", f"{max(5,int(m.group(1))-2)}f")
        elif met["f_ghz"] > 10.5:
            m = re.search(r"var_c=(\d+)f", txt)
            if m:
                set_param(sch, "var_c", f"{int(m.group(1))+2}f")
        if met["diff_pp_v"] < 0.8:
            mp = re.search(r"m_pmos=(\d+)", txt)
            mn = re.search(r"m_nmos=(\d+)", txt)
            if mp:
                set_param(sch, "m_pmos", f"{min(80,int(mp.group(1))+4)}")
            if mn:
                set_param(sch, "m_nmos", f"{min(60,int(mn.group(1))+2)}")
        # Common-mode bias correction from sat margins
        if op["MN1"]["vds"] is not None and op["MN1"]["vdsat"] is not None and op["MN1"]["vds"] < op["MN1"]["vdsat"]:
            vcm = min(0.75, vcm + 0.02)
        if op["MP1"]["vds"] is not None and op["MP1"]["vdsat"] is not None and abs(op["MP1"]["vds"]) < abs(op["MP1"]["vdsat"]):
            vcm = max(0.45, vcm - 0.02)
    return False, None, None


def main():
    print("== Step 1: Replace NMOS pair ==")
    ok1, met1, op1 = step1_restore_nmos()
    print("step1_ok:", ok1, "metrics:", met1)
    print("== Step 2: Replace PMOS pair ==")
    ok2, met2, op2 = step2_restore_pmos()
    print("step2_ok:", ok2, "metrics:", met2)
    return 0 if ok1 and ok2 else 1


if __name__ == "__main__":
    raise SystemExit(main())
