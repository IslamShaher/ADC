#!/usr/bin/env python3
"""
Build CP/LF handover workbooks for:
1) system circuit simulations
2) MOS circuit simulations

Each workbook contains 3 sheets:
- Handover Spec Summary
- Testbench Handover
- Technical Specs Documentation
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[2]
SRC_CSV = ROOT / "docs" / "CP_LF_TESTBENCH_HANDOFF.csv"

OUT_BASE = ROOT / "PLL" / "docs"
SYS_DIR = OUT_BASE / "CP_LF_SYSTEM_CIRCUIT_SIMULATIONS"
MOS_DIR = OUT_BASE / "CP_LF_MOS_CIRCUIT_SIMULATIONS"


def _autosize(ws) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            v = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(v))
        ws.column_dimensions[col_letter].width = min(90, max(10, max_len + 2))


def _get_idx(headers: list[str], name: str) -> int:
    return headers.index(name)


def _write_headers(ws, headers: list[str]) -> None:
    ws.append(headers)
    for i in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=i)
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _val(row: list[str], idx: int) -> str:
    return row[idx] if idx < len(row) else ""


def _build_workbook(out_path: Path, rows: list[list[str]], headers: list[str], flavor: str) -> None:
    wb = Workbook()
    wb.remove(wb.active)

    idx_tb = _get_idx(headers, "Testbench Name")
    idx_spec_req = _get_idx(headers, "Key Metrics/Targets")
    idx_spec_ach = _get_idx(headers, "Achieved Value")
    idx_netlist = _get_idx(headers, "Netlist Path")
    idx_circuit = _get_idx(headers, "Circuit Netlist Path")
    idx_py = _get_idx(headers, "Python Scripts")
    idx_desc = _get_idx(headers, "Testbench Description")
    idx_known_bugs = _get_idx(headers, "Known Testbench Bugs + Fixes")
    idx_measured = _get_idx(headers, "How Spec Measured in Testbench")
    idx_params = _get_idx(headers, "Design Params Controlling Spec")
    idx_equation = _get_idx(headers, "Equation if Exist")
    idx_prop = _get_idx(headers, "Proportionalities")
    idx_learning = _get_idx(headers, "Learnings + Confidence %")
    idx_fix = _get_idx(headers, "Possible Future Fixes if Not Achieved")
    idx_trials = _get_idx(headers, "Future Trials/Investigations if Achieved")

    # 1) Handover Spec Summary
    ws1 = wb.create_sheet("Handover Spec Summary")
    summary_headers = [
        "Testbench Name",
        "Required Spec",
        "Achieved Spec",
        "Modification Date",
        "All Files Used to Run/Measure Spec",
    ]
    _write_headers(ws1, summary_headers)
    mod_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in rows:
        files_used = " | ".join(
            [
                f"TB Netlist: {_val(r, idx_netlist)}",
                f"Circuit Netlist: {_val(r, idx_circuit)}",
                f"Python: {_val(r, idx_py)}",
            ]
        )
        ws1.append([_val(r, idx_tb), _val(r, idx_spec_req), _val(r, idx_spec_ach), mod_date, files_used])
    ws1.freeze_panes = "A2"
    ws1.auto_filter.ref = f"A1:E{len(rows)+1}"
    _autosize(ws1)

    # 2) Testbench Handover
    ws2 = wb.create_sheet("Testbench Handover")
    tb_headers = [
        "Testbench Name",
        "Measured Spec within Testbench",
        "Python Scripts Used",
        "Spectre Netlists Used",
        "Verilog-A Scripts Used",
        "Testbench Current Issues",
        "Testbench Old Solved Issues (Issue + Solution)",
    ]
    _write_headers(ws2, tb_headers)
    for r in rows:
        va_used = "N/A"
        current_issues = "None known" if flavor == "system" else "MOS validation pending / not fully integrated yet"
        solved_issues_raw = _val(r, idx_known_bugs)
        solved_issues = solved_issues_raw if solved_issues_raw else "None documented"
        ws2.append(
            [
                _val(r, idx_tb),
                _val(r, idx_measured),
                _val(r, idx_py),
                _val(r, idx_netlist),
                va_used,
                current_issues,
                solved_issues,
            ]
        )
    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:G{len(rows)+1}"
    _autosize(ws2)

    # 3) Technical Specs Documentation
    ws3 = wb.create_sheet("Technical Specs Documentation")
    tech_headers = [
        "Testbench Name",
        "Parameters in Design that Control Spec",
        "Equation Controlling Spec",
        "Proportionalities (Direct/Inverse)",
        "Learnings + Confidence %",
        "Possible Future Fixes if Not Achieved",
        "Future Trials/Investigations/Optimization if Achieved",
    ]
    _write_headers(ws3, tech_headers)
    for r in rows:
        ws3.append(
            [
                _val(r, idx_tb),
                _val(r, idx_params),
                _val(r, idx_equation),
                _val(r, idx_prop),
                _val(r, idx_learning),
                _val(r, idx_fix),
                _val(r, idx_trials),
            ]
        )
    ws3.freeze_panes = "A2"
    ws3.auto_filter.ref = f"A1:G{len(rows)+1}"
    _autosize(ws3)

    wb.save(out_path)


def main() -> int:
    if not SRC_CSV.exists():
        print(f"Missing source CSV: {SRC_CSV}")
        return 1

    SYS_DIR.mkdir(parents=True, exist_ok=True)
    MOS_DIR.mkdir(parents=True, exist_ok=True)

    with open(SRC_CSV, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        rows = [row for row in reader]

    # System workbook: current achieved CP/LF runs
    sys_out = SYS_DIR / "CP_LF_SYSTEM_HANDOVER.xlsx"
    _build_workbook(sys_out, rows, headers, flavor="system")

    # MOS workbook: same CP/LF testbench framework, marked as MOS view
    mos_rows = [list(r) for r in rows]
    mos_out = MOS_DIR / "CP_LF_MOS_HANDOVER.xlsx"
    _build_workbook(mos_out, mos_rows, headers, flavor="mos")

    print(sys_out)
    print(mos_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

