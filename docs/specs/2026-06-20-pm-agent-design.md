# PM Agent (PRD → Backlog Proposal) — Design

**Date:** 2026-06-20
**Area:** Knowledge & Meetings (PM Agent) — code lives in `ai-orchestrator` (cross-cutting plane)
**Status:** Approved for planning
**Builds on:** the ingestion write path and the search/MCP read path (both merged/open on this branch)

## Goal

Turn a PRD into a reviewable backlog. The PM Agent ingests a PRD (raw text or an uploaded
document), extracts requirements, and generates a structured hierarchy of epics → stories →
acceptance criteria → subtasks — surfaced as a `BacklogProposal` for human approval. This is
the first AI agent in the system and establishes the LangGraph + provider-factory pattern the
other agents will follow.

## Scope

**In:** a LangGraph agent (`ingest → extract → generate → assemble`) in `ai-orchestrator`
behind an injectable `Planner`; a `POST /api/v1/agents/pm/plan` endpoint accepting either
`prd_text` or `file_id`; an injectable `DocumentSource` (HTTP → knowledge-service) for the
`file_id` path; and a small `GET /api/v1/documents/{file_id}/content` endpoint added to
knowledge-service so the agent can fetch a document's extracted text.

**Out (deferred):** duplicate detection (`org_{id}_tickets`), RICE/MoSCoW prioritization,
conflict detection, the Jira write / approval workflow, `agent.events` emission, Mongo
persistence of proposals, and token streaming.

## Why these boundaries

- **No Jira write.** sprint-service's MCP Jira server does not exist yet, and the project rule
  is human-in-the-loop (agents never auto-create tickets). The proposal *is* the deliverable;
  the write is a later slice.
- **extract → generate only.** Dedup runs against `org_{id}_tickets`, which sprint-service
  indexes — empty until they build, so dedup would no-op. Prioritization and conflict
  detection are additive LLM nodes best added once the core is proven.
- **LLM behind an interface.** Keeps the graph/endpoint deterministically testable offline.

## Architecture

```
POST /api/v1/agents/pm/plan  { org_id, prd_text? | file_id? }      (ai-orchestrator :8003)
        │  validate: exactly one of prd_text / file_id (else 422)
        │  if file_id → DocumentSource.get_text(org_id, file_id)   (HTTP → knowledge-service)
        ▼
   PMAgent — LangGraph StateGraph(PMState)
     ingest  : normalise PRD text onto state
     extract : Planner.extract_requirements(prd_text) -> list[Requirement]
     generate: Planner.generate_epics(requirements)   -> list[Epic]
     assemble: build BacklogProposal from state
        ▼
   200 { proposal: BacklogProposal }            ← surfaced for human approval

knowledge-service (:8002)
   GET /api/v1/documents/{file_id}/content -> { text }
     repo.get(file_id) -> storage.get(storage_key) -> extract_text(bytes, kind)
```

Both LLM steps are isolated in `LLMPlanner`. The graph orchestration, assembly, endpoint,
validation, and document fetch are exercised with fakes — no real model, no network.

## Components — ai-orchestrator

| Module | Responsibility |
|---|---|
| `app/agents/__init__.py`, `app/agents/pm/__init__.py` | package markers |
| `app/agents/pm/schema.py` | Pydantic v2: `Requirement`, `AcceptanceCriterion` (str alias), `Subtask` (str alias), `Story`, `Epic`, `BacklogProposal` |
| `app/agents/pm/planner.py` | `Planner` Protocol (`extract_requirements(prd_text) -> list[Requirement]`, `generate_epics(requirements) -> list[Epic]`); `LLMPlanner` (real, `get_chat_model().with_structured_output(...)`); `FakePlanner` (tests) |
| `app/agents/pm/graph.py` | `PMState` TypedDict; `build_pm_agent(planner) -> CompiledGraph`; `run_pm_agent(planner, org_id, prd_text, source) -> BacklogProposal` |
| `app/agents/document_source.py` | `DocumentSource` Protocol (`get_text(org_id, file_id) -> str`); `HttpDocumentSource(base_url)` (httpx → knowledge-service); `FakeDocumentSource` (tests) |
| `app/dependencies.py` (new) | `get_planner()`, `get_document_source()` — overridable in tests |
| `app/api/v1/agents.py` | `POST /agents/pm/plan` — validate, fetch if file_id, run agent, return `{proposal}` |
| `app/api/v1/__init__.py` | mount the agents router alongside the existing `/llm/info` |

