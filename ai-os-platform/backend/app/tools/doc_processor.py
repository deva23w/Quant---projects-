"""Document processing tool — handles PDF, DOCX, CSV, XLSX."""

import os
import csv
import json

def process_document(path: str, operation: str = "read") -> str:
    """Process documents (PDF, DOCX, CSV, XLSX)."""
    if not os.path.exists(path):
        return f"Error: File not found: {path}"

    ext = os.path.splitext(path)[1].lower()

    try:
        if ext == ".csv":
            return _process_csv(path)
        elif ext == ".json":
            return _process_json(path)
        elif ext == ".txt" or ext == ".md":
            with open(path, 'r', encoding='utf-8', errors='replace') as f:
                return f"Content:\n{f.read()[:5000]}"
        elif ext == ".pdf":
            return _process_pdf(path)
        elif ext == ".docx":
            return _process_docx(path)
        elif ext == ".xlsx":
            return _process_xlsx(path)
        else:
            return f"Unsupported file type: {ext}"
    except Exception as e:
        return f"Error processing document: {str(e)}"

def _process_csv(path: str) -> str:
    with open(path, 'r') as f:
        reader = csv.reader(f)
        rows = list(reader)
    return f"CSV file with {len(rows)} rows:\n\n" + "\n".join(
        ", ".join(row) for row in rows[:50]
    )

def _process_json(path: str) -> str:
    with open(path, 'r') as f:
        data = json.load(f)
    return f"JSON content:\n{json.dumps(data, indent=2)[:5000]}"

def _process_pdf(path: str) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        text = ""
        for page in reader.pages[:10]:  # First 10 pages
            text += page.extract_text() or ""
        return f"PDF content ({len(reader.pages)} pages):\n{text[:5000]}"
    except ImportError:
        return "PDF processing requires pypdf library. Install with: pip install pypdf"

def _process_docx(path: str) -> str:
    try:
        from docx import Document
        doc = Document(path)
        text = "\n".join(p.text for p in doc.paragraphs[:100])
        return f"DOCX content:\n{text[:5000]}"
    except ImportError:
        return "DOCX processing requires python-docx library. Install with: pip install python-docx"

def _process_xlsx(path: str) -> str:
    try:
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True)
        result = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            result.append(f"Sheet: {sheet}")
            for row in ws.iter_rows(max_row=20, values_only=True):
                result.append(", ".join(str(c) for c in row if c is not None))
        return "\n".join(result[:5000])
    except ImportError:
        return "XLSX processing requires openpyxl library. Install with: pip install openpyxl"
