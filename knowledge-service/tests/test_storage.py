from app.storage.base import Storage


class InMemoryStorage:
    """Reference implementation used to prove the Storage interface shape."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = data

    def get(self, key: str) -> bytes:
        return self.objects[key]

    def delete(self, key: str) -> None:
        self.objects.pop(key, None)


def test_inmemory_storage_satisfies_protocol():
    s: Storage = InMemoryStorage()
    s.put("k", b"hello", "text/plain")
    assert s.get("k") == b"hello"
    s.delete("k")
    assert "k" not in s.objects


def test_minio_storage_constructs_without_network():
    from app.storage.minio import MinioStorage

    store = MinioStorage("http://localhost:9000", "k", "s", "bucket")
    # boto3 client is lazy; constructing it must not require a live server.
    assert store._bucket == "bucket"
