# Origin

> AI-native engineering orchestration. Plugs into Jira, GitHub, and Slack and uses LangGraph + RAG
> agents to plan sprints, turn PRDs & meetings into tickets, build a knowledge base, and predict
> delivery risk.

Each person works in one vertical capability area on a shared stack. Full architecture and
contributor guide live in **[`CLAUDE.md`](./CLAUDE.md)**.

## Capability areas

| Area | Branch | Owns |
|------|--------|------|
| **Sprint Intelligence** | `feature/sprint-intelligence` | `sprint-service`, Scrum Master + Sprint Risk agents, Sprint Board UI |
| **Knowledge & Meetings** | `feature/knowledge-meetings` | `knowledge-service`, PM + Meeting Intelligence agents, Chat/Knowledge UI |

## Stack

Python 3.12 · FastAPI · LangGraph · Kafka · Qdrant · PostgreSQL 16 · MongoDB 7 · Redis 7 ·
Next.js 14 · Socket.IO · Keycloak/JWT · MCP · Docker · GitHub Actions.
LLM layer is **multi-provider**: Anthropic Claude by default, with free/open paths (Ollama, Groq,
OpenRouter, HuggingFace).

## Quickstart

```bash
# 1. Configure
cp .env.example .env          # add keys; free providers work without ANTHROPIC_API_KEY

# 2. Bring up the local stack (Postgres, Redis, Mongo, Qdrant, Kafka, Keycloak)
make up

# 3. Create Kafka topics
make topics

# 4. Check the services
make health
```

Requirements: **Docker + Docker Compose v2**, **Node 20+** (frontend). Local non-Docker Python work
needs **Python 3.12**.

### Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
```

## Layout

```
sprint-service/      Sprint Intelligence backend (FastAPI)
knowledge-service/   Knowledge & Meetings backend (FastAPI)
ai-orchestrator/     LangGraph + multi-provider LLM factory
frontend/            Next.js 14 dashboard
shared/              cross-cutting contracts (events / api / mcp)
infra/               Kafka topic setup
docs/                architecture, interface contracts
```

## Contributing

Small, single-concern commits (`feat(scope): ...`). Work on a `feature/*` branch, open a PR to
`main`, and get a review before merge. Details in [`CLAUDE.md`](./CLAUDE.md).
