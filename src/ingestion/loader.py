from pathlib import Path
from typing import Iterator

from pypdf import PdfReader


def load_pdf_pages(pdf_path: Path) -> Iterator[dict]:
    reader = PdfReader(str(pdf_path))
    relative = pdf_path.relative_to(pdf_path.parents[2])
    parts = relative.parts
    theme = parts[-2] if len(parts) >= 2 else "Unknown"

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            yield {
                "text": text,
                "source": str(pdf_path),
                "filename": pdf_path.name,
                "topic": pdf_path.stem,
                "theme": theme,
                "course": "Biology HL 2025",
                "page": page_number,
            }