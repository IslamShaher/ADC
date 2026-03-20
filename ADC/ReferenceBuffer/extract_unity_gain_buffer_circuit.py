#!/usr/bin/env python3
"""
Extract circuit from "a-new-lowvoltage-cmos-unitygain-buffer.pdf"
Extract pages as images, extract text, and create netlist
"""

import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False
    print("[!] PyMuPDF (fitz) not available. Install with: pip install pymupdf")

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False
    print("[!] pdfplumber not available. Install with: pip install pdfplumber")

def extract_pdf_pages_to_images(pdf_path, output_dir):
    """Extract all PDF pages as PNG images"""
    if not HAS_FITZ:
        print("Cannot extract images: PyMuPDF not available")
        return []
    
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    doc = fitz.open(pdf_path)
    print(f"Opened PDF: {pdf_path}, pages: {doc.page_count}")
    
    image_files = []
    for i in range(doc.page_count):
        page = doc.load_page(i)
        zoom = 2.0  # 200% for clarity
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        
        out_path = output_dir / f"unity_gain_buffer_page_{i+1:02d}.png"
        pix.save(out_path.as_posix())
        image_files.append(out_path)
        print(f"Saved page {i+1} -> {out_path}")
    
    doc.close()
    return image_files

def extract_pdf_text(pdf_path):
    """Extract text from PDF"""
    pdf_path = Path(pdf_path)
    text_content = []
    
    if HAS_PDFPLUMBER:
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text()
                    if text:
                        text_content.append(f"=== Page {page_num} ===\n{text}\n")
        except Exception as e:
            print(f"Error with pdfplumber: {e}")
    
    if not text_content and HAS_FITZ:
        try:
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                if text:
                    text_content.append(f"=== Page {page_num + 1} ===\n{text}\n")
            doc.close()
        except Exception as e:
            print(f"Error with PyMuPDF: {e}")
    
    return "\n".join(text_content)

def analyze_circuit_from_text(text):
    """Analyze text to extract circuit information"""
    print("\n" + "="*70)
    print("Analyzing Circuit from Paper Text")
    print("="*70)
    
    # Look for key circuit elements
    keywords = {
        'NMOS': ['nmos', 'n-channel', 'nmosfet', 'nmos transistor'],
        'PMOS': ['pmos', 'p-channel', 'pmosfet', 'pmos transistor'],
        'Current Source': ['current source', 'current sink', 'bias current', 'ibias'],
        'Unity Gain': ['unity gain', 'gain = 1', 'voltage follower', 'buffer'],
        'Low Voltage': ['low voltage', 'low supply', '1.0v', '1v', '0.5v'],
        'Source Follower': ['source follower', 'common drain']
    }
    
    text_lower = text.lower()
    
    print("\nKey Circuit Elements Found:")
    for category, terms in keywords.items():
        found = [term for term in terms if term in text_lower]
        if found:
            print(f"  {category}: {', '.join(found[:3])}")
    
    # Look for device sizes
    size_patterns = [
        r'w\s*=\s*([\d.]+)\s*[μmum]',
        r'width\s*=\s*([\d.]+)\s*[μmum]',
        r'([\d.]+)\s*[μmum]\s*/\s*([\d.]+)\s*[μmum]',  # W/L ratio
    ]
    
    print("\nDevice Sizes Found:")
    for pattern in size_patterns:
        import re
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            print(f"  {matches[:5]}")
    
    return text

def main():
    # Find PDF
    pdf_path = Path("ADC/ReferenceBuffer/a-new-lowvoltage-cmos-unitygain-buffer.pdf")
    if not pdf_path.exists():
        pdf_path = Path("ADC/TimeInterleaveMUX/papers/a-new-lowvoltage-cmos-unitygain-buffer.pdf")
    
    if not pdf_path.exists():
        print(f"Error: PDF not found. Searched:")
        print(f"  - ADC/ReferenceBuffer/a-new-lowvoltage-cmos-unitygain-buffer.pdf")
        print(f"  - ADC/TimeInterleaveMUX/papers/a-new-lowvoltage-cmos-unitygain-buffer.pdf")
        sys.exit(1)
    
    print(f"Found PDF: {pdf_path}")
    
    # Extract pages as images
    output_dir = Path("ADC/ReferenceBuffer/unity_gain_buffer_figures")
    print("\n" + "="*70)
    print("Extracting PDF Pages as Images")
    print("="*70)
    image_files = extract_pdf_pages_to_images(pdf_path, output_dir)
    print(f"\nExtracted {len(image_files)} page images")
    
    # Extract text
    print("\n" + "="*70)
    print("Extracting Text from PDF")
    print("="*70)
    text = extract_pdf_text(pdf_path)
    
    # Save text
    text_file = output_dir / "extracted_text.txt"
    with open(text_file, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"\nText saved to: {text_file}")
    
    # Analyze circuit
    analyze_circuit_from_text(text)
    
    print("\n" + "="*70)
    print("Next Steps:")
    print("="*70)
    print("1. Review extracted images in:", output_dir)
    print("2. Review extracted text in:", text_file)
    print("3. Identify circuit schematic from images")
    print("4. Create netlist based on circuit topology")
    print("5. Simulate the circuit")

if __name__ == "__main__":
    main()
