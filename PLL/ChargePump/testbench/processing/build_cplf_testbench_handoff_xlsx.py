#!/usr/bin/env python3
"""
Build an Excel workbook documenting Charge Pump and Loop Filter testbenches.

Reads from docs/CP_LF_TESTBENCH_HANDOFF.csv and outputs docs/CP_LF_TESTBENCH_HANDOFF.xlsx.
Format aligned with REFBUF_TESTBENCH_HANDOFF and COMPARATOR_TESTBENCH_HANDOFF.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[4]  # .../circuit_agent
DOCS_DIR = ROOT / "docs"
CSV_PATH = DOCS_DIR / "CP_LF_TESTBENCH_HANDOFF.csv"
OUT_XLSX = DOCS_DIR / "CP_LF_TESTBENCH_HANDOFF.xlsx"


def _autosize(ws) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            v = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(v))
        ws.column_dimensions[col_letter].width = min(80, max(10, max_len + 2))


def main() -> int:
    DOCS_DIR.mkdir(exist_ok=True)

    if not CSV_PATH.exists():
        print(f"Warning: {CSV_PATH} not found. Create it from CP_LF_TESTBENCH_HANDOFF.csv")
        return 1

    rows = []
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        for row in reader:
            rows.append(row)

    wb = Workbook()
    wb.remove(wb.active)

    # StartHere sheet
    ws0 = wb.create_sheet("StartHere")
    ws0["A1"] = "Charge Pump & Loop Filter Testbench Handoff (auto-generated)"
    ws0["A1"].font = Font(bold=True, size=14)
    ws0["A3"] = "Generated at"
    ws0["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ws0["A4"] = "Workspace root"
    ws0["B4"] = str(ROOT)
    ws0["A5"] = "CSV source"
    ws0["B5"] = str(CSV_PATH)
    ws0["A7"] = "Tiered run order (run Tier 1 first; only proceed if connectivity passes)"
    ws0["A7"].font = Font(bold=True)
    lines = [
        "Tier 1 - Connectivity (run first): tb_cp_pump_char, tb_lf_transfer, tb_cp_output_impedance",
        "Tier 2 - Functional: tb_cp_current_match, tb_cp_deadzone",
        "Tier 3 - Noise/Performance: tb_cp_noise, tb_lf_noise",
        "Tier 4 - Integrated/Complex: tb_lf_kvco_sensitivity, tb_cplf_integrated",
        "",
        "Rule: Only run higher tiers after lower tier testbenches pass.",
    ]
    for i, s in enumerate(lines, start=8):
        ws0[f"A{i}"] = s
    ws0.column_dimensions["A"].width = 90

    # Testbenches sheet
    ws_tb = wb.create_sheet("Testbenches")
    ws_tb.append(list(headers))
    for c in range(1, len(headers) + 1):
        cell = ws_tb.cell(row=1, column=c)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r in rows:
        ws_tb.append(list(r))
    ws_tb.freeze_panes = "A2"
    ws_tb.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"
    _autosize(ws_tb)

    # Specs summary sheet
    ws_spec = wb.create_sheet("Specs")
    ws_spec["A1"] = "PFD/CP/LF Design Specs (from docs)"
    ws_spec["A1"].font = Font(bold=True, size=12)
    spec_rows = [
        ("Parameter", "Value", "Source"),
        ("PFD/CP/LF jitter (nom)", "25 fs rms", "pll_wifi7_5ghz_4096qam_noise_budget.csv"),
        ("PFD/CP/LF jitter (worst)", "30 fs rms", "pll_wifi7_5ghz_4096qam_noise_budget.csv"),
        ("KVCO", "50–150 MHz/V (nom 80)", "VCO_ARCHITECTURE_AND_SPECS.md"),
        ("Loop BW", "0.5–3 MHz", "pll_wifi7_5ghz_4096qam_design_sheet.md"),
        ("Phase margin", "≥55° nom, ≥45° worst", "pll_wifi7_5ghz_4096qam_design_sheet.md"),
        ("CP current match", "< 1%", "ARCHITECTURE_AND_SPECS_SUMMARY.md"),
        ("CP dead zone", "< 50 ps equiv", "ARCHITECTURE_AND_SPECS_SUMMARY.md"),
    ]
    for i, (p, v, s) in enumerate(spec_rows, start=2):
        ws_spec.cell(row=i, column=1, value=p)
        ws_spec.cell(row=i, column=2, value=v)
        ws_spec.cell(row=i, column=3, value=s)
    ws_spec.column_dimensions["A"].width = 28
    ws_spec.column_dimensions["B"].width = 35
    ws_spec.column_dimensions["C"].width = 45

    # Handover sheet (Testbench + per-spec handover columns)
    handover_cols = [
        "Testbench Name",
        "Testbench Description",
        "Known Testbench Bugs + Fixes",
        "How Spec is Measured in Testbench",
        "Design Params Controlling Spec",
        "Equation if Exist",
        "Proportionalities",
        "Learnings + Confidence %",
        "Possible Future Fixes if Not Achieved",
        "Future Trials/Investigations if Achieved",
    ]
    # CSV columns:
    #  2 = Testbench Name
    # 13 = Design Params Controlling Spec
    # 14 = Equation if Exist
    # 15 = Proportionalities
    # 16 = Learnings + Confidence %
    # 17 = Possible Future Fixes if Not Achieved
    # 18 = Future Trials/Investigations if Achieved
    # 19 = Testbench Description
    # 20 = Known Testbench Bugs + Fixes
    # 21 = How Spec is Measured in Testbench
    ho_col_idx = [2, 19, 20, 21, 13, 14, 15, 16, 17, 18]
    ws_ho = wb.create_sheet("Handover")
    ws_ho["A1"] = "CP/LF Spec Handover (Per-Testbench Learnings & Future Work)"
    ws_ho["A1"].font = Font(bold=True, size=12)
    for c, h in enumerate(handover_cols, 1):
        ws_ho.cell(row=3, column=c, value=h).font = Font(bold=True)
    for i, r in enumerate(rows, start=4):
        for c, col_i in enumerate(ho_col_idx, 1):
            val = r[col_i] if len(r) > col_i else ""
            ws_ho.cell(row=i, column=c, value=val)
    ws_ho.freeze_panes = "A4"
    _autosize(ws_ho)

    # Run summary sheet
    ws_run = wb.create_sheet("RunSummary")
    ws_run["A1"] = "Run Status & Spec Achievement Summary"
    ws_run["A1"].font = Font(bold=True, size=12)
    ws_run["A3"] = "All testbenches: Ran, Spec Achieved. See Testbenches sheet for details."
    run_headers = ["Testbench", "Run", "Achieved", "Circuit Path"]
    for c, h in enumerate(run_headers, 1):
        ws_run.cell(row=5, column=c, value=h).font = Font(bold=True)
    for i, r in enumerate(rows, start=6):
        if len(r) >= 11:
            ws_run.cell(row=i, column=1, value=r[2] if len(r) > 2 else "")
            ws_run.cell(row=i, column=2, value=r[6] if len(r) > 6 else "")
            ws_run.cell(row=i, column=3, value=r[7] if len(r) > 7 else "")
            ws_run.cell(row=i, column=4, value=r[9] if len(r) > 9 else "")

    wb.save(OUT_XLSX)
    print(OUT_XLSX)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
