import uuid

from qdrant_client.models import Distance, PointStruct, VectorParams

from app.chunking import Chunk
from app.config import settings
from app.embeddings.base import EmbeddingProvider

_NAMESPACE = uuid.UUID("00000000-0000-0000-0000-0000000d0c5e")  # stable app namespace


def collection_for_org(org_id: str) -> str:
    return f"org_{org_id}_documents"


def point_id(file_id: str, chunk_index: int) -> str:
    return str(uuid.uuid5(_NAMESPACE, f"{file_id}:{chunk_index}"))


class QdrantStore:
    def __init__(self, client, provider: EmbeddingProvider):
        self._client = client
        self._provider = provider

    def ensure_collection(self, collection: str) -> None:
        if not self._client.collection_exists(collection):
            self._client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(
                    size=self._provider.dimension, distance=Distance.COSINE
                ),
            )

    def upsert_chunks(
        self,
        collection: str,
        *,
        file_id: str,
        org_id: str,
        chunks: list[Chunk],
        vectors: list[list[float]],
    ) -> None:
        points = [
            PointStruct(
                id=point_id(file_id, chunk.index),
                vector=vector,
                payload={
                    "file_id": file_id,
                    "chunk_index": chunk.index,
                    "text": chunk.text,
                    "org_id": org_id,
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        self._client.upsert(collection_name=collection, points=points)


def build_qdrant_store(provider: EmbeddingProvider) -> QdrantStore:
    from qdrant_client import QdrantClient

    return QdrantStore(QdrantClient(url=settings.qdrant_url), provider)
