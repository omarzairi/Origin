from pydantic import BaseModel

from app.agents.knowledge_search import RetrievedChunk

_SNIPPET_MAX = 280


class Citation(BaseModel):
    file_id: str | None = None
    filename: str | None = None
    snippet: str
    score: float


def citation_from_chunk(chunk: RetrievedChunk) -> Citation:
    meta = chunk.metadata or {}
    return Citation(
        file_id=meta.get("file_id"),
        filename=meta.get("filename"),
        snippet=chunk.text[:_SNIPPET_MAX],
        score=chunk.score,
    )
