from functools import lru_cache

from app.agents.chat.synthesizer import ChatSynthesizer, LLMChatSynthesizer
from app.agents.document_source import DocumentSource, HttpDocumentSource
from app.agents.knowledge_search import HttpKnowledgeSearch, KnowledgeSearch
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


@lru_cache(maxsize=1)
def get_knowledge_search() -> KnowledgeSearch:
    return HttpKnowledgeSearch(settings.knowledge_service_url)


@lru_cache(maxsize=1)
def get_chat_synthesizer() -> ChatSynthesizer:
    return LLMChatSynthesizer()
