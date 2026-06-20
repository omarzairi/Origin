# Knowledge Search + MCP Qdrant Server — Design

**Date:** 2026-06-20
**Area:** Knowledge & Meetings (`knowledge-service`)
**Status:** Approved for planning
**Builds on:** `2026-06-20-file-ingestion-rag-base-design.md` (the write path)

## Goal

Turn the indexed vectors from the write path into answers — the **read path**. A shared
retrieval core, exposed two ways: a REST search endpoint for the Knowledge Base UI, and the
MCP Qdrant server (the agent-facing seam, interface contract #4/#5). This unblocks the PM
Agent (duplicate detection / project context) and conversational RAG in the UI.

## Scope

**In:** a `Retriever` core (embed query → Qdrant search → matches; embed text → upsert →
point id); a `GET /api/v1/search` REST endpoint; the MCP Qdrant server (`semantic_search`,
`add_document`, `get_project_context`) run as its own `knowledge-mcp` process. **Dense-only**
search against the existing index — no changes to the shipped write path.

**Out (deferred):** hybrid BM25/sparse retrieval, reranking / cross-encoder, JWT-derived
`org_id`, result streaming, pagination.

## Architecture

```
              ┌──────────── retrieval core (app/retrieval/) ────────────┐
              │ Retriever(embedder, store):                              │
              │   search(collection, query, top_k) -> list[Match]        │
              │   add_text(collection, text, metadata) -> point_id       │
              └──────────────────────────────────────────────────────────┘
                     ▲                                     ▲
        REST — FastAPI (:8002)                  MCP server — FastMCP (:8004,
   GET /api/v1/search?org_id&query             new `knowledge-mcp` process)
       &top_k&collection                       tools: semantic_search,
       -> { matches[] }                        add_document, get_project_context
```

Both surfaces are thin adapters over one `Retriever`. The query path reuses the **embedding
factory** (Slice 1) for the query vector and a Qdrant **search**; `add_text` reuses the
embedder + an upsert. A logical collection name (`documents` | `tickets`) expands to
`org_{id}_{name}` — the same namespacing convention as the write path.

## Components

| Module | Responsibility |
|---|---|
| `app/retrieval/__init__.py` | package marker |
| `app/retrieval/retriever.py` | `Match` dataclass (`id, score, text, metadata`); `Retriever.search(...)` and `Retriever.add_text(...)`; collection-not-found → empty list |
| `app/vectorstore/qdrant_store.py` | **extend** with `search(collection, vector, top_k) -> list[ScoredPoint]` and `add_point(collection, vector, payload) -> str` (ensure_collection first). Existing methods untouched. |
| `app/api/v1/search.py` | `GET /api/v1/search` → `{matches[]}`; replaces the old 501 `/search` stub |
| `app/api/v1/__init__.py` | **modify**: mount the search router alongside documents |
| `app/dependencies.py` | **modify**: add `get_retriever()` (embedder + store) |
| `app/mcp/__init__.py` | package marker |
| `app/mcp/server.py` | `build_mcp(retriever)` → FastMCP instance with the 3 tools defined over the retriever |
| `app/mcp/__main__.py` | `python -m app.mcp` — builds a real retriever, runs FastMCP over Streamable HTTP (`# pragma: no cover`) |

## The three MCP tools (contract: `shared/mcp/tools.md`)

- `semantic_search(org_id, collection, query, top_k) -> {matches: [{id, score, text, metadata}]}`
  — embed `query`, Qdrant search on `org_{id}_{collection}`, map hits to matches.
- `add_document(org_id, collection, text, metadata) -> {point_id}` — embed `text`, upsert one
  point into `org_{id}_{collection}` with `metadata` as payload. Point id is a fresh `uuid4`
  (an arbitrary "index this snippet" call; no natural key, no Mongo record — distinct from the
  file pipeline).
- `get_project_context(org_id, query) -> {snippets: [{text, metadata}]}` — convenience wrapper:
  `semantic_search` on the `documents` collection, returns text snippets.

The REST `GET /api/v1/search` mirrors `semantic_search` (default `collection=documents`,
default `top_k=5`).

## Data flow & error handling

1. **Search:** query → embed (factory) → `store.search(org_{id}_{collection}, vector, top_k)`
   (cosine) → map each scored point to `Match{id, score, text=payload.text,
   metadata=payload}`.
2. **add_text:** text → embed → `store.add_point(...)` (ensures the collection exists, vector
   size from the active provider) → return the uuid4 point id.
3. **Missing / empty collection:** return `[]` (Qdrant "collection not found" is caught and
   treated as no results — a not-yet-indexed org is not an error).
4. **`top_k`:** default 5, capped at 50 (REST returns 422 on invalid; the tool clamps).
5. **Embedding error:** surfaced — 500 on REST, tool error on MCP.
6. **`org_id`:** passed explicitly, default `"default"` (JWT deferred, consistent with Slice 1).

## Testing

- **Retriever** (unit): `FakeQdrant` returning scored hits + `StubEmbeddingProvider` → assert
  hit→Match mapping, empty/missing-collection → `[]`, `add_text` upserts one point and returns
  its id.
- **QdrantStore** (unit): `search`/`add_point` against the fake → correct call shape, ensure
  before add.
- **REST** (integration): `TestClient` + `app.dependency_overrides[get_retriever]` → search
  returns matches with citations; missing collection → empty; `top_k` out of range → 422.
- **MCP tools** (unit): build the FastMCP tools over a fake `Retriever`, call the tool
  functions directly → assert output shapes exactly match the contract (`matches[]`,
  `point_id`, `snippets[]`). The transport run loop is `# pragma: no cover`.
- All offline with fakes — no live Qdrant, no model downloads — consistent with Slice 1.

## Infra delta

- **`knowledge-mcp`** service in `docker-compose.yml` (`apps` profile, same
  `./knowledge-service` build, `command: ["python","-m","app.mcp"]`, port `8004`,
  `depends_on: [qdrant]`).
- `knowledge-service/requirements.txt`: add `mcp` (official MCP Python SDK / FastMCP).
- `knowledge-service/app/config.py`: add `mcp_port: int = 8004` (+ host/transport as needed).
- `.env.example`: `KNOWLEDGE_MCP_PORT=8004`.

## Milestone decomposition (for the plan)

1. Extend `QdrantStore` with `search` + `add_point` (+ tests).
2. `Retriever` core (`search`, `add_text`, `Match`) (+ tests).
3. `get_retriever` dependency + `GET /api/v1/search` endpoint + router mount (+ tests).
4. MCP server: `build_mcp(retriever)` with the 3 tools (+ tool-level tests).
5. `python -m app.mcp` entrypoint + `mcp` dependency + config.
6. `knowledge-mcp` compose service + `.env.example` + README run path.

Each milestone is one or more atomic commits leaving the service working.
