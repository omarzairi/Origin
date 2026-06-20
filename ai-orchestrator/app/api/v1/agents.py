from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.agents.document_source import DocumentNotFoundError, DocumentSource
from app.agents.pm.graph import run_pm_agent
from app.agents.pm.planner import Planner
from app.dependencies import get_document_source, get_planner

router = APIRouter(tags=["agents"])


class PMPlanRequest(BaseModel):
    org_id: str = "default"
    prd_text: str | None = None
    file_id: str | None = None


@router.post("/agents/pm/plan")
async def pm_plan(
    body: PMPlanRequest,
    planner: Planner = Depends(get_planner),  # noqa: B008 - FastAPI dependency
    document_source: DocumentSource = Depends(get_document_source),  # noqa: B008
) -> dict:
    has_text = bool(body.prd_text and body.prd_text.strip())
    has_file = bool(body.file_id)
    if has_text == has_file:  # neither, or both
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "provide exactly one of prd_text or file_id",
        )

    if has_text:
        prd_text, source = body.prd_text, "text"
    else:
        try:
            prd_text = await run_in_threadpool(
                document_source.get_text, body.org_id, body.file_id
            )
        except DocumentNotFoundError as exc:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, f"document not found: {body.file_id}"
            ) from exc
        if not prd_text.strip():
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY, "document has no extractable text"
            )
        source = f"file:{body.file_id}"

    try:
        proposal = await run_in_threadpool(
            run_pm_agent, planner, body.org_id, prd_text, source
        )
    except Exception as exc:  # noqa: BLE001 - boundary: planner/LLM failure
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, f"planning failed: {exc}"
        ) from exc

    return {"proposal": proposal.model_dump()}
