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

# ============================================
# IMPORTS DE TES AGENTS (TOI) — version complète
# ============================================
from app.agents.scrum_master.graph import (
    resume_after_approval,
    run_review_summary,
    run_scrum_master_agent,
    run_standup_analysis,
)
from app.agents.scrum_master.planner import (
    LLMReviewSummaryGenerator,
    LLMScrumMasterPlanner,
    LLMStandupAnalyzer,
)
from app.agents.scrum_master.schema import SprintPlan
from app.agents.sprint_risk import run_sprint_risk_agent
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

# ============================================
# CLASSES EXISTANTES (Omar)
# ============================================

class PMPlanRequest(BaseModel):
    org_id: str = "default"
    prd_text: str | None = None
    file_id: str | None = None


class ChatRequest(BaseModel):
    org_id: str = "default"
    question: str
    collection: str = "documents"


# ============================================
# TES CLASSES POUR SCRUM MASTER (TOI)
# ============================================

class ScrumPlanRequest(BaseModel):
    org_id: str = "default"
    sprint_id: str
    sprint_goal: str
    backlog: list[str]


class ResumeApprovalRequest(BaseModel):
    org_id: str = "default"
    sprint_plan: dict  # le SprintPlan renvoyé par /plan, tel quel
    approved: bool


class StandupRequest(BaseModel):
    org_id: str = "default"
    messages: list[str]


class ReviewSummaryRequest(BaseModel):
    org_id: str = "default"
    sprint_id: str
    sprint_name: str = ""
    sprint_goal: str = ""
    planned_points: int
    completed_points: int
    sprint_tickets_summary: list[dict] = []


# ============================================
# TES CLASSES POUR SPRINT RISK (TOI)
# ============================================

class RiskAnalysisRequest(BaseModel):
    org_id: str = "default"
    sprint_id: str
    planned_points: int
    completed_points: int
    days_remaining: int


# ============================================
# DEPENDENCY INJECTION — TOI (RAG via KnowledgeSearch)
# ============================================

def get_scrum_master_planner(
    knowledge_search: KnowledgeSearch = Depends(get_knowledge_search),  # noqa: B008
) -> LLMScrumMasterPlanner:
    return LLMScrumMasterPlanner(knowledge_search=knowledge_search)


def get_standup_analyzer() -> LLMStandupAnalyzer:
    return LLMStandupAnalyzer()


def get_review_summary_generator(
    knowledge_search: KnowledgeSearch = Depends(get_knowledge_search),  # noqa: B008
) -> LLMReviewSummaryGenerator:
    return LLMReviewSummaryGenerator(knowledge_search=knowledge_search)


# ============================================
# ROUTES DE OMAR — inchangées
# ============================================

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


# ============================================
# TES ROUTES SCRUM MASTER (TOI) — version complète, 5 capacités
# ============================================

@router.post("/agents/scrum-master/plan")
async def scrum_master_plan(
    body: ScrumPlanRequest,
    planner: LLMScrumMasterPlanner = Depends(get_scrum_master_planner),  # noqa: B008
):
    """
    Génère un plan de sprint complet (avec RAG sur l'historique des sprints).

    Si le plan dépasse 20 tickets, la réponse revient avec
    approval_status="pending_approval" et RIEN n'est encore écrit dans Jira —
    il faut alors appeler /agents/scrum-master/resume-approval pour confirmer.
    """
    try:
        result = await run_in_threadpool(
    run_scrum_master_agent,
    planner=planner,
    org_id=body.org_id,
    sprint_id=body.sprint_id,
    backlog=body.backlog,
    sprint_goal=body.sprint_goal,
)
        return {
            "status": "success",
            "plan": result["sprint_plan"].model_dump(),
            "approval_status": result["approval_status"],
            "approval_reason": result["approval_reason"],
            "created_tickets": result["created_tickets"],
            "creation_errors": result["creation_errors"],
        }
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Scrum Master planning failed: {str(exc)}"
        ) from exc


@router.post("/agents/scrum-master/resume-approval")
async def scrum_master_resume_approval(
    body: ResumeApprovalRequest,
    planner: LLMScrumMasterPlanner = Depends(get_scrum_master_planner),  # noqa: B008
):
    """
    Reprend le flow après une décision humaine (human-in-the-loop) sur un
    plan mis en attente par /agents/scrum-master/plan.
    """
    try:
        sprint_plan = SprintPlan(**body.sprint_plan)
        result = await run_in_threadpool(
            resume_after_approval,
            planner=planner,
            org_id=body.org_id,
            sprint_plan=sprint_plan,
            approved=body.approved,
        )
        return {"status": "success", **result}
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Resume approval failed: {str(exc)}"
        ) from exc


# ============================================
# ANALYSE STANDUP — vrai node LangGraph
# ============================================

