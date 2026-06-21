import mongomock
from fastapi.testclient import TestClient

from app.dependencies import get_producer, get_repo, get_storage
from app.main import app
from app.repositories.documents import DocumentsRepo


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


repo = DocumentsRepo(mongomock.MongoClient().db.documents)
storage = FakeStorage()
producer = FakeProducer()

app.dependency_overrides[get_repo] = lambda: repo
app.dependency_overrides[get_storage] = lambda: storage
app.dependency_overrides[get_producer] = lambda: producer

client = TestClient(app)


def test_upload_returns_202_and_status_is_queryable():
    resp = client.post(
        "/api/v1/documents",
        files={"file": ("note.md", b"# hello world", "text/markdown")},
        data={"org_id": "default"},
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "pending"
    file_id = body["file_id"]

    got = client.get(f"/api/v1/documents/{file_id}")
    assert got.status_code == 200
    assert got.json()["status"] == "pending"
    assert producer.events[0][0] == "file.uploaded"


def test_upload_unsupported_type_returns_400():
    resp = client.post(
        "/api/v1/documents",
        files={"file": ("x.png", b"\x89PNG", "image/png")},
        data={"org_id": "default"},
    )
    assert resp.status_code == 400


def test_get_unknown_document_returns_404():
    assert client.get("/api/v1/documents/missing").status_code == 404


def test_get_document_content_returns_extracted_text():
    file_id = "c1"
    storage.objects[f"default/{file_id}/note.md"] = b"# Title\n\nbody text"
    repo.create(
        file_id=file_id, org_id="default", filename="note.md", mime="text/markdown",
        kind="markdown", size=18, storage_key=f"default/{file_id}/note.md",
    )
    resp = client.get(f"/api/v1/documents/{file_id}/content")
    assert resp.status_code == 200
    assert "body text" in resp.json()["text"]


def test_get_document_content_unknown_returns_404():
    assert client.get("/api/v1/documents/missing/content").status_code == 404


def test_list_documents_returns_uploaded():
    # upload two docs, then list
    for name in ("a.md", "b.md"):
        client.post(
            "/api/v1/documents",
            files={"file": (name, b"# hi", "text/markdown")},
            data={"org_id": "default"},
        )
    resp = client.get("/api/v1/documents", params={"org_id": "default"})
    assert resp.status_code == 200
    docs = resp.json()["documents"]
    assert len(docs) >= 2
    assert {"file_id", "status", "kind", "filename", "chunk_count", "error"} <= docs[0].keys()
    filenames = {d["filename"] for d in docs}
    assert {"a.md", "b.md"} <= filenames


def test_list_documents_empty_for_unknown_org():
    resp = client.get("/api/v1/documents", params={"org_id": "nobody"})
    assert resp.status_code == 200
    assert resp.json()["documents"] == []
