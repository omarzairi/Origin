# Architecture

How Origin is structured and why.

## Principles

1. **Agent-First** — workflows are built around autonomous agents with defined roles, tools, memory.
2. **RAG-Native** — knowledge retrieval flows through semantic/hybrid search, never hardcoded logic.
3. **MCP-Compliant** — agent tools are exposed via the Model Context Protocol.
4. **Event-Driven** — cross-service communication flows through Kafka for reliability/observability.
5. **Human-in-the-Loop** — critical actions (ticket creation, deploys) surface to a human; agents
   never autonomously deploy or delete data.

## The six planes

| Plane | Responsibility | Today |
|-------|----------------|-------|
| Client | Web UI, realtime | `frontend` (Next.js + Socket.IO) |
| API Gateway | auth, routing, rate limiting | Keycloak/JWT middleware |
| Application | business microservices | `sprint-service`, `knowledge-service` |
| AI Orchestration | LangGraph engine, agents, MCP, memory | `ai-orchestrator` |
| Data | relational, documents, vectors, cache | PostgreSQL, MongoDB, Qdrant, Redis |
| Infrastructure | event bus, observability | Kafka (local Compose) |

## Services

| Service | Lang / framework | Stores | Responsibility |
|---------|------------------|--------|----------------|
| `sprint-service` | Python / FastAPI | PostgreSQL | sprints, velocity, burn-down, Jira sync, MCP Jira server, emits `sprint.events`/`ticket.events` |
| `knowledge-service` | Python / FastAPI (+ Celery) | Qdrant + MongoDB + S3 | file ingestion (PDF/DOCX/audio), chunking/embedding, hybrid search, MCP Qdrant server, consumes `file.ingestion.events` |
| `ai-orchestrator` | Python / FastAPI + LangGraph | Redis + MongoDB | agent lifecycle, multi-provider LLM, RAG calls, MCP routing, emits `agent.events` |
| `frontend` | Next.js 14 / TS | — | Sprint Board, Risk Dashboard, Chat, Knowledge Base, streaming |

> Services are deliberately coarse today. Split out dedicated services (notification, analytics,
> websocket gateway, embedding, etc.) only when a workload genuinely needs its own scaling or
> deployment boundary.

## Data flow paths

- **Synchronous (< 200ms):** Gateway → Service → DB → response. CRUD, status checks, queries.
- **Async event (< 5s):** Service → Kafka → consumer → AI orchestrator → agent run → result store →
  WebSocket push. Agent workflows triggered by user actions.
- **Batch (minutes):** scheduled trigger → Kafka → stream processor → AI pipeline → analytics store.
  Nightly velocity calc, embedding refresh, evaluations.

## Agents

| Agent | Area | LangGraph nodes (high level) |
|-------|------|------------------------------|
| Scrum Master | Sprint Intelligence | InputClassifier → EpicGeneration → SprintOrganization → JiraWrite |
| Sprint Risk | Sprint Intelligence | DataCollection → VelocityAnalysis → RiskScore → AlertDispatch |
| PM (PRD→Jira) | Knowledge & Meetings | PRDIngestion → RequirementsExtraction → EpicGeneration → DuplicateDetection → JiraWrite |
| Meeting Intelligence | Knowledge & Meetings | audio extract → diarize → transcribe (Whisper) → segment → extract → Jira tickets → RAG index |

Additional agents (technical architect, assignment, documentation, codebase understanding, devops,
executive reporting) are on the roadmap.

## Vector & memory design

- **Qdrant collections:** `org_{id}_tickets` (sprint/ticket history, duplicate detection),
  `org_{id}_documents` (PRDs, transcripts, docs). HNSW index, 3072-dim (`text-embedding-3-large`)
  or BGE-M3 if self-hosted.
- **Agent memory:** episodic in MongoDB (recent sprints / conversations), semantic in Qdrant
  (patterns, decisions).