@router.post("/agents/scrum-master/analyze-standup")
async def analyze_standup_endpoint(
    body: StandupRequest,
    analyzer: LLMStandupAnalyzer = Depends(get_standup_analyzer),  # noqa: B008
):
    """
    Analyse les messages du standup quotidien et crée des tickets blocker.
    """
    try:
        result = await run_in_threadpool(
            run_standup_analysis,
            analyzer=analyzer,
            org_id=body.org_id,
            messages=body.messages,
        )
        return result
    except Exception as exc:
        raise HTTPException(500, detail=str(exc)) from exc


# ============================================
# SPRINT REVIEW SUMMARY — pour les stakeholders
# ============================================

@router.post("/agents/scrum-master/review-summary")
async def review_summary_endpoint(
    body: ReviewSummaryRequest,
    generator: LLMReviewSummaryGenerator = Depends(get_review_summary_generator),  # noqa: B008
    knowledge_search: KnowledgeSearch = Depends(get_knowledge_search),  # noqa: B008
):
    """
    Génère le résumé de fin de sprint pour les stakeholders (exec-friendly),
    enrichi par le RAG (comparaison avec les sprints précédents).
    """
    try:
        summary = await run_in_threadpool(
            run_review_summary,
            generator=generator,
            org_id=body.org_id,
            sprint_id=body.sprint_id,
            sprint_name=body.sprint_name,
            sprint_goal=body.sprint_goal,
            planned_points=body.planned_points,
            completed_points=body.completed_points,
            sprint_tickets_summary=body.sprint_tickets_summary,
            knowledge_search=knowledge_search,
        )
        return {"status": "success", "summary": summary.model_dump()}
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Review summary generation failed: {str(exc)}"
        ) from exc


# ============================================
# TES ROUTES SPRINT RISK (TOI) — inchangées
# ============================================

@router.post("/agents/risk/analyze")
async def sprint_risk_analyze(body: RiskAnalysisRequest):
    """
    Analyse les risques d'un sprint.
    """
    try:
        report = await run_in_threadpool(
            run_sprint_risk_agent,
            org_id=body.org_id,
            sprint_id=body.sprint_id,
            planned_points=body.planned_points,
            completed_points=body.completed_points,
            days_remaining=body.days_remaining
        )
        return {
            "status": "success",
            "report": report.model_dump()
        }
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Risk analysis failed: {str(exc)}"
        ) from exc


@router.post("/agents/risk/analyze-sync")
async def sprint_risk_analyze_sync(body: RiskAnalysisRequest):
    """
    Version synchrone (sans thread) du Sprint Risk.
    """
    try:
        report = run_sprint_risk_agent(
            org_id=body.org_id,
            sprint_id=body.sprint_id,
            planned_points=body.planned_points,
            completed_points=body.completed_points,
            days_remaining=body.days_remaining
        )
        return {
            "status": "success",
            "report": report.model_dump()
        }
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Risk analysis failed: {str(exc)}"
        ) from exc
@router.get("/agents/risk/current")
async def sprint_risk_get_current(org_id: str = "default"):
    try:

        from app.agents.sprint_risk.jira_client import get_active_sprint_from_origin

        # Récupérer le sprint actif
        sprint_data = get_active_sprint_from_origin(org_id)
        if not sprint_data:
            raise HTTPException(404, "Aucun sprint actif trouvé")

        sprint_id = sprint_data.get("id")
        if not sprint_id:
            raise HTTPException(404, "Sprint actif sans ID")

        # ✅ LOG POUR DÉBOGUER
        print(f"🔍 sprint_id récupéré : {sprint_id}")

        # Lancer l'analyse de risque avec le bon sprint_id
        report = run_sprint_risk_agent(
            org_id=org_id,
            sprint_id=sprint_id,  # ← ICI on passe l'UUID
            planned_points=sprint_data.get("planned_points", 30),
            completed_points=sprint_data.get("completed_points", 0),
            days_remaining=sprint_data.get("days_remaining", 14),
        )

        return {
            "status": "success",
            "sprint": sprint_data,
            "report": report.model_dump() if report else None
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, detail=f"Risk analysis failed: {str(exc)}") from exc

@router.get("/agents/risk/{sprint_id}")
async def sprint_risk_get(
    sprint_id: str,
    org_id: str = "default",
    planned_points: int = 0,
    completed_points: int = 0,
    days_remaining: int = 0
):
    """
    Récupère l'analyse de risque d'un sprint (GET).
    """
    try:
        report = run_sprint_risk_agent(
            org_id=org_id,
            sprint_id=sprint_id,
            planned_points=planned_points,
            completed_points=completed_points,
            days_remaining=days_remaining
        )
        return {
            "status": "success",
            "report": report.model_dump()
        }
    except Exception as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Risk analysis failed: {str(exc)}"
        ) from exc
# ============================================
# NOUVELLE ROUTE SPRINT RISK — Récupération depuis la table sprint_tickets
# ============================================
