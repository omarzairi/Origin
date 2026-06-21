# Frontend Wiring (Knowledge & Meetings surfaces → real backends) — Design

**Date:** 2026-06-21
**Area:** Knowledge & Meetings (frontend + thin backend additions)
**Status:** Approved for planning
**Builds on:** file ingestion + RAG (merged), knowledge search (merged), PM Agent (merged),
Meeting Intelligence Agent (merged)

## Goal

Make the Next.js app functional end-to-end so every built backend can be exercised from the
browser. Today every page (`/`, `/knowledge`, `/meetings`, `/chat`) renders hardcoded mock data and
only the `/health` polling is real. This slice replaces the mocks with real API calls and adds the
two small backend pieces required to support them. The visual redesign and the 3D AI blob are a
**separate following slice** — this slice changes behavior, not aesthetics.

## Scope

**In:**
- Backend: a `GET /api/v1/documents` list endpoint on knowledge-service (+ `DocumentsRepo.list`),
  and `CORSMiddleware` on both knowledge-service and ai-orchestrator (browser calls are blocked
  without it).
- Frontend: a typed API client layer + environment-driven base URLs, and wiring of four surfaces —
  Knowledge (upload/list/search/view), Meetings (→ MeetingProposal), a new PM/PRD page
  (→ BacklogProposal), and Chat (search-only).
- A Vitest unit-test setup covering the API client.

**Out (deferred):**
- The redesign + 3D AI blob (next slice).
- A real RAG-answer chat agent (LLM synthesis with citations) — chat is search-only here.
- Auth / JWT / multi-org — `org_id` stays `"default"`.
- WebSocket / realtime updates — ingestion status is polled.
- Sprint-service surfaces (the other capability area).

## Why these boundaries

- **CORS is the unlock.** No service currently sends CORS headers, so the browser blocks every
  cross-origin call. It must land before any page can talk to a backend.
- **List endpoint is the one real gap.** knowledge-service can upload/get/get-content/search but
  cannot enumerate documents — the Knowledge page needs it. Everything else the pages need already
  exists.
- **Chat stays search-only.** A retrieve-then-synthesize answer is a new ai-orchestrator agent
  (like the PM/Meeting agents), not wiring. Wiring chat to raw search gives a useful, honest result
  now without that scope.
- **Redesign is separate.** Styling pages while their data wiring is still settling causes churn;
  wire on a stable base, then beautify.

## Architecture

```
Next.js 14 app (frontend, :3000)
  lib/api/client.ts   fetch wrapper → env base URLs, throws ApiError{status, detail}
  lib/api/knowledge.ts  upload / list / get / getContent / search   → knowledge-service :8002
  lib/api/agents.ts     planFromPrd / planMeeting                   → ai-orchestrator   :8003
  lib/api/types.ts      Document, SearchMatch, BacklogProposal, MeetingProposal
        │
        ▼  (CORS-enabled)
knowledge-service :8002                ai-orchestrator :8003
  POST /api/v1/documents               POST /api/v1/agents/pm/plan
  GET  /api/v1/documents      (NEW)    POST /api/v1/agents/meeting/plan
  GET  /api/v1/documents/{id}
  GET  /api/v1/documents/{id}/content
  GET  /api/v1/search
```

`org_id="default"` on every call. Document ingestion is asynchronous (upload returns `202`); the
Knowledge page polls `GET /documents/{id}` (or re-lists) until `status` reaches `indexed`/`failed`.

## Components — backend

| Module | Change |
|---|---|
| `knowledge-service/app/repositories/documents.py` | add `list(org_id: str, limit: int = 50) -> list[dict]` — find by `org_id`, newest first (`created_at` desc), capped at `limit` |
| `knowledge-service/app/api/v1/documents.py` | add `GET /documents?org_id=&limit=` → `{"documents": [{file_id, status, kind, filename, chunk_count, error}]}` |
| `knowledge-service/app/main.py` | add `CORSMiddleware` from `settings.cors_origins` |
| `knowledge-service/app/config.py` | add `cors_origins: str = "http://localhost:3000"` |
| `ai-orchestrator/app/main.py` | add `CORSMiddleware` from `settings.cors_origins` |
| `ai-orchestrator/app/config.py` | add `cors_origins: str = "http://localhost:3000"` |

CORS config: origins parsed from the comma-separated `cors_origins`, `allow_methods=["*"]`,
`allow_headers=["*"]`, `allow_credentials=False` (no cookies; JWT deferred). A shared helper parses
the comma-separated string into a list in each service's `main.py`.

## Components — frontend

