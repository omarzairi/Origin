import io

from docx import Document
from pypdf import PdfReader

SUPPORTED_KINDS = {"pdf", "docx", "markdown"}

_CONTENT_TYPE_KIND = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/markdown": "markdown",
    "text/x-markdown": "markdown",
    "text/plain": "markdown",
}

_EXTENSION_KIND = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".md": "markdown",
    ".markdown": "markdown",
    ".txt": "markdown",
}


def kind_for_upload(content_type: str, filename: str) -> str | None:
    """Resolve an upload to a contract `kind`, preferring content-type then extension."""
    if content_type in _CONTENT_TYPE_KIND:
        return _CONTENT_TYPE_KIND[content_type]
    lowered = filename.lower()
    for ext, kind in _EXTENSION_KIND.items():
        if lowered.endswith(ext):
            return kind
    return None


def _extract_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _extract_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs)


def _extract_markdown(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


_EXTRACTORS = {
    "pdf": _extract_pdf,
    "docx": _extract_docx,
    "markdown": _extract_markdown,
}


def extract_text(data: bytes, kind: str) -> str:
    if kind not in _EXTRACTORS:
        raise ValueError(f"unsupported kind: {kind}")
    return _EXTRACTORS[kind](data)
