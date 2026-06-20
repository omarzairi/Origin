import uuid
from dataclasses import dataclass

from app.embeddings.base import EmbeddingProvider
from app.vectorstore.qdrant_store import QdrantStore, collection_for


@dataclass
class Match:
    id: str
    score: float
    text: str
    metadata: dict


class Retriever:
    """Dense retrieval + single-text indexing over Qdrant collections."""

    def __init__(self, embedder: EmbeddingProvider, store: QdrantStore):
        self._embedder = embedder
        self._store = store

    def search(
        self, org_id: str, collection: str, query: str, top_k: int = 5
    ) -> list[Match]:
        vector = self._embedder.embed([query])[0]
        points = self._store.search(collection_for(org_id, collection), vector, top_k)
        matches: list[Match] = []
        for p in points:
            payload = p.payload or {}
            matches.append(
                Match(id=str(p.id), score=p.score, text=payload.get("text", ""), metadata=payload)
            )
        return matches

    def add_text(
        self, org_id: str, collection: str, text: str, metadata: dict
    ) -> str:
        vector = self._embedder.embed([text])[0]
        point_id = str(uuid.uuid4())
        payload = {**metadata, "text": text, "org_id": org_id}
        self._store.add_point(collection_for(org_id, collection), point_id, vector, payload)
        return point_id
