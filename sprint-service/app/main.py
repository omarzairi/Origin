from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import jira
from app.api.v1 import router as v1_router
from app.config import settings
from app.kafka_producer import start_producer, stop_producer
from app.mcp import jira_mcp, sprint_mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("✅ Kafka en cours de démarrage...")
    await start_producer()
    print("✅ Sprint Service démarré avec Kafka")
    yield
    await stop_producer()
    print("✅ Sprint Service arrêté")


app = FastAPI(
    title="Origin — Sprint Service",
    version="0.1.0",
    description="Sprint Intelligence: sprints, velocity, burn-down, Jira sync, MCP Jira server.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix="/api/v1")
app.include_router(jira.router, prefix="/api/v1")
app.include_router(jira_mcp.router, prefix="/api/v1")
app.include_router(sprint_mcp.router, prefix="/api/v1")


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.service_name}