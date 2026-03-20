#!/usr/bin/env python3
"""
Build a single Excel workbook that documents CDAC testbenches for quick handoff to another AI agent.

Workbook includes:
- Recommended run order / runbook
- Testbench inventory (netlists + processing scripts)
- Metrics + specs + achieved values (pulled from latest CSVs/docs when available)
- One sheet per *template* netlist with full text (line-by-line)
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[4]  # .../circuit_agent
CDAC_TB_DIR = ROOT / "ADC" / "CDAC" / "testbench"
NETLIST_DIR = CDAC_TB_DIR / "netlists"
PROC_DIR = CDAC_TB_DIR / "processing"
DOCS_DIR = ROOT / "docs"


TEMPLATE_NETLIST_RE = re.compile(r"^tb_cdac_(code_sweep(_fullbits)?|settling|linearity|noise|matching)\.scs$")
GENERATED_CODE_NETLIST_RE = re.compile(r"^tb_cdac_code_\d+\.scs$")


def _safe_sheet_name(name: str) -> str:
    # Excel: <=31 chars, cannot contain: : \ / ? * [ ]
    name = re.sub(r"[:\\/?*\[\]]+", "_", name)
    name = name.strip()
    if len(name) <= 31:
        return name
    return name[:31]


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _read_lines(path: Path) -> List[str]:
    return _read_text(path).splitlines()


def _extract_header_comment(lines: Sequence[str]) -> str:
    out: List[str] = []
    for ln in lines[:80]:
        s = ln.strip()
        if s.startswith("//"):
            out.append(s.lstrip("/").strip())
            continue
        # stop at first non-comment non-empty line
        if s != "":
            break
    return "\n".join(out).strip()


def _extract_analysis(lines: Sequence[str]) -> List[str]:
    out: List[str] = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("tran "):
            out.append(s)
        elif s.startswith("dc "):
            out.append(s)
        elif s.startswith("noise "):
            out.append(s)
        elif s.startswith("ac "):
            out.append(s)
    return out


def _extract_saved_signals(lines: Sequence[str]) -> List[str]:
    out: List[str] = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("save "):
            out.append(s.replace("\t", " "))
    return out


def _extract_parameters(lines: Sequence[str]) -> Dict[str, str]:
    """
    Best-effort parse of `parameters` lines (Spectre): returns name -> value (as string).
    Handles simple tokens like `a=1 b=2.0u c=expr`.
    """
    params: Dict[str, str] = {}
    for ln in lines:
        s = ln.strip()
        if not s.startswith("parameters "):
            continue
        # remove inline comments (// ...)
        s = re.split(r"//", s, maxsplit=1)[0].strip()
        s = s[len("parameters ") :].strip()
        for tok in s.split():
            if "=" not in tok:
                continue
            k, v = tok.split("=", 1)
            params[k.strip()] = v.strip()
    return params


def _autosize(ws) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            v = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(v))
        ws.column_dimensions[col_letter].width = min(80, max(10, max_len + 2))


def _write_table(ws, headers: Sequence[str], rows: Sequence[Sequence[Any]], freeze: str = "A2") -> None:
    ws.append(list(headers))
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for r in rows:
        ws.append(list(r))

    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows)+1}"
    _autosize(ws)


def _find_latest_inl_dnl(proc_dir: Path) -> Optional[Path]:
    # Prefer the known dense sweep output if present
    preferred = proc_dir / "tb_cdac_code_sweep" / "cdac_code_sweep_0_63_results_inl_dnl.csv"
    if preferred.exists():
        return preferred
    # Otherwise, any *_inl_dnl.csv
    matches = sorted((proc_dir / "tb_cdac_code_sweep").glob("*_inl_dnl.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0] if matches else None


def _compute_inl_dnl_summary(inl_dnl_csv: Path) -> Dict[str, Any]:
    df = pd.read_csv(inl_dnl_csv)
    df = df[df["INL_endpoint_LSB"].notna()].copy()
    codes = df["Code"].to_numpy(dtype=int)
    v = df["Vdiff_mV"].to_numpy(dtype=float)
    inl_ep = df["INL_endpoint_LSB"].to_numpy(dtype=float)
    inl_bf = df["INL_bestfit_LSB"].to_numpy(dtype=float)

    dv = np.diff(v) if len(v) > 1 else np.array([])
    lsb_avg = float(np.mean(dv)) if len(dv) else float("nan")
    dnl = (dv / lsb_avg - 1.0) if len(dv) else np.array([])
    return {
        "codes_min": int(codes.min()) if len(codes) else None,
        "codes_max": int(codes.max()) if len(codes) else None,
        "avg_lsb_mV_per_code": lsb_avg,
        "dnl_peak_LSB": float(np.nanmax(np.abs(dnl))) if len(dnl) else float("nan"),
        "inl_endpoint_peak_LSB": float(np.nanmax(np.abs(inl_ep))) if len(inl_ep) else float("nan"),
        "inl_bestfit_peak_LSB": float(np.nanmax(np.abs(inl_bf))) if len(inl_bf) else float("nan"),
        "source_csv": str(inl_dnl_csv),
    }


def _extract_settling_achieved(results_paths_md: Path) -> Dict[str, Any]:
    if not results_paths_md.exists():
        return {}
    text = _read_text(results_paths_md)
    m = re.search(r"Measured Settling Time\\s*:\\s*([0-9.]+)\\s*ns", text, re.IGNORECASE)
    m_step = re.search(r"Step Size\\s*:\\s*([0-9.]+)\\s*mV", text, re.IGNORECASE)
    out: Dict[str, Any] = {}
    if m:
        out["settling_time_ns"] = float(m.group(1))
    if m_step:
        out["step_size_mV"] = float(m_step.group(1))
    out["source_md"] = str(results_paths_md)
    return out


def _write_netlist_sheet(wb: Workbook, netlist_path: Path) -> None:
    lines = _read_lines(netlist_path)
    name = _safe_sheet_name("NL_" + netlist_path.stem)
    ws = wb.create_sheet(title=name)
    ws.append(["Line", "Text"])
    ws["A1"].font = ws["B1"].font = Font(bold=True)
    ws.freeze_panes = "A2"
    for i, ln in enumerate(lines, start=1):
        ws.append([i, ln])
    ws.column_dimensions["A"].width = 8
    ws.column_dimensions["B"].width = 120


def main() -> int:
    DOCS_DIR.mkdir(exist_ok=True)
    out_xlsx = DOCS_DIR / "CDAC_TESTBENCH_HANDOFF.xlsx"

    # Collect netlists
    all_scs = sorted(NETLIST_DIR.glob("*.scs"))
    template_netlists = [p for p in all_scs if TEMPLATE_NETLIST_RE.match(p.name)]
    generated_netlists = [p for p in all_scs if GENERATED_CODE_NETLIST_RE.match(p.name)]

    # Collect scripts + artifacts (for linking)
    code_sweep_dir = PROC_DIR / "tb_cdac_code_sweep"
    settling_dir = PROC_DIR / "tb_cdac_settling"

    # Achieved: INL/DNL (latest)
    achieved: Dict[str, Any] = {}
    inl_dnl_csv = _find_latest_inl_dnl(PROC_DIR)
    if inl_dnl_csv:
        achieved.update(_compute_inl_dnl_summary(inl_dnl_csv))
        # link png if exists
        png = inl_dnl_csv.with_suffix("").with_name(inl_dnl_csv.stem.replace("_inl_dnl", "_inl_dnl") + ".png")
        if png.exists():
            achieved["inl_dnl_plot_png"] = str(png)

    # Achieved: settling
    achieved_settling = _extract_settling_achieved(settling_dir / "RESULTS_PATHS.md")

    # Workbook
    wb = Workbook()
    wb.remove(wb.active)

    # StartHere / Order
    ws0 = wb.create_sheet("StartHere")
    ws0["A1"] = "CDAC Testbench Handoff (auto-generated)"
    ws0["A1"].font = Font(bold=True, size=14)
    ws0["A3"] = "Generated at"
    ws0["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ws0["A4"] = "Workspace root"
    ws0["B4"] = str(ROOT)
    ws0["A6"] = "Recommended order (for a new agent)"
    ws0["A6"].font = Font(bold=True)
    order_lines = [
        "1) Run a small code sweep (sanity): python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\run_full_code_sweep.py 0:63",
        "2) Plot Vout vs Code: python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\plot_vout_vs_code.py <csv>",
        "3) Compute INL/DNL (gain/offset removed): python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\compute_inl_dnl.py <csv>",
        "4) If switching looks wrong, run diagnostics: python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\check_switches.py",
        "5) Settling-focused TB: python ADC\\CDAC\\testbench\\processing\\tb_cdac_settling\\extract_settling.py and plot_settling.py",
        "6) (Optional) Explore placeholder netlists: tb_cdac_linearity/noise/matching.scs (not integrated into automation yet).",
    ]
    for i, s in enumerate(order_lines, start=7):
        ws0[f"A{i}"] = s
    ws0.column_dimensions["A"].width = 130

    # Testbench inventory sheet
    ws = wb.create_sheet("Testbenches")
    rows: List[List[Any]] = []
    tb_entries = [
        {
            "Order": 1,
            "TB_ID": "TB_CODE_SWEEP_SPLIT",
            "Primary_Netlist": str(NETLIST_DIR / "tb_cdac_code_sweep.scs"),
            "Type": "Spectre netlist template (split 5+6)",
            "Run_Command": "python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\run_full_code_sweep.py",
            "Outputs": "CSV: cdac_code_sweep_*_results.csv; Plots: vout_vs_code.png",
            "Metrics": "Vout diff (mV), error (mV, LSB), settling time (ns)",
            "Specs": "Error<1 LSB; Settling<1 ns; INL<1 LSB; DNL<0.5 LSB",
            "Status": "Legacy/sanity (superseded by full-bits TB)",
        },
        {
            "Order": 2,
            "TB_ID": "TB_CODE_SWEEP_FULLBITS",
            "Primary_Netlist": str(NETLIST_DIR / "tb_cdac_code_sweep_fullbits.scs"),
            "Type": "Spectre netlist template (binary-weighted 11b, sequential switching + reset)",
            "Run_Command": "python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\run_full_code_sweep.py 0:63",
            "Outputs": "CSV: cdac_code_sweep_0_63_results.csv; PNG: vout_vs_code.png; PNG/CSV: *_inl_dnl.*",
            "Metrics": "Vout diff (mV), avg LSB (mV/code), INL (endpoint, best-fit), DNL",
            "Specs": "INL<1 LSB; DNL<0.5 LSB (from SUMMARY.md)",
            "Status": "Active",
        },
        {
            "Order": 3,
            "TB_ID": "TB_INL_DNL_POST",
            "Primary_Netlist": "",
            "Type": "Post-processing script",
            "Run_Command": "python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\compute_inl_dnl.py <results.csv>",
            "Outputs": "CSV+PNG: <results>_inl_dnl.csv/.png",
            "Metrics": "avg LSB, DNL, INL endpoint, INL best-fit",
            "Specs": "INL<1 LSB; DNL<0.5 LSB",
            "Status": "Active",
        },
        {
            "Order": 4,
            "TB_ID": "TB_SETTLING",
            "Primary_Netlist": str(NETLIST_DIR / "tb_cdac_settling.scs"),
            "Type": "Spectre netlist (single-step MSB switching) + extraction/plot scripts",
            "Run_Command": "python ADC\\CDAC\\testbench\\processing\\tb_cdac_settling\\extract_settling.py",
            "Outputs": "txt: settling_measurements.txt; png: cdac_settling_waveforms.png",
            "Metrics": "Settling time to 0.1% (ns), step size (mV)",
            "Specs": "Settling < 1 ns to 0.1% accuracy",
            "Status": "Active (currently failing spec)",
        },
        {
            "Order": 5,
            "TB_ID": "TB_DIAG_SWITCHES",
            "Primary_Netlist": str(NETLIST_DIR / "tb_cdac_code_sweep.scs"),
            "Type": "Diagnostic script",
            "Run_Command": "python ADC\\CDAC\\testbench\\processing\\tb_cdac_code_sweep\\check_switches.py",
            "Outputs": "Console + debug ndjson (if enabled)",
            "Metrics": "Node voltages around step, switch correctness flags",
            "Specs": "N/A (debug utility)",
            "Status": "Active",
        },
        {
            "Order": 6,
            "TB_ID": "TB_PLACEHOLDERS",
            "Primary_Netlist": "tb_cdac_linearity.scs; tb_cdac_noise.scs; tb_cdac_matching.scs",
            "Type": "Standalone netlists (not integrated/validated)",
            "Run_Command": "Run via Spectre manually (no automation script yet)",
            "Outputs": "Spectre raw/log outputs",
            "Metrics": "Linearity/noise/matching (as noted in headers)",
            "Specs": "INL<1 LSB; DNL<0.5 LSB; Noise<0.5 LSB; Matching<0.1%",
            "Status": "Draft",
        },
    ]
    for e in tb_entries:
        rows.append([
            e["Order"],
            e["TB_ID"],
            e["Type"],
            e["Primary_Netlist"],
            e["Run_Command"],
            e["Outputs"],
            e["Metrics"],
            e["Specs"],
            e["Status"],
        ])
    _write_table(
        ws,
        headers=["Order", "TB_ID", "Type", "Primary_Netlist", "Run_Command", "Outputs", "Metrics", "Specs", "Status"],
        rows=rows,
    )

    # Metrics sheet (definitions + where computed)
    ws_m = wb.create_sheet("Metrics")
    metric_rows = [
        ["Vout_Diff_Simulated_mV", "mV", "run_full_code_sweep.py (extract_dc_output)", "tran.tran last sample (voutp-voutn)"],
        ["SettlingTime_ns", "ns", "run_full_code_sweep.py (extract_settling_time)", "anchored to vreset/vdone"],
        ["avg_lsb_mV_per_code", "mV/code", "compute_inl_dnl.py", "mean(diff(Vdiff_mV))"],
        ["DNL", "LSB", "compute_inl_dnl.py", "diff(V)/avg_lsb - 1"],
        ["INL_endpoint", "LSB", "compute_inl_dnl.py", "(V - endpoint_fit)/avg_lsb"],
        ["INL_bestfit", "LSB", "compute_inl_dnl.py", "(V - best_fit)/avg_lsb"],
        ["Settling_time_0.1%", "ns", "extract_settling.py", "time until error within ±0.1% of step"],
    ]
    _write_table(ws_m, ["Metric", "Units", "Where", "How"], metric_rows)

    # Specs + Achieved
    ws_s = wb.create_sheet("Specs")
    specs_rows = [
        ["Settling time (0.1%)", "< 1.0 ns", "tb_cdac_settling.scs / docs", "See SETTLING_OPTIMIZATION_SUMMARY.md"],
        ["INL", "< 1.0 LSB", "processing/tb_cdac_code_sweep/SUMMARY.md", "Computed by compute_inl_dnl.py"],
        ["DNL", "< 0.5 LSB", "processing/tb_cdac_code_sweep/SUMMARY.md", "Computed by compute_inl_dnl.py"],
        ["Error (DC)", "< 1 LSB", "processing/tb_cdac_code_sweep/SUMMARY.md", "From code sweep comparison"],
        ["Noise", "< 0.5 LSB", "tb_cdac_noise.scs header", "Draft TB"],
        ["Matching", "< 0.1%", "tb_cdac_matching.scs header", "Draft TB"],
    ]
    _write_table(ws_s, ["Spec", "Target", "Source", "Notes"], specs_rows)

    ws_a = wb.create_sheet("Achieved")
    achieved_rows: List[List[Any]] = []
    if achieved:
        achieved_rows.append(["INL/DNL sweep range", f"{achieved.get('codes_min')}..{achieved.get('codes_max')}", "", achieved.get("source_csv")])
        achieved_rows.append(["avg_lsb_mV_per_code", achieved.get("avg_lsb_mV_per_code"), "mV/code", achieved.get("source_csv")])
        achieved_rows.append(["dnl_peak_LSB", achieved.get("dnl_peak_LSB"), "LSB", achieved.get("source_csv")])
        achieved_rows.append(["inl_endpoint_peak_LSB", achieved.get("inl_endpoint_peak_LSB"), "LSB", achieved.get("source_csv")])
        achieved_rows.append(["inl_bestfit_peak_LSB", achieved.get("inl_bestfit_peak_LSB"), "LSB", achieved.get("source_csv")])
        if achieved.get("inl_dnl_plot_png"):
            achieved_rows.append(["INL/DNL plot", "", "", achieved.get("inl_dnl_plot_png")])

    if achieved_settling:
        achieved_rows.append(["settling_time_ns", achieved_settling.get("settling_time_ns"), "ns", achieved_settling.get("source_md")])
        achieved_rows.append(["settling_step_size_mV", achieved_settling.get("step_size_mV"), "mV", achieved_settling.get("source_md")])
        achieved_rows.append(["settling plot", "", "", str(settling_dir / "cdac_settling_waveforms.png")])

    # Also point to Vout-vs-Code plot if exists
    vout_png = code_sweep_dir / "vout_vs_code.png"
    if vout_png.exists():
        achieved_rows.append(["Vout vs Code plot", "", "", str(vout_png)])

    if not achieved_rows:
        achieved_rows = [["(no achieved metrics found)", "", "", ""]]
    _write_table(ws_a, ["Metric", "Value", "Units", "Source"], achieved_rows)

    # Files sheet
    ws_f = wb.create_sheet("Files")
    file_rows = []
    for p in template_netlists:
        lines = _read_lines(p)
        file_rows.append([
            "template_netlist",
            p.name,
            str(p),
            _extract_header_comment(lines),
            "; ".join(_extract_analysis(lines)),
            "; ".join(_extract_saved_signals(lines)),
        ])
    file_rows.append(["generated_netlists", "tb_cdac_code_*.scs", str(NETLIST_DIR), f"count={len(generated_netlists)}", "", ""])
    _write_table(ws_f, ["Kind", "Name", "Path", "Header", "Analysis", "Save"], file_rows)

    # Embed each template netlist text
    for p in template_netlists:
        _write_netlist_sheet(wb, p)

    wb.save(out_xlsx)
    print(out_xlsx)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

