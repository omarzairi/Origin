import uuid

from app.events.producer import Producer
from app.events.schema import EventType
from app.extraction import kind_for_upload
from app.repositories.documents import DocumentsRepo
from app.storage.base import Storage


class UnsupportedKindError(Exception):
    """Raised when the upload's content type / extension is not ingestible."""


class FileTooLargeError(Exception):
    """Raised when the upload exceeds the configured size limit."""


def ingest_upload(
    *,
    filename: str,
    content_type: str,
    data: bytes,
    org_id: str,
    storage: Storage,
    repo: DocumentsRepo,
    producer: Producer,
    max_bytes: int,
) -> dict:
    kind = kind_for_upload(content_type, filename)
    if kind is None:
        raise UnsupportedKindError(f"unsupported upload: {content_type} / {filename}")
    if len(data) > max_bytes:
        raise FileTooLargeError(f"file exceeds {max_bytes} bytes")

    file_id = str(uuid.uuid4())
    storage_key = f"{org_id}/{file_id}/{filename}"
    storage.put(storage_key, data, content_type)
    repo.create(
        file_id=file_id, org_id=org_id, filename=filename, mime=content_type,
        kind=kind, size=len(data), storage_key=storage_key,
    )
    producer.emit(
        EventType.UPLOADED,
        org_id,
        {"file_id": file_id, "kind": kind, "filename": filename},
    )
    return {"file_id": file_id, "status": "pending", "kind": kind}
