# CLAUDE.md — Origin

> Engineering guide for this repo. Read this first. Human onboarding is in `README.md`; deeper
> technical notes live in `docs/`.

## What Origin is

**Origin** is an **AI-native engineering-orchestration platform**. It plugs into Jira, GitHub,
and Slack and uses specialized **LangGraph + RAG agents** to act as an autonomous Scrum Master,
Product Manager, and Tech Lead for a software team. It plans sprints, turns PRDs and meeting
recordings into Jira tickets, builds an organizational knowledge base, and predicts delivery risk.

The product is organized into two capability areas that share one stack:

| Area | Branch | Surface |
|------|--------|---------|
| **Sprint Intelligence** | `feature/sprint-intelligence` | `sprint-service`, Scrum Master Agent, Sprint Risk Agent, Sprint Board + Risk Dashboard, MCP Jira server |
| **Knowledge & Meetings** | `feature/knowledge-meetings` | `knowledge-service` (file ingestion + RAG), PM Agent (PRD→Jira), Meeting Intelligence Agent (Whisper), Chat + Knowledge Base UI, MCP Qdrant server |

`ai-orchestrator` and `shared/` are cross-cutting — both areas depend on them, so changes there get
extra review.

## Architecture

Six logical planes (full detail in `docs/architecture.md`):
Client → API Gateway → Application services → **AI Orchestration** → Data → Event bus.

```
            ┌─────────────┐   Socket.IO    ┌──────────────────────┐
            │  frontend   │◄──────────────►│  (services emit WS)  │
            │  Next.js 14 │                 └──────────────────────┘
            └──────┬──────┘
                   │ REST /api/v1/*
     ┌─────────────┼───────────────────────────────┐
     ▼             ▼                                 ▼
┌──────────┐ ┌───────────────┐              ┌────────────────┐
│ sprint-  │ │ knowledge-    │              │ ai-orchestrator│
│ service  │ │ service       │              │ LangGraph +    │
│          │ │               │              │ multi-provider │
└────┬─────┘ └──────┬────────┘              │ LLM + MCP      │
     │              │                        └───────┬────────┘
     │   Kafka events (sprint/ticket/file/agent)     │
     └──────────────┴──────────┬─────────────────────┘
                               ▼
   PostgreSQL 16 · MongoDB 7 · Qdrant · Redis 7   (Data plane)
```

### Tech stack
| Layer | Tech | Notes |
|-------|------|-------|
| Backend | **Python 3.12 + FastAPI** | REST APIs, business services |
| Event bus | **Apache Kafka** | async cross-service comms |
| Agents | **LangGraph + LangChain** | state machines, tool calling |
| LLM | **Multi-provider** (see below) | Claude default; free models supported |
| RAG / vectors | **Qdrant** + embeddings | collections `org_{id}_tickets`, `org_{id}_documents` (HNSW) |
| Relational | **PostgreSQL 16** | structured data, CRUD |
| Documents | **MongoDB 7** | agent memory, logs, transcripts |
| Cache / queue | **Redis 7** | sessions, pub/sub, Celery broker |
| Frontend | **Next.js 14 + TypeScript** | App Router, Tailwind, shadcn/ui |
| Realtime | **Socket.IO** | live board + token streaming |
| Auth | **Keycloak + JWT** | roles: `admin`, `pm`, `engineer` |
| CI/CD | **GitHub Actions + Docker** | one workflow per service |
| Tool protocol | **MCP** | standardized agent tools |

## LLM provider policy — model-agnostic by design

The AI layer is **provider-agnostic**. Never hardcode `anthropic`. Models are selected via env and
built through one factory: `ai-orchestrator/app/llm/provider.py`.

- **Default (best reasoning):** Anthropic Claude — current IDs `claude-opus-4-8` (reasoning),
  `claude-sonnet-4-6` (cheaper/faster paths), `claude-haiku-4-5` (cheapest).
- **Free / open paths (no API cost):** `ollama` (local), `groq` (free tier), `openrouter`
  (free models), `huggingface`. Select with `LLM_PROVIDER=ollama` etc.
- **Embeddings:** `text-embedding-3-large` (OpenAI, 3072-dim) **or** `BGE-M3` (HuggingFace,
  free, self-hosted) via `EMBEDDING_PROVIDER`.

When adding an agent, depend on the factory's returned LangChain chat model — not a concrete SDK —
so it runs on any provider.

## Repo layout

```
sprint-service/      Sprint Intelligence backend (FastAPI)  — /health today
knowledge-service/   Knowledge & Meetings backend (FastAPI) — /health today
ai-orchestrator/     shared LangGraph + LLM factory         — /health today
frontend/            Next.js 14 dashboard
shared/              cross-cutting contracts (events / api / mcp) — change = extra review
infra/               create-topics.sh (Kafka)
docs/                architecture.md, interface-contracts.md
docker-compose.yml   full local stack in one command
Makefile             make up / make topics / make health
.github/workflows/   CI per service
```

Each Python service follows the same shape: `app/main.py` (FastAPI + `GET /health`),
`app/config.py` (pydantic-settings), `app/api/v1/`, `Dockerfile`, `requirements.txt`.

## Service boundaries (the integration contracts)

The capability areas meet at a few well-defined seams. These live in `shared/` and are documented in
`docs/interface-contracts.md`. Treat them as stable contracts — coordinate changes.

| Interface | Owner service | Consumer |
|-----------|---------------|----------|
| MCP Jira server | sprint-service | knowledge-service agents create tickets |
| Kafka `sprint.events` | sprint-service | ai-orchestrator, Meeting agent link a meeting to the active sprint |
| REST `/api/v1/sprints` | sprint-service | Meeting agent fetches the active sprint |
| Qdrant `org_{id}_tickets` | sprint-service indexes | PM agent queries it for duplicate detection |
| WS `sprint:ticket:updated` | sprint-service | Knowledge UI listens to sync |

## Dev workflow

```bash
cp .env.example .env          # fill in keys (Anthropic optional if using free providers)
make up                       # start postgres, redis, mongo, qdrant, kafka, keycloak
make topics                   # create the 4 Kafka topics
make health                   # curl each service /health
```
Local Python dev needs **Python 3.12**. Frontend: `cd frontend && npm install && npm run dev`.

### Git & commit conventions
- **Incremental, one concern per commit.** No monolithic "final implementation" commits.
- Conventional format: `feat(scope): ...`, `fix(...)`, `chore(...)`, `docs(...)`, `test(...)`,
  `refactor(...)`. Scope = service/area (`sprint-service`, `frontend`, `contracts`, `infra`).
- Work on a `feature/*` branch; open a PR to `main`; get a review before merge.
- Don't commit secrets, `.env`, debug logging, or commented-out code.

### Conventions
- **Events:** topic names are dotted (`sprint.events`, `ticket.events`, `file.ingestion.events`,
  `agent.events`); event payloads follow `shared/events/*.json`.
- **Vectors:** always namespace Qdrant collections per org: `org_{id}_tickets`, `org_{id}_documents`.
- **Python:** FastAPI + Pydantic v2, `ruff` for lint, `pytest` for tests, async handlers.
- **TypeScript:** Next.js App Router, Tailwind, no `any` without reason.
- **Human-in-the-loop:** agents never auto-deploy or auto-delete; ticket creation surfaces for
  approval.

## Current status

The foundation is in place: runnable infra (Docker Compose), service skeletons with `/health`, the
multi-provider LLM factory, shared contract stubs, the frontend dashboard, and CI. Feature logic is
built on top per the contracts in `shared/` — keep commits small.
