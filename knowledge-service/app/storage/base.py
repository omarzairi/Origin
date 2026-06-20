from typing import Protocol


class Storage(Protocol):
    """Blob storage for raw uploaded files, keyed by an opaque string."""

    def put(self, key: str, data: bytes, content_type: str) -> None: ...

    def get(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None: ...
