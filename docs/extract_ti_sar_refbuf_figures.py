"""
Extract pages of the TI 5-GS/s 10-b 76-mW TI-SAR ADC paper as PNG images.

Usage (from project root):
    pip install pymupdf
    python docs/extract_ti_sar_refbuf_figures.py

This will create PNG images for each page under:
    ADC/Comparator/papers/ti_sar_5gs_10b_figs/

You can then pick the pages that contain the reference buffer /
reference distribution schematics and I can analyze those PNGs.
"""

import os
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError as e:
    raise SystemExit(
        "PyMuPDF (fitz) is not installed. Install it with:\n"
        "    pip install pymupdf\n"
        f"Original error: {e}"
    )


def export_ti_sar_pages_to_png():
    project_root = Path(__file__).resolve().parents[1]
    pdf_path = project_root / "ADC" / "Comparator" / "papers" / "A 5-GSs 10-b 76-mW Time-Interleaved SAR ADC.pdf"
    out_dir = project_root / "ADC" / "Comparator" / "papers" / "ti_sar_5gs_10b_figs"

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found at: {pdf_path}")

    out_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    print(f"Opened PDF: {pdf_path}, pages: {doc.page_count}")

    for i in range(doc.page_count):
        page = doc.load_page(i)
        zoom = 2.0  # 200% for clarity
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        out_path = out_dir / f"ti_sar_5gs_10b_page_{i+1:02d}.png"
        pix.save(out_path.as_posix())
        print(f"Saved page {i+1} -> {out_path}")

    print("Done. Now locate the page(s) with the reference buffer schematic and share the PNG path(s).")


if __name__ == "__main__":
    export_ti_sar_pages_to_png()

