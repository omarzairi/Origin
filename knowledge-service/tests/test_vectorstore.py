import pytest

from app.chunking import Chunk
from app.embeddings.stub import StubEmbeddingProvider
from app.vectorstore.qdrant_store import (
    QdrantStore,
    collection_for_org,
    point_id,
)


class FakeQdrant:
    def __init__(self):
        self.collections: dict[str, int] = {}
        self.points: dict[str, list] = {}

    def collection_exists(self, collection_name: str) -> bool:
        return collection_name in self.collections

    def create_collection(self, collection_name, vectors_config):
        self.collections[collection_name] = vectors_config.size

    def upsert(self, collection_name, points):
        self.points.setdefault(collection_name, []).extend(points)


def test_collection_naming():
    assert collection_for_org("default") == "org_default_documents"


def test_point_id_is_deterministic():
    assert point_id("f1", 0) == point_id("f1", 0)
    assert point_id("f1", 0) != point_id("f1", 1)
    assert point_id("f1", 0) != point_id("f2", 0)


def test_ensure_collection_uses_provider_dimension():
    provider = StubEmbeddingProvider(dimension=16)
    fake = FakeQdrant()
    store = QdrantStore(fake, provider)
    store.ensure_collection("org_default_documents")
    assert fake.collections["org_default_documents"] == 16


def test_upsert_chunks_writes_points_with_payload():
    provider = StubEmbeddingProvider(dimension=16)
    fake = FakeQdrant()
    store = QdrantStore(fake, provider)
    chunks = [Chunk(0, "a"), Chunk(1, "b")]
    vectors = provider.embed([c.text for c in chunks])
    store.upsert_chunks(
        "org_default_documents",
        file_id="f1",
        org_id="default",
        chunks=chunks,
        vectors=vectors,
    )
    points = fake.points["org_default_documents"]
    assert len(points) == 2
    assert points[0].payload == {
        "file_id": "f1",
        "chunk_index": 0,
        "text": "a",
        "org_id": "default",
    }
    assert points[1].payload == {
        "file_id": "f1",
        "chunk_index": 1,
        "text": "b",
        "org_id": "default",
    }


def test_upsert_chunks_length_mismatch_raises():
    provider = StubEmbeddingProvider(dimension=16)
    store = QdrantStore(FakeQdrant(), provider)
    chunks = [Chunk(0, "a"), Chunk(1, "b")]
    vectors = provider.embed(["a"])  # 1 vector for 2 chunks
    with pytest.raises(ValueError):
        store.upsert_chunks(
            "org_default_documents", file_id="f1", org_id="default",
            chunks=chunks, vectors=vectors,
        )


def test_ensure_collection_is_idempotent():
    provider = StubEmbeddingProvider(dimension=16)
    fake = FakeQdrant()
    store = QdrantStore(fake, provider)
    store.ensure_collection("org_default_documents")
    store.ensure_collection("org_default_documents")
    assert fake.collections["org_default_documents"] == 16
