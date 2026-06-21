from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.agents.document_source import DocumentNotFoundError, DocumentSource
from app.agents.meeting.analyzer import MeetingAnalyzer
from app.agents.meeting.graph import run_meeting_agent
from app.agents.pm.graph import run_pm_agent
from app.agents.pm.planner import Planner
from app.agents.transcription import Transcriber
from app.dependencies import get_document_source, get_meeting_analyzer, get_planner, get_transcriber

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
            status.HTTP_502_BAD_GATEWAY, "planning failed"
        ) from exc

    return {"proposal": proposal.model_dump()}


@router.post("/agents/meeting/plan")
async def meeting_plan(
    org_id: str = Form("default"),
    transcript: str | None = Form(None),
    file: UploadFile | None = File(None),  # noqa: B008
    analyzer: MeetingAnalyzer = Depends(get_meeting_analyzer),  # noqa: B008
    transcriber: Transcriber = Depends(get_transcriber),  # noqa: B008
) -> dict:
    has_text = bool(transcript and transcript.strip())
    has_file = file is not None
    if has_text == has_file:  # neither, or both
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "provide exactly one of transcript or file",
        )

    if has_text:
        text, source = transcript, "transcript"
    else:
        audio = await file.read()
        try:
            text = await run_in_threadpool(transcriber.transcribe, audio, file.filename)
        except Exception as exc:  # noqa: BLE001 - boundary: transcription failure
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, "transcription failed"
            ) from exc
        if not text.strip():
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY, "transcription produced no text"
            )
        source = f"audio:{file.filename}"

    try:
        proposal = await run_in_threadpool(
            run_meeting_agent, analyzer, org_id, text, source
        )
    except Exception as exc:  # noqa: BLE001 - boundary: analyzer/LLM failure
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "analysis failed"
        ) from exc

    return {"proposal": proposal.model_dump()}
