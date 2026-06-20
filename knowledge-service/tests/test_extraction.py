import io

import pytest
from docx import Document

from app.extraction import SUPPORTED_KINDS, extract_text, kind_for_upload


def test_supported_kinds():
    assert SUPPORTED_KINDS == {"pdf", "docx", "markdown"}


@pytest.mark.parametrize(
    "content_type,filename,expected",
    [
        ("application/pdf", "a.pdf", "pdf"),
        (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document",
            "a.docx",
            "docx",
        ),
        ("text/markdown", "a.md", "markdown"),
        ("text/plain", "a.txt", "markdown"),
        ("image/png", "a.png", None),
    ],
)
def test_kind_for_upload(content_type, filename, expected):
    assert kind_for_upload(content_type, filename) == expected


def test_extract_markdown():
    assert "hello world" in extract_text(b"# title\n\nhello world", "markdown")


def test_extract_docx_roundtrip():
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("first line")
    doc.add_paragraph("second line")
    doc.save(buf)
    text = extract_text(buf.getvalue(), "docx")
    assert "first line" in text
    assert "second line" in text


def test_extract_pdf_uses_pypdf(monkeypatch):
    class FakePage:
        def extract_text(self):
            return "pdf page text"

    class FakeReader:
        def __init__(self, *_args, **_kwargs):
            self.pages = [FakePage(), FakePage()]

    monkeypatch.setattr("app.extraction.PdfReader", FakeReader)
    text = extract_text(b"%PDF-fake", "pdf")
    assert text.count("pdf page text") == 2


def test_extract_unknown_kind_raises():
    with pytest.raises(ValueError):
        extract_text(b"x", "audio")
