from pathlib import Path

from docx import Document
from pypdf import PdfReader


def _extract_pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text and page_text.strip():
            pages.append(page_text.strip())
    return "\n".join(pages)


def _extract_docx_text(path: Path) -> str:
    doc = Document(str(path))
    parts = [para.text.strip() for para in doc.paragraphs if para.text and para.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_resume(resume: str | Path) -> str:
    """Extract plain text from a PDF or DOCX resume file."""
    path = Path(resume)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Resume file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        resume_text = _extract_pdf_text(path)
    elif suffix == ".docx":
        resume_text = _extract_docx_text(path)
    else:
        raise ValueError(f"Unsupported resume format '{suffix}'. Supported formats: .pdf, .docx")

    if not resume_text.strip():
        raise ValueError(f"No readable text could be extracted from resume: {path}")

    return resume_text
