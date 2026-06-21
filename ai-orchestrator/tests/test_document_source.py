import pytest

from app.agents.document_source import (
    DocumentNotFoundError,
    FakeDocumentSource,
    HttpDocumentSource,
)


def test_fake_document_source_returns_and_raises():
    src = FakeDocumentSource({"f1": "prd body"})
    assert src.get_text("default", "f1") == "prd body"
    with pytest.raises(DocumentNotFoundError):
        src.get_text("default", "missing")


def test_http_document_source_returns_text(monkeypatch):
    import httpx

    class FakeResp:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {"text": "hello prd"}

    monkeypatch.setattr(httpx, "get", lambda url, params, timeout: FakeResp())
    src = HttpDocumentSource("http://kb:8002")
    assert src.get_text("default", "f1") == "hello prd"


def test_http_document_source_404_raises(monkeypatch):
    import httpx

    class FakeResp:
        status_code = 404

        def raise_for_status(self):
            raise AssertionError("should not be called on 404")

        def json(self):
            return {}

    monkeypatch.setattr(httpx, "get", lambda url, params, timeout: FakeResp())
    src = HttpDocumentSource("http://kb:8002")
    with pytest.raises(DocumentNotFoundError):
        src.get_text("default", "missing")
