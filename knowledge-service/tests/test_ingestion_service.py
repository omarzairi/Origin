import mongomock
import pytest

from app.ingestion.service import (
    FileTooLargeError,
    UnsupportedKindError,
    ingest_upload,
)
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


def make_repo():
    return DocumentsRepo(mongomock.MongoClient().db.documents)


def test_ingest_upload_stores_persists_and_emits():
    storage, producer, repo = FakeStorage(), FakeProducer(), make_repo()
    result = ingest_upload(
        filename="spec.md", content_type="text/markdown", data=b"# hi",
        org_id="default", storage=storage, repo=repo, producer=producer,
        max_bytes=1000,
    )
    assert result["status"] == "pending"
    assert result["kind"] == "markdown"
    key = f"default/{result['file_id']}/spec.md"
    assert storage.objects[key] == b"# hi"
    assert repo.get(result["file_id"])["status"] == "pending"
    assert producer.events[0][0] == "file.uploaded"
    assert producer.events[0][2]["file_id"] == result["file_id"]
    assert producer.events[0][2]["kind"] == "markdown"


def test_unsupported_kind_rejected_before_storing():
    storage, producer, repo = FakeStorage(), FakeProducer(), make_repo()
    with pytest.raises(UnsupportedKindError):
        ingest_upload(
            filename="x.png", content_type="image/png", data=b"x",
            org_id="default", storage=storage, repo=repo, producer=producer,
            max_bytes=1000,
        )
    assert storage.objects == {}
    assert producer.events == []


def test_oversize_rejected():
    storage, producer, repo = FakeStorage(), FakeProducer(), make_repo()
    with pytest.raises(FileTooLargeError):
        ingest_upload(
            filename="big.md", content_type="text/markdown", data=b"x" * 11,
            org_id="default", storage=storage, repo=repo, producer=producer,
            max_bytes=10,
        )
