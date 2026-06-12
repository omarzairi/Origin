"""AI orchestrator API v1.

Exposes the resolved LLM provider/model. Agent-run endpoints come next.
"""
from fastapi import APIRouter

from app.llm.provider import provider_info

router = APIRouter(tags=["llm"])


@router.get("/llm/info")
async def llm_info() -> dict[str, object]:
    """Report the configured LLM provider/model (no secrets) — proves the factory resolves."""
    info = provider_info()
    return {"provider": info.provider, "model": info.model, "is_free": info.is_free}
