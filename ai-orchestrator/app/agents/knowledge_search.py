from dataclasses import dataclass
from typing import Protocol


@dataclass
class RetrievedChunk:
    text: str
    score: float
    metadata: dict


class KnowledgeSearch(Protocol):
    def search(
        self, org_id: str, collection: str, query: str, top_k: int
    ) -> list[RetrievedChunk]: ...


class FakeKnowledgeSearch:
    """In-memory knowledge search for tests — returns canned chunks, records calls."""

    def __init__(self, chunks: list[RetrievedChunk] | None = None):
        self._chunks = chunks or []
        self.calls: list[tuple] = []

    def search(
        self, org_id: str, collection: str, query: str, top_k: int
    ) -> list[RetrievedChunk]:
        self.calls.append((org_id, collection, query, top_k))
        return list(self._chunks[:top_k])


class HttpKnowledgeSearch:  # pragma: no cover - requires knowledge-service
    """Dense retrieval over knowledge-service's /search endpoint."""

    def __init__(self, base_url: str):
        self._base_url = base_url.rstrip("/")

    def search(
        self, org_id: str, collection: str, query: str, top_k: int
    ) -> list[RetrievedChunk]:
        import httpx

        url = f"{self._base_url}/api/v1/search"
        resp = httpx.get(
            url,
            params={"query": query, "org_id": org_id, "collection": collection, "top_k": top_k},
            timeout=30.0,
        )
        resp.raise_for_status()
        matches = resp.json()["matches"]
        return [
            RetrievedChunk(
                text=m.get("text", ""),
                score=m.get("score", 0.0),
                metadata=m.get("metadata", {}),
            )
            for m in matches
        ]
