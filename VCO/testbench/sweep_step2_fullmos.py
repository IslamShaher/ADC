#!/usr/bin/env python3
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
VCO = ROOT / "VCO"

sch = VCO / "schematic" / "VCO_schematic_step2_fullmos.scs"
tb = VCO / "testbench" / "netlists" / "tb_vco_incremental_tran.scs"
va = VCO / "veriloga" / "vco_crosscoupled_gm_va.va"

def run(cmd, timeout=240):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode == 0, (r.stdout or "") + (r.stderr or "")

def setp(txt, k, v):
    return re.sub(rf"{k}=\S+", f"{k}={v}", txt)

def write_tb():
    tb.write_text(
f"""simulator lang=spectre
ahdl_include "../../veriloga/vco_crosscoupled_gm_va.va"
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmos_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmvar
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfmvar_25
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rfind
include "/home/eslam/Desktop/folder4/abc/tsmcN65/../models/spectre/crn65gplus_2d5_lk_v1d0.scs" section=tt_rtmom
parameters vdd=1.2 vctrl=0.6 vcm=0.6
VDD (vdd 0) vsource dc=vdd type=dc
VCTRL (vctrl 0) vsource dc=vctrl type=dc
VCM (vcm 0) vsource dc=vcm type=dc
include "../../schematic/VCO_schematic_step2_fullmos.scs"
ic voutp=0.61 voutn=0.59
tran tran stop=80n start=0 step=2p
save voutp voutn
""", encoding="utf-8")

def parse_freq_diff(tran):
    sig = {}
    inv=False
    for ln in tran.read_text(encoding="utf-8", errors="ignore").splitlines():
        s=ln.strip()
        if s=="VALUE": inv=True; continue
        if inv and s=="END": break
        if not inv: continue
        p=s.split()
        if len(p)<2: continue
        try:v=float(p[1])
        except: continue
        k=p[0].strip('"').lower()
        sig.setdefault(k,[]).append(v)
    t=np.array(sig.get("time",[])); vp=np.array(sig.get("voutp",[])); vn=np.array(sig.get("voutn",[]))
    n=min(len(t),len(vp),len(vn))
    if n<200: return None
    t=t[:n]; vp=vp[:n]; vn=vn[:n]
    mid=n//2
    vd=vp-vn
    diffpp=float(vd[mid:].max()-vd[mid:].min())
    corr=float(np.corrcoef(vp[mid:],vn[mid:])[0,1])
    dt=t[1]-t[0]
    v=vd[mid:]
    f=np.fft.fftfreq(len(v),dt); sp=np.fft.fft(v)
    pos=(f>8e9)&(f<12e9)
    if not np.any(pos): return None
    ff=float(f[pos][np.argmax(np.abs(sp[pos]))])/1e9
    return ff, diffpp, corr

write_tb()
base = sch.read_text(encoding="utf-8")
best = None
for varc in [30,32,34,36,38,40,42]:
    for mn in [8,10,12,14]:
        for mp in [12,16,20,24,28]:
            txt=base
            txt=setp(txt,"var_c",f"{varc}f")
            txt=setp(txt,"m_nmos",f"{mn}")
            txt=setp(txt,"m_pmos",f"{mp}")
            sch.write_text(txt,encoding="utf-8")
            run(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists {VM_DIR}/veriloga"', 60)
            run(f'pscp -pw {PW} {OPT} "{sch}" {U}@{VM}:{VM_DIR}/schematic/', 60)
            run(f'pscp -pw {PW} {OPT} "{tb}" {U}@{VM}:{VM_DIR}/testbench/netlists/', 60)
            run(f'pscp -pw {PW} {OPT} "{va}" {U}@{VM}:{VM_DIR}/veriloga/', 60)
            ok,out=run(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii tb_vco_incremental_tran.scs"', 300)
            if not ok:
                continue
            dst = VCO / "testbench" / "results" / "tb_vco_incremental_step2_sweep"
            dst.mkdir(parents=True, exist_ok=True)
            run(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_incremental_tran.raw "{dst}/" 2>nul', 120)
            tran = dst / "tb_vco_incremental_tran.raw" / "tran.tran"
            if not tran.exists():
                continue
            met = parse_freq_diff(tran)
            if not met:
                continue
            fghz,dpp,corr=met
            print(f"var_c={varc} m_n={mn} m_p={mp} => f={fghz:.3f} diffpp={dpp*1e3:.1f}mV corr={corr:.3f}")
            score = abs(fghz-10.0) + (0 if dpp>0.8 else 10) + (0 if corr<-0.9 else 10)
            if best is None or score<best[0]:
                best=(score,varc,mn,mp,fghz,dpp,corr)
print("BEST",best)
