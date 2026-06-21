from functools import lru_cache

from app.agents.document_source import DocumentSource, HttpDocumentSource
from app.agents.meeting.analyzer import LLMMeetingAnalyzer, MeetingAnalyzer
from app.agents.pm.planner import LLMPlanner, Planner
from app.agents.transcription import Transcriber
from app.agents.transcription import get_transcriber as _build_transcriber
from app.config import settings


@lru_cache(maxsize=1)
def get_planner() -> Planner:
    return LLMPlanner()


@lru_cache(maxsize=1)
def get_document_source() -> DocumentSource:
    return HttpDocumentSource(settings.knowledge_service_url)


@lru_cache(maxsize=1)
def get_meeting_analyzer() -> MeetingAnalyzer:
    return LLMMeetingAnalyzer()


@lru_cache(maxsize=1)
def get_transcriber() -> Transcriber:
    return _build_transcriber()
