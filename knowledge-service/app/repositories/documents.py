from datetime import UTC, datetime

from pymongo.collection import Collection

VALID_STATUSES = {"pending", "processing", "indexed", "failed"}


def _now() -> datetime:
    return datetime.now(UTC)


class DocumentsRepo:
    """CRUD + lifecycle for the `documents` metadata collection.

    `_id` is the `file_id` carried in file.ingestion.events.
    """

    def __init__(self, collection: Collection):
        self._c = collection

    def create(
        self,
        *,
        file_id: str,
        org_id: str,
        filename: str,
        mime: str,
        kind: str,
        size: int,
        storage_key: str,
    ) -> None:
        now = _now()
        self._c.insert_one(
            {
                "_id": file_id,
                "org_id": org_id,
                "filename": filename,
                "mime": mime,
                "kind": kind,
                "size": size,
                "storage_key": storage_key,
                "status": "pending",
                "chunk_count": 0,
                "error": None,
                "created_at": now,
                "updated_at": now,
            }
        )

    def set_status(
        self,
        file_id: str,
        status: str,
        *,
        chunk_count: int | None = None,
        error: str | None = None,
    ) -> None:
        if status not in VALID_STATUSES:
            raise ValueError(f"invalid status: {status}")
        update: dict[str, object] = {"status": status, "updated_at": _now()}
        if chunk_count is not None:
            update["chunk_count"] = chunk_count
        if error is not None:
            update["error"] = error
        self._c.update_one({"_id": file_id}, {"$set": update})

    def get(self, file_id: str) -> dict | None:
        return self._c.find_one({"_id": file_id})

    def list(self, org_id: str, limit: int = 50) -> list[dict]:
        from pymongo import DESCENDING
        cursor = (
            self._c.find({"org_id": org_id})
            .sort("created_at", DESCENDING)
            .limit(limit)
        )
        return list(cursor)
