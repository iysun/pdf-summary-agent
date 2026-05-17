from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from app.config import settings


def extract_text_from_bytes(data: bytes, max_chars: int | None = None) -> str:
    reader = PdfReader(BytesIO(data))
    parts: list[str] = []
    limit = max_chars or settings.max_pdf_chars

    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text.strip())
        if sum(len(p) for p in parts) >= limit:
            break

    full = "\n\n".join(parts)
    if len(full) > limit:
        full = full[:limit] + "\n\n[文本已截断]"
    return full.strip()


def extract_text_from_path(path: Path, max_chars: int | None = None) -> str:
    return extract_text_from_bytes(path.read_bytes(), max_chars=max_chars)
