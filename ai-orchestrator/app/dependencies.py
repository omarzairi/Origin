from functools import lru_cache

from app.agents.document_source import DocumentSource, HttpDocumentSource
from app.agents.pm.planner import LLMPlanner, Planner
from app.config import settings


@lru_cache(maxsize=1)
def get_planner() -> Planner:
    return LLMPlanner()


@lru_cache(maxsize=1)
def get_document_source() -> DocumentSource:
    return HttpDocumentSource(settings.knowledge_service_url)