| Module | Responsibility |
|---|---|
| `frontend/lib/api/client.ts` | `apiFetch(baseUrl, path, init)` → JSON or throws `ApiError{status, detail}`; base URLs read from `process.env.NEXT_PUBLIC_*` |
| `frontend/lib/api/types.ts` | TS mirrors: `Document`, `SearchMatch`, `ActionItem`, `MeetingProposal`, `Story`, `Epic`, `BacklogProposal` |
| `frontend/lib/api/knowledge.ts` | `uploadDocument(file, orgId)`, `listDocuments(orgId)`, `getDocument(fileId)`, `getDocumentContent(fileId)`, `search(query, orgId, collection, topK)` |
| `frontend/lib/api/agents.ts` | `planFromPrd({orgId, prdText?, fileId?})`, `planMeeting({orgId, transcript?, file?})` |
| `frontend/lib/services.ts` | health URLs switched to `NEXT_PUBLIC_*` env (keep current behavior) |
| `frontend/app/knowledge/page.tsx` | real upload + list (poll status) + search + view content |
| `frontend/app/meetings/page.tsx` | transcript textarea / audio upload → `planMeeting` → render `MeetingProposal` |
| `frontend/app/pm/page.tsx` (new) | PRD textarea (+ optional `file_id`) → `planFromPrd` → render `BacklogProposal` |
| `frontend/app/chat/page.tsx` | query → `search` → render retrieved chunks (text + source + score); no LLM |
| `frontend/app/components/top-nav.tsx` | add a "Planning" nav link → `/pm` |
| `frontend/.env.local.example` | the three `NEXT_PUBLIC_*` URLs |

## Data shapes (frontend types, mirroring backend)

```
Document       = { file_id, status: "pending"|"processing"|"indexed"|"failed", kind, filename, chunk_count, error: string|null }
SearchMatch    = { id, score, text, source?, ... }   // from GET /search "matches"
ActionItem     = { task, owner: string|null, context }
MeetingProposal= { org_id, source, transcript_chars, summary, action_items, decisions, risks, topics }
Story          = { title, description, acceptance_criteria: string[], subtasks: string[] }
Epic           = { title, description, priority: string|null, stories: Story[] }
BacklogProposal= { org_id, source, requirement_count, epics: Epic[] }
```

`SearchMatch` fields are taken from the live `GET /search` response (`matches` = list of
`asdict(m)`); the implementer confirms the exact keys against `app/retrieval/retriever.py` when
writing `types.ts`.

## Error & loading handling

- Every API call site renders three states: loading, error (shows `ApiError.detail`), success.
- Agent calls (`/pm`, `/meetings`) can take seconds and return `502` when no LLM key is configured;
  the UI surfaces the detail string rather than failing silently.
- Upload is async: after `202`, poll document status until `indexed` or `failed` (bounded retries,
  then show a "still processing" hint).
- Network/CORS failures surface a clear "can't reach <service>" message.

## Testing

- **Backend (pytest):** the new list endpoint (TestClient + fake repo → returns documents; empty
  list when none); a CORS smoke test on each service (an `OPTIONS` preflight / `Origin` request
  returns `access-control-allow-origin`). Reuses each service's existing venv.
- **Frontend (Vitest, new):** unit tests for the API client — URL/query construction, multipart vs
  JSON bodies, response parsing, and `ApiError` mapping — against a mocked `fetch`. No network.
- **Manual:** the four pages are verified in-browser against the running stack (the slice's purpose).
  Component/page tests are deferred (the redesign slice may restructure them).

## Infra / deps

- Frontend: add `vitest` (+ `@vitejs/plugin-react` / `jsdom` as needed) to `devDependencies`; add a
  `test` script. No runtime deps added this slice (three.js etc. belong to the redesign slice).
- Frontend env: `NEXT_PUBLIC_KNOWLEDGE_API_URL`, `NEXT_PUBLIC_AI_API_URL`, `NEXT_PUBLIC_SPRINT_API_URL`
  (defaults baked in so the app runs without an `.env.local`).
- Backend env: optional `CORS_ORIGINS` override on both services.
- To test in-browser the stack must be up: `make up` (Postgres/Mongo/Qdrant/MinIO/Kafka) for
  knowledge-service; ai-orchestrator with an LLM provider key (Anthropic/Groq) for the agents, and
  `faster-whisper` for the meeting audio path.

## Milestone decomposition (for the plan)

1. knowledge-service: `GET /documents` list endpoint + `DocumentsRepo.list` (+ tests).
2. CORS middleware + `cors_origins` config on both services (+ tests).
3. Frontend: API client (`client.ts`, `types.ts`, `knowledge.ts`, `agents.ts`) + env scaffolding +
   Vitest setup + client unit tests.
4. Wire `/knowledge` (upload, list with status polling, search, view content).
5. Wire `/meetings` (transcript/audio → `planMeeting` → render `MeetingProposal`).
6. Add + wire `/pm` page + "Planning" nav link (PRD → `planFromPrd` → render `BacklogProposal`).
7. Wire `/chat` to `search` (render retrieved chunks; no LLM).

Each milestone leaves the app runnable. Backend tasks (1–2) are independently testable; frontend
tasks (3–7) build on the API client from task 3.