## Components — knowledge-service

| Module | Responsibility |
|---|---|
| `app/api/v1/documents.py` | add `GET /documents/{file_id}/content` → `{text}`; 404 if unknown. Uses the existing `get_repo`/`get_storage` deps + `extract_text`. |

## Data shapes

```
Requirement        = { id: str, text: str, kind: "functional" | "non_functional" }
Story              = { title: str, description: str, acceptance_criteria: list[str], subtasks: list[str] }
Epic               = { title: str, description: str, priority: str | None, stories: list[Story] }
BacklogProposal    = { org_id: str, source: str, requirement_count: int, epics: list[Epic] }
```
`source` is `"text"` or `"file:<file_id>"`. `priority` is always `null` this slice (the field
exists for the future prioritization node).

## LLM strategy

`LLMPlanner` is the only place a real model is touched. It builds the chat model via the
existing factory (`app.llm.provider.get_chat_model`) and uses LangChain
`.with_structured_output(<schema>)` for each step. It is intentionally thin; CI never
instantiates it (tests inject `FakePlanner`), so no provider key or model download is needed.
The shared `get_chat_model` factory is **not modified**.

## Error handling

- `POST /agents/pm/plan`: neither or both of `prd_text`/`file_id` → 422; empty/whitespace
  `prd_text` → 422; unknown `file_id` → 404 (propagated from knowledge-service); planner/LLM
  failure → 502 (clean message, no partial proposal).
- `GET /documents/{file_id}/content`: unknown id → 404; storage/extraction error → 502.
- `org_id` default `"default"` (JWT deferred).

## Testing

- **Graph** (`FakePlanner`): canned requirements + epics → assert nodes run in order and the
  `BacklogProposal` assembles (requirement_count, epic/story nesting, `source` value).
- **Endpoint** (TestClient + `dependency_overrides`): text path returns a proposal; file_id
  path calls `FakeDocumentSource`; 422 (neither/both/empty), 404 (unknown file via a fake that
  raises). 
- **DocumentSource**: `HttpDocumentSource` parsing of a fake httpx response (monkeypatched
  transport) → returns text; non-200 → raises a typed error.
- **knowledge-service content endpoint**: TestClient + fake storage/repo → returns extracted
  text; 404 unknown.
- All offline with fakes — no real LLM, no live knowledge-service, no model downloads.
- **ai-orchestrator** gets its own Python 3.12 venv + dep install (separate CI/deps), set up
  the same way knowledge-service was.

## Infra / deps

- `ai-orchestrator/requirements.txt`: add `httpx` (for `HttpDocumentSource`; also already a
  test dep). LangGraph/LangChain/provider integrations already present.
- `ai-orchestrator/app/config.py`: add `knowledge_service_url: str = "http://localhost:8002"`.
- `.env.example`: `KNOWLEDGE_SERVICE_URL=http://localhost:8002`.
- No new compose service (agent runs in ai-orchestrator's FastAPI). No Kafka/Mongo this slice.

## Milestone decomposition (for the plan)

1. knowledge-service: `GET /documents/{file_id}/content` (+ tests).
2. ai-orchestrator venv/deps/config (`httpx`, `knowledge_service_url`) + `.env.example`.
3. PM schemas (`Requirement`/`Story`/`Epic`/`BacklogProposal`) (+ tests).
4. `Planner` protocol + `FakePlanner` + `LLMPlanner` (skeleton) (+ tests for FakePlanner).
5. `DocumentSource` protocol + `HttpDocumentSource` + `FakeDocumentSource` (+ tests).
6. LangGraph `build_pm_agent` / `run_pm_agent` over the planner (+ graph tests with FakePlanner).
7. `POST /agents/pm/plan` endpoint + dependencies + router mount (+ endpoint tests).

Each milestone is one or more atomic commits leaving both services working.
