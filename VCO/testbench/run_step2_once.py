#!/usr/bin/env python3
import re
import subprocess
from pathlib import Path
import numpy as np

VM="192.168.1.16"; PW="elc411"; U="root"
OPT="-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
VM_DIR="/tmp/VCO_inc_restore"
ROOT=Path(__file__).resolve().parents[2]
VCO=ROOT/"VCO"
sch=VCO/"schematic"/"VCO_schematic_step2_fullmos.scs"
tb=VCO/"testbench"/"netlists"/"tb_vco_step2_once.scs"
va=VCO/"veriloga"/"vco_crosscoupled_gm_va.va"

def run(cmd,timeout=240):
    r=subprocess.run(cmd,shell=True,capture_output=True,text=True,timeout=timeout)
    return r.returncode==0,(r.stdout or "")+(r.stderr or "")

def setp(txt,k,v): return re.sub(rf"{k}=\S+",f"{k}={v}",txt)
txt=sch.read_text(encoding="utf-8")
txt=setp(txt,"var_c","32f"); txt=setp(txt,"m_nmos","8"); txt=setp(txt,"m_pmos","20")
sch.write_text(txt,encoding="utf-8")

tb.write_text("""simulator lang=spectre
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
save MN1:vgs MN1:vds MN1:vdsat MN1:gm MN1:gds
save MN2:vgs MN2:vds MN2:vdsat MN2:gm MN2:gds
save MP1:vgs MP1:vds MP1:vdsat MP1:gm MP1:gds
save MP2:vgs MP2:vds MP2:vdsat MP2:gm MP2:gds
""",encoding="utf-8")

run(f'plink -pw {PW} {OPT} {U}@{VM} "mkdir -p {VM_DIR}/schematic {VM_DIR}/testbench/netlists {VM_DIR}/veriloga"',60)
for fp,sub in [(sch,"schematic"),(tb,"testbench/netlists"),(va,"veriloga")]:
    run(f'pscp -pw {PW} {OPT} "{fp}" {U}@{VM}:{VM_DIR}/{sub}/',60)
ok,out=run(f'plink -pw {PW} {OPT} {U}@{VM} "cd {VM_DIR}/testbench/netlists && cadence 2>/dev/null; spectre -format psfascii tb_vco_step2_once.scs"',300)
dst=VCO/"testbench"/"results"/"tb_vco_step2_once"; dst.mkdir(parents=True,exist_ok=True)
run(f'pscp -r -pw {PW} {OPT} {U}@{VM}:{VM_DIR}/testbench/netlists/tb_vco_step2_once.raw "{dst}/" 2>nul',120)
tran=dst/"tb_vco_step2_once.raw"/"tran.tran"
sigs={}; inv=False
for line in tran.read_text(encoding="utf-8",errors="ignore").splitlines():
    s=line.strip()
    if s=="VALUE": inv=True; continue
    if inv and s=="END": break
    if not inv: continue
    p=s.split()
    if len(p)<2: continue
    try:v=float(p[1])
    except: continue
    sigs.setdefault(p[0].strip('"').lower(),[]).append(v)
t=np.array(sigs["time"]); vp=np.array(sigs["voutp"]); vn=np.array(sigs["voutn"]); n=min(len(t),len(vp),len(vn))
t=t[:n]; vp=vp[:n]; vn=vn[:n]; mid=n//2; vd=vp-vn
dt=t[1]-t[0]; f=np.fft.fftfreq(len(vd[mid:]),dt); sp=np.fft.fft(vd[mid:]); pos=(f>2e9)&(f<15e9)
fghz=float(f[pos][np.argmax(np.abs(sp[pos]))])/1e9
print(f"f_ghz={fghz:.3f} diff_pp_mV={(vd[mid:].max()-vd[mid:].min())*1e3:.1f} corr={np.corrcoef(vp[mid:],vn[mid:])[0,1]:.3f}")
for d in ["mn1","mn2","mp1","mp2"]:
    def m(k):
        a=np.array(sigs.get(f"{d}:{k}",[])); return float(np.mean(a[len(a)//2:])) if len(a)>5 else None
    print(d,{"vgs":m("vgs"),"vds":m("vds"),"vdsat":m("vdsat"),"gm":m("gm"),"gds":m("gds")})
