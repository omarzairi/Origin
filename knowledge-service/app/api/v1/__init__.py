"""Knowledge API v1.

Stub — endpoints return 501 until ingestion + search are implemented.
"""
from fastapi import APIRouter, HTTPException, status

router = APIRouter(tags=["knowledge"])


@router.post("/documents")
async def upload_document(org_id: str):
    """Upload a file for ingestion (PDF/DOCX/audio/video). Emits file.ingestion.events."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Ingestion not yet implemented")


@router.get("/search")
async def semantic_search(org_id: str, query: str, top_k: int = 5):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Semantic search not yet implemented")
