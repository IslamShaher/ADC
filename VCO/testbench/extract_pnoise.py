#!/usr/bin/env python3
"""Extract phase noise L@100k/1M/10M and rms jitter from pnoise.pnoise.
Uses carrier amplitude from transient if available, else estimates from diff_pp."""
import math
import re
from pathlib import Path
import numpy as np

PN_DIR = Path(__file__).resolve().parent / "results" / "tb_vco_phase_noise" / "tb_vco_phase_noise.raw"
pnoise = PN_DIR / "pnoise.pnoise"
# Prefer step2_once (transistor) transient for carrier
tran_candidates = [
    Path(__file__).resolve().parent / "results" / "tb_vco_step2_once" / "tb_vco_step2_once.raw" / "tran.tran",
    Path(__file__).resolve().parent / "results" / "tb_vco_transient_vccs" / "tb_vco_transient_vccs.raw" / "tran.tran",
]

if not pnoise.exists():
    print("pnoise.pnoise not found"); exit(1)

freq, out, fund = [], [], 9.94e9
curf = None
for line in pnoise.read_text(encoding="utf-8", errors="ignore").splitlines():
    s = line.strip()
    mf = re.search(r'"fundamental frequency"\s+([0-9.eE+-]+)', s)
    if mf:
        fund = float(mf.group(1))
    mf2 = re.match(r'^"freq"\s+([0-9.eE+-]+)$', s)
    if mf2:
        curf = float(mf2.group(1))
        continue
    mo = re.match(r'^"out"\s+([0-9.eE+-]+)$', s)
    if mo and curf is not None:
        freq.append(curf)
        out.append(float(mo.group(1)))
        curf = None

vrms = None
for tp in tran_candidates:
    if tp.exists():
        vals = {"voutp": [], "voutn": []}
        inv = False
        for line in tp.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s == "VALUE": inv = True; continue
            if inv and s == "END": break
            if not inv: continue
            p = s.split()
            if len(p) < 2: continue
            k = p[0].strip('"').lower()
            if k in vals:
                try: vals[k].append(float(p[1]))
                except: pass
        vp, vn = np.array(vals["voutp"]), np.array(vals["voutn"])
        n = min(len(vp), len(vn))
        if n > 200:
            vp, vn = vp[n//2:], vn[n//2:]
            vd = vp - vn
            diff_pp = float(vd.max() - vd.min())
            se_pp = diff_pp / 2
            vrms = se_pp / (2.0 * math.sqrt(2.0))
        break
if vrms is None or vrms < 1e-6:
    vrms = 0.96  # fallback: ~2.7V diff_pp -> ~0.96V rms single-ended

print(f"fund={fund/1e9:.3f} GHz, carrier_vrms={vrms:.4g} V, points={len(freq)}")
for target in [1e5, 1e6, 1e7]:
    i = min(range(len(freq)), key=lambda j: abs(freq[j] - target))
    l_dbc = 20.0 * math.log10(out[i] / vrms)
    print(f"  L({freq[i]/1e3:.1f} kHz) = {l_dbc:.2f} dBc/Hz")

f = np.array(freq)
L = np.array([20.0 * math.log10(o / vrms) for o in out])
Sphi = 2.0 * (10.0 ** (L / 10.0))
area = np.trapz(Sphi, f)
sigma_t = (area**0.5) / (2.0 * math.pi * fund)
print(f"  jitter_rms(1k-100M) = {sigma_t*1e15:.2f} fs")
