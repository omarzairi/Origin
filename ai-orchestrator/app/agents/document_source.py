from typing import Protocol


class DocumentNotFoundError(Exception):
    """Raised when a document's text cannot be located."""


class DocumentSource(Protocol):
    def get_text(self, org_id: str, file_id: str) -> str: ...


class HttpDocumentSource:
    """Fetches a document's extracted text from knowledge-service over HTTP."""

    def __init__(self, base_url: str):
        self._base_url = base_url.rstrip("/")

    def get_text(self, org_id: str, file_id: str) -> str:
        import httpx

        url = f"{self._base_url}/api/v1/documents/{file_id}/content"
        resp = httpx.get(url, params={"org_id": org_id}, timeout=30.0)
        if resp.status_code == 404:
            raise DocumentNotFoundError(file_id)
        resp.raise_for_status()
        return resp.json()["text"]


class FakeDocumentSource:
    """In-memory document text source for tests."""

    def __init__(self, texts: dict[str, str] | None = None):
        self._texts = texts or {}

    def get_text(self, org_id: str, file_id: str) -> str:
        if file_id not in self._texts:
            raise DocumentNotFoundError(file_id)
        return self._texts[file_id]
