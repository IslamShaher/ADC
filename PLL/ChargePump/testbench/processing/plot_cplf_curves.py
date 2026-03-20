#!/usr/bin/env python3
"""Plot CP/LF curves from specs-achieving testbenches. Saves PNGs and opens them."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "ChargePump/testbench/processing/plot_images"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def parse_dc(filepath):
    sweep, vtune, vdd = [], [], []
    in_val = False
    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                break
            if in_val and s.startswith('"'):
                m = re.match(r'"([^"]+)"\s+(?:"[^"]+"\s+)?([-\d.eE+-]+)', s)
                if m:
                    k, v = m.group(1), float(m.group(2))
                    if k == "dc":
                        sweep.append(v)
                    elif k == "vtune":
                        vtune.append(v)
                    elif k == "vdd":
                        vdd.append(v)
    return sweep, vtune, vdd


def parse_dc_simple(filepath):
    """For single-point DC (e.g. current_match)."""
    d = {}
    in_val = False
    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                break
            if in_val and s.startswith('"'):
                m = re.match(r'"([^"]+)"\s+(?:"[^"]+"\s+)?([-\d.eE+-]+)', s)
                if m:
                    d[m.group(1)] = float(m.group(2))
    return d


def parse_tran(filepath, sigs=None):
    sigs = sigs or ["time", "vtune"]
    data = {k: [] for k in sigs}
    in_val = False
    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                break
            if in_val and s.startswith('"'):
                m = re.match(r'"([^"]+)"\s+(?:"[^"]+"\s+)?([-\d.eE+-]+)', s)
                if m:
                    k, v = m.group(1), float(m.group(2))
                    if k in data:
                        data[k].append(v)
    return data


def parse_ac(filepath):
    freq, mag = [], []
    in_val = False
    with open(filepath) as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_val = True
                continue
            if in_val and s == "END":
                break
            if in_val and s.startswith('"'):
                if '"freq"' in s:
                    m = re.match(r'"freq"\s+([-\d.eE+-]+)', s)
                    if m:
                        freq.append(float(m.group(1)))
                elif '"vtune"' in s:
                    m = re.search(r'\(([-\d.eE+-]+)\s+([-\d.eE+-]+)\)', s)
                    if m:
                        re_, im_ = float(m.group(1)), float(m.group(2))
                        mag.append((re_**2 + im_**2) ** 0.5)
    return freq, mag


def plot_and_save():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    images = []

    # 1. tb_cp_pump_char - DC sweep
    dc1 = ROOT / "ChargePump/testbench/results/tb_cp_pump_char/tb_cp_pump_char.raw/dc.dc"
    if dc1.exists():
        sweep, vtune, vdd = parse_dc(dc1)
        if sweep and vtune:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            ax.plot([v * 1000 for v in sweep], [v * 1000 for v in vtune], "b-", lw=1.5)
            ax.set_xlabel("Vtune (mV)")
            ax.set_ylabel("Vtune (mV)")
            ax.set_title("tb_cp_pump_char: DC sweep (Spec: 0.3–1.2 V)")
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_cp_pump_char.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 2. tb_lf_transfer - transient
    tran1 = ROOT / "LoopFilter/testbench/results/tb_lf_transfer/tb_lf_transfer.raw/tran.tran"
    if tran1.exists():
        d = parse_tran(tran1, ["time", "vtune", "cp_in"])
        if d["time"] and d["vtune"]:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            t = [x * 1e9 for x in d["time"]]
            ax.plot(t, [v * 1000 for v in d["vtune"]], "b-", lw=1.2, label="vtune")
            if d["cp_in"]:
                ax.plot(t, [v * 1e6 for v in d["cp_in"]], "r-", lw=0.8, alpha=0.7, label="cp_in (µV)")
            ax.set_xlabel("Time (ns)")
            ax.set_ylabel("Vtune (mV)")
            ax.set_title("tb_lf_transfer: Transient (Spec: filter integrates)")
            ax.legend()
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_lf_transfer.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 3. tb_cp_output_impedance - AC (magnitude)
    ac1 = ROOT / "ChargePump/testbench/results/tb_cp_output_impedance/tb_cp_output_impedance.raw/ac.ac"
    if ac1.exists():
        freq, mag = parse_ac(ac1)
        if freq and mag:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            ax.semilogx(freq, [20 * __import__("math").log10(m + 1e-20) for m in mag], "b-", lw=1.2)
            ax.set_xlabel("Freq (Hz)")
            ax.set_ylabel("|Vtune| (dB)")
            ax.set_title("tb_cp_output_impedance: AC (Spec: Rout > 1 MΩ)")
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_cp_output_impedance.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 4. tb_cp_current_match - single point (bar chart)
    dc2 = ROOT / "ChargePump/testbench/results/tb_cp_current_match/tb_cp_current_match.raw/dc.dc"
    if dc2.exists():
        d = parse_dc_simple(dc2)
        n_up = d.get("n_up", 0)
        cp_out = d.get("cp_out", 0)
        n_dn = d.get("n_dn", 0)
        iup = (n_up - cp_out) / 1e6  # A
        idn = (cp_out - n_dn) / 1e6
        fig, ax = plt.subplots(1, 1, figsize=(6, 4))
        ax.bar(["Iup", "Idn"], [iup * 1e6, idn * 1e6], color=["#1f77b4", "#ff7f0e"])
        ax.set_ylabel("Current (µA)")
        ax.set_title("tb_cp_current_match: |Iup−Idn|/Icp < 1%")
        ax.grid(True, alpha=0.5, axis="y")
        p = OUT_DIR / "cplf_tb_cp_current_match.png"
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close()
        images.append(p)

    # 5. tb_cp_deadzone - transient
    tran2 = ROOT / "ChargePump/testbench/results/tb_cp_deadzone/tb_cp_deadzone.raw/tran.tran"
    if tran2.exists():
        d = parse_tran(tran2, ["time", "cp_out"])
        if d["time"] and d["cp_out"]:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            t = [x * 1e9 for x in d["time"]]
            ax.plot(t, [v * 1000 for v in d["cp_out"]], "b-", lw=1.2)
            ax.set_xlabel("Time (ns)")
            ax.set_ylabel("Vout (mV)")
            ax.set_title("tb_cp_deadzone: CP charge delivery")
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_cp_deadzone.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 6. tb_cp_noise - AC
    ac2 = ROOT / "ChargePump/testbench/results/tb_cp_noise/tb_cp_noise.raw/ac.ac"
    if ac2.exists():
        freq, mag = parse_ac(ac2)
        if freq and mag:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            ax.semilogx(freq, [20 * __import__("math").log10(m + 1e-20) for m in mag], "b-", lw=1.2)
            ax.set_xlabel("Freq (Hz)")
            ax.set_ylabel("|Vtune| (dB)")
            ax.set_title("tb_cp_noise: AC (noise framework)")
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_cp_noise.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 7. tb_lf_noise - AC
    ac3 = ROOT / "LoopFilter/testbench/results/tb_lf_noise/tb_lf_noise.raw/ac.ac"
    if ac3.exists():
        freq, mag = parse_ac(ac3)
        if freq and mag:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            ax.semilogx(freq, [20 * __import__("math").log10(m + 1e-20) for m in mag], "b-", lw=1.2)
            ax.set_xlabel("Freq (Hz)")
            ax.set_ylabel("|Vtune| (dB)")
            ax.set_title("tb_lf_noise: AC (R1 thermal path)")
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_lf_noise.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 8. tb_lf_kvco_sensitivity - AC
    ac4 = ROOT / "LoopFilter/testbench/results/tb_lf_kvco_sensitivity/tb_lf_kvco_sensitivity.raw/ac.ac"
    if ac4.exists():
        freq, mag = parse_ac(ac4)
        if freq and mag:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            ax.semilogx(freq, [20 * __import__("math").log10(m + 1e-20) for m in mag], "b-", lw=1.2)
            ax.set_xlabel("Freq (Hz)")
            ax.set_ylabel("|Vtune| (dB)")
            ax.set_title("tb_lf_kvco_sensitivity: LF AC (PM/BW)")
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_lf_kvco_sensitivity.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    # 9. tb_cplf_integrated - transient
    tran3 = ROOT / "testbench/results/tb_cplf_integrated/tb_cplf_integrated.raw/tran.tran"
    if tran3.exists():
        d = parse_tran(tran3, ["time", "vtune", "cp_out"])
        if d["time"] and d["vtune"]:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))
            t = [x * 1e9 for x in d["time"]]
            ax.plot(t, [v * 1000 for v in d["vtune"]], "b-", lw=1.2, label="vtune")
            if d.get("cp_out"):
                ax.plot(t, [v * 1000 for v in d["cp_out"]], "r-", lw=0.8, alpha=0.7, label="cp_out")
            ax.set_xlabel("Time (ns)")
            ax.set_ylabel("V (mV)")
            ax.set_title("tb_cplf_integrated: CP+LF chain")
            ax.legend()
            ax.grid(True, alpha=0.5)
            p = OUT_DIR / "cplf_tb_cplf_integrated.png"
            fig.savefig(p, dpi=150, bbox_inches="tight")
            plt.close()
            images.append(p)

    return images


def main():
    images = plot_and_save()
    print(f"Plots saved to: {OUT_DIR}")
    for p in images:
        print(f"  {p.name}")

    if images and "--open" in sys.argv:
        subprocess.run(
            ["explorer", str(OUT_DIR)],
            timeout=10,
            check=False,
        )
        print("Opened folder with images.")


if __name__ == "__main__":
    main()
