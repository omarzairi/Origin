from fastapi import FastAPI

from app.api.v1 import router as v1_router
from app.config import settings
from app.api.v1 import jira

app = FastAPI(
    title="Origin — Sprint Service",
    version="0.1.0",
    description="Sprint Intelligence: sprints, velocity, burn-down, Jira sync, MCP Jira server.",
)

app.include_router(v1_router, prefix="/api/v1")
app.include_router(jira.router,prefix="/api/v1")

@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    """Liveness probe used by docker-compose, CI, and the frontend dashboard."""
    return {"status": "ok", "service": settings.service_name}
