from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.config import settings
from app.dependencies import get_producer, get_repo, get_storage
from app.events.producer import Producer
from app.extraction import extract_text
from app.ingestion.service import (
    FileTooLargeError,
    UnsupportedKindError,
    ingest_upload,
)
from app.repositories.documents import DocumentsRepo
from app.storage.base import Storage

router = APIRouter(tags=["documents"])


@router.post("/documents", status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile,
    org_id: str = Form("default"),
    storage: Storage = Depends(get_storage),  # noqa: B008
    repo: DocumentsRepo = Depends(get_repo),  # noqa: B008
    producer: Producer = Depends(get_producer),  # noqa: B008
) -> dict:
    data = await file.read()
    try:
        return await run_in_threadpool(
            ingest_upload,
            filename=file.filename or "upload",
            content_type=file.content_type or "application/octet-stream",
            data=data,
            org_id=org_id,
            storage=storage,
            repo=repo,
            producer=producer,
            max_bytes=settings.max_upload_bytes,
        )
    except UnsupportedKindError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except FileTooLargeError as exc:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(exc)) from exc


@router.get("/documents")
async def list_documents(
    org_id: str = Query("default", min_length=1),
    limit: int = Query(50, ge=1, le=200),
    repo: DocumentsRepo = Depends(get_repo),  # noqa: B008
) -> dict:
    records = await run_in_threadpool(repo.list, org_id, limit)
    return {
        "documents": [
            {
                "file_id": r["_id"],
                "status": r["status"],
                "kind": r["kind"],
                "filename": r["filename"],
                "chunk_count": r["chunk_count"],
                "error": r["error"],
            }
            for r in records
        ]
    }


@router.get("/documents/{file_id}")
async def get_document(
    file_id: str,
    repo: DocumentsRepo = Depends(get_repo),  # noqa: B008
) -> dict:
    rec = await run_in_threadpool(repo.get, file_id)
    if rec is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "document not found")
    return {
        "file_id": rec["_id"],
        "status": rec["status"],
        "kind": rec["kind"],
        "filename": rec["filename"],
        "chunk_count": rec["chunk_count"],
        "error": rec["error"],
    }


@router.get("/documents/{file_id}/content")
async def get_document_content(
    file_id: str,
    repo: DocumentsRepo = Depends(get_repo),  # noqa: B008
    storage: Storage = Depends(get_storage),  # noqa: B008
) -> dict:
    rec = await run_in_threadpool(repo.get, file_id)
    if rec is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "document not found")
    data = await run_in_threadpool(storage.get, rec["storage_key"])
    text = await run_in_threadpool(extract_text, data, rec["kind"])
    return {"text": text}
