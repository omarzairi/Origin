import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.chat.graph import run_chat
from app.agents.chat.synthesizer import ChatSynthesizer
from app.agents.document_source import DocumentNotFoundError, DocumentSource
from app.agents.knowledge_search import KnowledgeSearch
from app.agents.meeting.analyzer import MeetingAnalyzer
from app.agents.meeting.graph import run_meeting_agent
from app.agents.pm.graph import run_pm_agent
from app.agents.pm.planner import Planner
from app.agents.transcription import Transcriber
from app.dependencies import (
    get_chat_synthesizer,
    get_document_source,
    get_knowledge_search,
    get_meeting_analyzer,
    get_planner,
    get_transcriber,
)

router = APIRouter(tags=["agents"])


class PMPlanRequest(BaseModel):
    org_id: str = "default"
    prd_text: str | None = None
    file_id: str | None = None


class ChatRequest(BaseModel):
    org_id: str = "default"
    question: str
    collection: str = "documents"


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


def _sse(event: str, data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/agents/chat")
async def chat(
    body: ChatRequest,
    search: KnowledgeSearch = Depends(get_knowledge_search),  # noqa: B008
    synthesizer: ChatSynthesizer = Depends(get_chat_synthesizer),  # noqa: B008
) -> StreamingResponse:
    question = body.question.strip()
    if not question:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "question must not be empty"
        )

    async def frames():
        try:
            async for kind, payload in run_chat(
                search, synthesizer, body.org_id, question, body.collection
            ):
                if kind == "sources":
                    yield _sse("sources", [c.model_dump() for c in payload])
                else:
                    yield _sse("token", payload)
            yield _sse("done", {})
        except Exception:  # noqa: BLE001 - boundary: retrieval/LLM failure
            yield _sse("error", "chat failed")

    return StreamingResponse(frames(), media_type="text/event-stream")
