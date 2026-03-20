#!/usr/bin/env python3
"""
Convert all PDF pages in ADC/Comparator/papers into PNG images for schematic/figure analysis.

Output structure:
  ADC/Comparator/figures/<pdf_basename>_p<page_index+1>.png

Uses PyMuPDF (fitz), which is already available in this environment.
"""

from __future__ import annotations

import os
from pathlib import Path

import fitz  # PyMuPDF


ROOT = Path(__file__).resolve().parents[2]  # .../circuit_agent
PAPERS_DIR = ROOT / "ADC" / "Comparator" / "papers"
FIG_DIR = ROOT / "ADC" / "Comparator" / "figures"


def export_pdf(pdf_path: Path, dpi: int = 300) -> None:
    rel = pdf_path.relative_to(ROOT)
    print(f"[*] Exporting {rel}")
    doc = fitz.open(pdf_path)
    base = pdf_path.stem

    for page_index in range(len(doc)):
        page = doc.load_page(page_index)
        mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        out_name = f"{base}_p{page_index+1}.png"
        out_path = FIG_DIR / out_name
        FIG_DIR.mkdir(parents=True, exist_ok=True)
        pix.save(out_path.as_posix())
        print(f"    -> {out_path.relative_to(ROOT)}")

    doc.close()


def main() -> int:
    if not PAPERS_DIR.exists():
        print(f"[!] Papers directory not found: {PAPERS_DIR}")
        return 1

    pdfs = sorted(PAPERS_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"[!] No PDFs found in {PAPERS_DIR}")
        return 1

    print(f"Root:    {ROOT}")
    print(f"Papers:  {PAPERS_DIR.relative_to(ROOT)}")
    print(f"Figures: {FIG_DIR.relative_to(ROOT)}")
    print(f"Found {len(pdfs)} PDF(s). Converting each page to PNG at 300 dpi...\n")

    for pdf in pdfs:
        try:
            export_pdf(pdf)
        except Exception as e:
            print(f"[!] Failed on {pdf.name}: {e}")

    print("\n[+] Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

