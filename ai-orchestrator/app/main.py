from fastapi import FastAPI

from app.api.v1 import router as v1_router
from app.config import settings

app = FastAPI(
    title="Origin — AI Orchestrator",
    version="0.1.0",
    description="Shared AI plane: LangGraph runtime, multi-provider LLM factory, MCP routing.",
)

app.include_router(v1_router, prefix="/api/v1")


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    """Liveness probe used by docker-compose, CI, and the frontend dashboard."""
    return {"status": "ok", "service": settings.service_name}
