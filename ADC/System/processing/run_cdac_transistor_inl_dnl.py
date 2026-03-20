#!/usr/bin/env python3
"""Run transistor CDAC code sweep and compute INL/DNL + full-scale."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = SCRIPT_DIR.parent

sys.path.insert(0, str(SCRIPT_DIR))
from analyze_sar_waveforms import align_signals, parse_psf_ascii_all_signals

sys.path.insert(0, str(SYSTEM_DIR.parent / "scripts"))
try:
    from automate_ADC_simulation import run_command
except ImportError:
    def run_command(cmd, desc, timeout=60):
        _ = desc
        r = subprocess.run(cmd, shell=True, timeout=timeout)
        return r.returncode == 0


VM_HOST, VM_PASSWORD = "root@192.168.1.16", "elc411"
SSH_OPTS = "-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
REMOTE_DIR = "/tmp/cdac_transistor_inl_dnl"
TB_TEMPLATE = SYSTEM_DIR / "netlists" / "tb_cdac_diff_transistor_inl_dnl.scs"
CDAC_FILE = SYSTEM_DIR / "cdac_12bit_diff.cir"
RESULTS_DIR = SYSTEM_DIR / "results" / "tb_cdac_transistor_inl_dnl"


def parse_codes(arg_codes: str | None, full: bool) -> list[int]:
    if full:
        return list(range(4096))
    if not arg_codes:
        return [0, 64, 128, 256, 512, 1024, 1536, 2048, 3072, 3584, 4095]
    raw = arg_codes.strip()
    if ":" in raw and "," not in raw:
        parts = [int(x.strip()) for x in raw.split(":")]
        if len(parts) not in (2, 3):
            raise ValueError("Range must be start:end or start:end:step")
        step = 1 if len(parts) == 2 else parts[2]
        return list(range(parts[0], parts[1] + 1, step))
    return [int(x.strip()) for x in raw.split(",") if x.strip()]


def code_bits(code: int) -> list[int]:
    return [(code >> i) & 1 for i in range(12)]


def render_netlist(template: str, code: int) -> str:
    bits = code_bits(code)
    bars = [1 - b for b in bits]
    text = template
    text = text.replace('include "../cdac_12bit_diff.cir"', 'include "cdac_12bit_diff.cir"')
    for i in range(12):
        text = re.sub(rf"\bb{i}\s*=\s*[0-9.]+", f"b{i}={bits[i]}", text)
        text = re.sub(rf"\bbb{i}\s*=\s*[0-9.]+", f"bb{i}={bars[i]}", text)
    return text


def interp_at(t: np.ndarray, y: np.ndarray, tq: float) -> float:
    if tq <= t[0]:
        return float(y[0])
    if tq >= t[-1]:
        return float(y[-1])
    return float(np.interp(tq, t, y))


def extract_vdiff_at(raw_file: Path, t_meas: float) -> tuple[float, float, float]:
    signals = parse_psf_ascii_all_signals(str(raw_file))
    t, aligned = align_signals(signals)
    if t is None:
        raise RuntimeError("No time signal in PSF data")
    vp = aligned.get("v_top_p")
    vn = aligned.get("v_top_n")
    if vp is None or vn is None:
        raise RuntimeError("v_top_p/v_top_n missing in PSF data")
    vp_m = interp_at(t, vp, t_meas)
    vn_m = interp_at(t, vn, t_meas)
    return vp_m, vn_m, vp_m - vn_m


def compute_inl_dnl(codes: np.ndarray, vdiff_mv: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    dcode = np.diff(codes)
    if len(dcode) == 0:
        return np.array([]), np.array([]), float("nan")
    dv = np.diff(vdiff_mv)
    lsb_signed = float(np.mean(dv)) if len(dv) else float("nan")
    dnl = dv / lsb_signed - 1.0
    lsb = abs(lsb_signed)
    a = (vdiff_mv[-1] - vdiff_mv[0]) / (codes[-1] - codes[0]) if codes[-1] != codes[0] else 0.0
    b = vdiff_mv[0] - a * codes[0]
    inl = (vdiff_mv - (a * codes + b)) / lsb if np.isfinite(lsb) and lsb > 0 else np.full_like(vdiff_mv, np.nan)
    if not (np.all(dcode == 1)):
        print("Warning: non-consecutive code sweep; DNL/INL are approximate.")
    return dnl, inl, lsb


def main() -> int:
    parser = argparse.ArgumentParser(description="Transistor CDAC INL/DNL and full-scale sweep")
    parser.add_argument("--codes", type=str, default=None, help="e.g. 0:4095:16 or 0,1,2,4095")
    parser.add_argument("--full", action="store_true", help="Sweep all 0..4095 codes")
    parser.add_argument("--t-meas", type=float, default=65e-9, help="Measurement time in seconds")
    args = parser.parse_args()

    codes = parse_codes(args.codes, args.full)
    template = TB_TEMPLATE.read_text()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_command(f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "mkdir -p {REMOTE_DIR}"', "Create remote dir", 30)
    run_command(
        f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{CDAC_FILE}" {VM_HOST}:{REMOTE_DIR}/',
        "Copy CDAC subckt",
        30,
    )

    rows = []
    print(f"Running {len(codes)} DAC codes (transistor CDAC)...")
    for idx, code in enumerate(codes, start=1):
        local_tb = SCRIPT_DIR / "_tb_cdac_transistor_onecode.scs"
        local_tb.write_text(render_netlist(template, code))
        run_command(
            f'pscp -pw {VM_PASSWORD} {SSH_OPTS} "{local_tb}" {VM_HOST}:{REMOTE_DIR}/tb_cdac_diff_transistor_inl_dnl.scs',
            "Copy one-code testbench",
            30,
        )
        run_command(
            f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} "rm -rf {REMOTE_DIR}/tb_cdac_diff_transistor_inl_dnl.raw"',
            "Clear previous raw",
            30,
        )
        ok = run_command(
            f'plink -pw {VM_PASSWORD} {SSH_OPTS} {VM_HOST} '
            f'"cd {REMOTE_DIR} && source /opt/cadence/setup.sh 2>/dev/null; cadence && '
            f'timeout 220 spectre -format psfascii tb_cdac_diff_transistor_inl_dnl.scs > log 2>&1"',
            "Run one-code spectre",
            240,
        )
        if not ok:
            print(f"[{idx}/{len(codes)}] code={code:4d} -> simulation failed")
            rows.append({"Code": code, "VtopP_V": np.nan, "VtopN_V": np.nan, "Vdiff_mV": np.nan})
            continue

        local_raw = RESULTS_DIR / f"tb_cdac_code_{code}.raw"
        run_command(
            f'pscp -pw {VM_PASSWORD} -r {SSH_OPTS} {VM_HOST}:{REMOTE_DIR}/tb_cdac_diff_transistor_inl_dnl.raw "{RESULTS_DIR}"',
            "Copy one-code raw",
            60,
        )
        src = RESULTS_DIR / "tb_cdac_diff_transistor_inl_dnl.raw"
        if src.exists():
            if local_raw.exists():
                shutil.rmtree(local_raw, ignore_errors=True)
            src.rename(local_raw)

        tran = local_raw / "tran.tran"
        if not tran.exists():
            rows.append({"Code": code, "VtopP_V": np.nan, "VtopN_V": np.nan, "Vdiff_mV": np.nan})
            print(f"[{idx}/{len(codes)}] code={code:4d} -> tran missing")
            continue

        try:
            vp, vn, vd = extract_vdiff_at(tran, args.t_meas)
            rows.append({"Code": code, "VtopP_V": vp, "VtopN_V": vn, "Vdiff_mV": vd * 1e3})
            print(f"[{idx}/{len(codes)}] code={code:4d} -> Vdiff={vd*1e3:9.4f} mV")
        except Exception as exc:
            rows.append({"Code": code, "VtopP_V": np.nan, "VtopN_V": np.nan, "Vdiff_mV": np.nan})
            print(f"[{idx}/{len(codes)}] code={code:4d} -> parse failed: {exc}")

        try:
            local_tb.unlink()
        except Exception:
            pass

    df = pd.DataFrame(rows).sort_values("Code")
    good = df["Vdiff_mV"].notna()
    dnl = np.array([])
    inl = np.array([])
    lsb = float("nan")
    if good.sum() >= 3:
        codes_np = df.loc[good, "Code"].to_numpy(dtype=int)
        vd_np = df.loc[good, "Vdiff_mV"].to_numpy(dtype=float)
        dnl, inl, lsb = compute_inl_dnl(codes_np, vd_np)
        df.loc[good, "INL_LSB"] = inl
        if len(dnl) > 0:
            idxs = df.index[good].to_numpy()
            df.loc[idxs[1:], "DNL_LSB"] = dnl

    full_scale_mv = float(df.loc[good, "Vdiff_mV"].max() - df.loc[good, "Vdiff_mV"].min()) if good.any() else float("nan")
    fs_ideal_mv = 1800.0
    fs_util_pct = (full_scale_mv / fs_ideal_mv * 100.0) if np.isfinite(full_scale_mv) else float("nan")

    out_csv = RESULTS_DIR / "cdac_transistor_inl_dnl_fullscale.csv"
    out_png = RESULTS_DIR / "cdac_transistor_inl_dnl_fullscale.png"
    df.to_csv(out_csv, index=False)

    if good.sum() >= 3:
        fig, axs = plt.subplots(3, 1, figsize=(10, 9), sharex=False)
        codes_np = df.loc[good, "Code"].to_numpy(dtype=int)
        vd_np = df.loc[good, "Vdiff_mV"].to_numpy(dtype=float)
        axs[0].plot(codes_np, vd_np, "o-", linewidth=1.1, markersize=3)
        axs[0].set_ylabel("Vdiff (mV)")
        axs[0].set_title("Transistor CDAC Transfer (Measured)")
        axs[0].grid(True, alpha=0.3)
        if len(dnl) > 0:
            axs[1].plot(codes_np[1:], dnl, "o-", linewidth=1.1, markersize=3)
            axs[1].axhline(0.0, color="k", linewidth=0.8, alpha=0.6)
        axs[1].set_ylabel("DNL (LSB)")
        axs[1].grid(True, alpha=0.3)
        axs[2].plot(codes_np, inl, "o-", linewidth=1.1, markersize=3)
        axs[2].axhline(0.0, color="k", linewidth=0.8, alpha=0.6)
        axs[2].set_xlabel("Code")
        axs[2].set_ylabel("INL (LSB)")
        axs[2].grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(out_png, dpi=200)

    print("\n=== Transistor CDAC Linearity Summary ===")
    print(f"Valid points          : {int(good.sum())}/{len(df)}")
    if np.isfinite(lsb):
        print(f"Average LSB           : {lsb:.6f} mV/code")
    if len(dnl) > 0 and np.any(np.isfinite(dnl)):
        print(f"Peak |DNL|            : {np.nanmax(np.abs(dnl)):.6f} LSB")
    if len(inl) > 0 and np.any(np.isfinite(inl)):
        print(f"Peak |INL| (endpoint) : {np.nanmax(np.abs(inl)):.6f} LSB")
    print(f"Full-scale used       : {full_scale_mv:.3f} mV")
    print(f"FS utilization        : {fs_util_pct:.2f} % of 1800 mV ideal")
    print(out_csv)
    if out_png.exists():
        print(out_png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
