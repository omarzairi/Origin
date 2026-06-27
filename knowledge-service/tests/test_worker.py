import mongomock

from app.embeddings.stub import StubEmbeddingProvider
from app.events.schema import EventType, build_event
from app.repositories.documents import DocumentsRepo
from app.vectorstore.qdrant_store import QdrantStore
from app.worker import IngestionPipeline


class FakeStorage:
    def __init__(self):
        self.objects = {}

    def put(self, key, data, content_type):
        self.objects[key] = data

    def get(self, key):
        return self.objects[key]

    def delete(self, key):
        self.objects.pop(key, None)


class FakeProducer:
    def __init__(self):
        self.events = []

    def emit(self, event_type, org_id, data):
        self.events.append((event_type, org_id, data))


class FakeQdrant:
    def __init__(self):
        self.collections = {}
        self.points = {}

    def collection_exists(self, collection_name):
        return collection_name in self.collections

    def create_collection(self, collection_name, vectors_config):
        self.collections[collection_name] = vectors_config.size

    def upsert(self, collection_name, points):
        self.points.setdefault(collection_name, []).extend(points)


def build_pipeline():
    repo = DocumentsRepo(mongomock.MongoClient().db.documents)
    storage = FakeStorage()
    provider = StubEmbeddingProvider(dimension=16)
    vectorstore = QdrantStore(FakeQdrant(), provider)
    producer = FakeProducer()
    pipeline = IngestionPipeline(
        storage=storage, repo=repo, embedder=provider, vectorstore=vectorstore,
        producer=producer, chunk_size=20, chunk_overlap=5,
    )
    return pipeline, repo, storage, producer, vectorstore


def seed_uploaded(repo, storage, *, file_id, org_id, filename, kind, content):
    key = f"{org_id}/{file_id}/{filename}"
    storage.put(key, content, "text/markdown")
    repo.create(
        file_id=file_id, org_id=org_id, filename=filename, mime="text/markdown",
        kind=kind, size=len(content), storage_key=key,
    )


def test_pipeline_indexes_document_and_marks_indexed():
    pipeline, repo, storage, producer, vectorstore = build_pipeline()
    seed_uploaded(
        repo, storage, file_id="f1", org_id="default", filename="note.md",
        kind="markdown", content=b"abcdefghij" * 5,
    )
    event = build_event(EventType.UPLOADED, "default", {"file_id": "f1", "kind": "markdown"})

    pipeline.handle(event)

    rec = repo.get("f1")
    assert rec["status"] == "indexed"
    assert rec["chunk_count"] > 0
    assert vectorstore._client.points["org_default_documents"]
    emitted = [e[0] for e in producer.events]
    assert EventType.PARSED in emitted
    assert EventType.INDEXED in emitted


def test_pipeline_ignores_non_uploaded_events():
    pipeline, repo, storage, producer, _ = build_pipeline()
    pipeline.handle(build_event(EventType.INDEXED, "default", {"file_id": "x", "kind": "pdf"}))
    assert producer.events == []


def test_pipeline_marks_failed_on_missing_record():
    pipeline, repo, storage, producer, _ = build_pipeline()
    event = build_event(EventType.UPLOADED, "default", {"file_id": "ghost", "kind": "markdown"})
    pipeline.handle(event)
    # No record to index → emits file.failed, never file.indexed.
    emitted = [e[0] for e in producer.events]
    assert EventType.FAILED in emitted
    assert EventType.INDEXED not in emitted
    failed = [e for e in producer.events if e[0] == EventType.FAILED][0]
    assert failed[2]["kind"] == "markdown"
