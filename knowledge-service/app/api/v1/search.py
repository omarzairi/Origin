from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool

from app.dependencies import get_retriever
from app.retrieval.retriever import Retriever

router = APIRouter(tags=["search"])


@router.get("/search")
async def search(
    query: str = Query(..., min_length=1),
    org_id: str = Query("default", min_length=1),
    collection: str = Query("documents", min_length=1),
    top_k: int = Query(5, ge=1, le=50),
    retriever: Retriever = Depends(get_retriever),  # noqa: B008 - FastAPI dependency
) -> dict:
    matches = await run_in_threadpool(retriever.search, org_id, collection, query, top_k)
    return {"matches": [asdict(m) for m in matches]}
