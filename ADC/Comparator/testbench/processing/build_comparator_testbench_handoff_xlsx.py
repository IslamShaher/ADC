#!/usr/bin/env python3
"""
Build an Excel workbook documenting comparator testbenches, similar to CDAC_TESTBENCH_HANDOFF.

Output:
  docs/COMPARATOR_TESTBENCH_HANDOFF.xlsx
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[4]  # .../circuit_agent
DOCS_DIR = ROOT / "docs"


def _autosize(ws) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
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


def main() -> int:
    DOCS_DIR.mkdir(exist_ok=True)
    out_xlsx = DOCS_DIR / "COMPARATOR_TESTBENCH_HANDOFF.xlsx"

    wb = Workbook()
    wb.remove(wb.active)

    # StartHere sheet
    ws0 = wb.create_sheet("StartHere")
    ws0["A1"] = "Comparator Testbench Handoff (auto-generated)"
    ws0["A1"].font = Font(bold=True, size=14)
    ws0["A3"] = "Generated at"
    ws0["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ws0["A4"] = "Workspace root"
    ws0["B4"] = str(ROOT)
    ws0["A6"] = "Recommended order for comparator characterization"
    ws0["A6"].font = Font(bold=True)
    lines = [
        "1) Run delay testbench: spectre ADC/Comparator/testbench/netlists/tb_cmp_doubletail_delay.scs",
        "2) Inspect outp/outn vs clk to estimate decision time at vstep=5 mV.",
        "3) Later: add DC/Monte Carlo TBs for offset and noise, and a CDAC-loaded TB for kickback.",
    ]
    for i, s in enumerate(lines, start=7):
        ws0[f"A{i}"] = s
    ws0.column_dimensions["A"].width = 130

    # Testbenches sheet
    ws_tb = wb.create_sheet("Testbenches")
    rows = [
        [
            1,
            "CMP_DELAY_DT",
            "Double-tail dynamic comparator delay",
            "ADC/Comparator/testbench/netlists/tb_cmp_doubletail_delay.scs",
            "spectre ADC/Comparator/testbench/netlists/tb_cmp_doubletail_delay.scs",
            "Delay vs input overdrive; basic functionality",
            "tdelay at given vstep, correct polarity at outp/outn",
            "Delay<1ns @ |ΔVin|≈0.5 LSB; correct decision",
            "Planned",
        ],
    ]
    _write_table(
        ws_tb,
        headers=[
            "Order",
            "TB_ID",
            "Description",
            "Testbench_Netlist",
            "Simulation_Command",
            "Key_Metrics",
            "Specification_Target",
            "Acceptance_Criteria",
            "Status",
        ],
        rows=rows,
    )

    wb.save(out_xlsx)
    print(out_xlsx)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

