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


def test_ensure_bucket_creates_when_missing():
    from botocore.exceptions import ClientError

    from app.storage.minio import MinioStorage

    store = MinioStorage("http://localhost:9000", "k", "s", "bucket")

    class FakeClient:
        def __init__(self):
            self.created = False

        def head_bucket(self, Bucket):
            raise ClientError({"Error": {"Code": "404"}}, "HeadBucket")

        def create_bucket(self, Bucket):
            self.created = True

    fake = FakeClient()
    store._client = fake
    store.ensure_bucket()
    assert fake.created is True


def test_ensure_bucket_reraises_non_404():
    import pytest
    from botocore.exceptions import ClientError

    from app.storage.minio import MinioStorage

    store = MinioStorage("http://localhost:9000", "k", "s", "bucket")

    class FakeClient:
        def head_bucket(self, Bucket):
            raise ClientError({"Error": {"Code": "403"}}, "HeadBucket")

        def create_bucket(self, Bucket):
            raise AssertionError("must not create bucket on 403")

    store._client = FakeClient()
    with pytest.raises(ClientError):
        store.ensure_bucket()
