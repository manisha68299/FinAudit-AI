import io

from pypdf import PdfReader


def read_text(filename: str, raw: bytes) -> str:
    """Turn an uploaded CSV, JSON or PDF into plain text."""
    if filename.lower().endswith(".pdf"):
        pages = PdfReader(io.BytesIO(raw)).pages
        return "\n".join(page.extract_text() or "" for page in pages).strip()
    return raw.decode("utf-8-sig", errors="replace").strip()
