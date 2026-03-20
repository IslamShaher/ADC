#!/usr/bin/env python3
import math
import re
from pathlib import Path

import numpy as np

pnoise = Path(r"c:\Users\Eslam\Desktop\circuit_agent\VCO\testbench\results\tb_vco_phase_noise\tb_vco_phase_noise.raw\pnoise.pnoise")
tran = Path(r"c:\Users\Eslam\Desktop\circuit_agent\VCO\testbench\results\tb_vco_transient_vccs\tb_vco_transient_vccs.raw\tran.tran")

freq = []
out = []
curf = None
for line in pnoise.read_text(encoding="utf-8", errors="ignore").splitlines():
    s = line.strip()
    mf = re.match(r'^"freq"\s+([0-9.eE+-]+)$', s)
    if mf:
        curf = float(mf.group(1))
        continue
    mo = re.match(r'^"out"\s+([0-9.eE+-]+)$', s)
    if mo and curf is not None:
        freq.append(curf)
        out.append(float(mo.group(1)))
        curf = None

vals = {"time": [], "voutp": [], "voutn": []}
in_value = False
for line in tran.read_text(encoding="utf-8", errors="ignore").splitlines():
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
    k = parts[0].strip('"').lower()
    if k in vals:
        try:
            vals[k].append(float(parts[1]))
        except ValueError:
            pass

vp = np.array(vals["voutp"])
vn = np.array(vals["voutn"])
n = min(len(vp), len(vn))
vp = vp[:n]
vn = vn[:n]
vp = vp[n // 2 :]
se_vpp = float(vp.max() - vp.min())
vrms = se_vpp / (2.0 * math.sqrt(2.0))

print(f"points={len(freq)}")
print(f"se_vpp={se_vpp:.6g} V, carrier_vrms={vrms:.6g} V")

for target in [1e5, 1e6, 1e7]:
    i = min(range(len(freq)), key=lambda j: abs(freq[j] - target))
    l_dbc = 20.0 * math.log10(out[i] / vrms)
    print(f"L({freq[i]:.0f} Hz) ~= {l_dbc:.2f} dBc/Hz (approx)")

f = np.array(freq)
L = np.array([20.0 * math.log10(o / vrms) for o in out])
Sphi = 2.0 * (10.0 ** (L / 10.0))
area = np.trapz(Sphi, f)
sigma_t = (area**0.5) / (2.0 * math.pi * 9.576e9)
print(f"jitter_rms(1k-100M) ~= {sigma_t*1e15:.2f} fs (approx)")
