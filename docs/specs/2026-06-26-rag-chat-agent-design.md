# RAG Chat Agent (grounded answers with citations) — Design

**Date:** 2026-06-26
**Area:** Knowledge & Meetings (ai-orchestrator agent + frontend)
**Status:** Approved for planning
**Builds on:** file ingestion + RAG (merged), knowledge search + MCP (merged), the typed frontend API
client and wired Chat page (merged), the soft-luminous redesign + AI orb (merged)

## Goal

Turn the Chat surface from raw search into a real assistant: ask a question, get a **grounded answer
synthesized from the knowledge base**, **streamed token-by-token**, with **citations** back to the
source documents. Today `/chat` calls knowledge-service `/search` directly and renders the matching
chunks — its empty state even reads "Synthesized answers come in a later release." This is that
release. It adds one new ai-orchestrator agent (the retrieve-then-synthesize step the wiring slice
deliberately left out) and rewrites the Chat page to consume it.

## Scope

**In:**
- A new ai-orchestrator agent that retrieves from the knowledge base, then synthesizes a grounded
  answer with the multi-provider LLM factory, **streamed over Server-Sent Events**, returning
  structured **citations** alongside the answer.
- A streaming endpoint `POST /api/v1/agents/chat` (`text/event-stream`).
- A **grounding guard**: when retrieval finds nothing relevant, the agent says so instead of
  inventing an answer — no LLM call is made.
- Frontend: replace the Chat page's raw-search behavior with the streaming agent — the answer
  renders incrementally and citations show as cards linking to the existing document viewer.

**Out (deferred):**
- Multi-turn conversation memory — each question is answered independently (single-shot Q&A).
- Hybrid / BM25 retrieval — reuse the current dense `/search`.
- Auth / JWT / multi-org — `org_id` stays `"default"`.
- Voice input and the wider Chat AI Workspace chrome.

## Why these boundaries

- **Synthesis is a new agent, not wiring.** A retrieve-then-synthesize answer is a distinct
  ai-orchestrator agent, exactly like the PM and Meeting agents — the wiring slice correctly scoped
  it out. It depends on the LLM factory and the knowledge-service search API, both already in place.
- **Streaming because the answer is the experience.** Tokens appearing as they generate is the
  point of a chat assistant; the orb's existing "thinking" state already anticipates it. SSE keeps
  the transport simple (one HTTP response, no WebSocket).
- **Single-shot keeps it honest and small.** Each question retrieves fresh and stands alone. The
  page still shows a transcript of past Q&As; conversation memory is a clean later enhancement and
  avoids context-budget bookkeeping in this slice.
- **Grounding guard over hallucination.** The value of a knowledge assistant is that its answers are
  traceable to sources. If nothing is retrieved, the only correct answer is "I don't have that" —
  enforced in the prompt and short-circuited when retrieval is empty.
- **Reuse dense retrieval.** The existing `/search` already returns ranked chunks with payload
  metadata (filename, file id) — enough for citations. BM25/hybrid is a knowledge-service concern
  for another day.

## Architecture

Mirrors the existing agent shape (`agents/<name>/` with a graph + a collaborator behind a Protocol,
a Fake for tests, and a real impl wired in `dependencies.py`).

```
ai-orchestrator/app/
  agents/
    knowledge_search.py     KnowledgeSearch Protocol
                              · HttpKnowledgeSearch  → GET knowledge-service /search (pragma no cover)
                              · FakeKnowledgeSearch   → canned matches for tests
    chat/
      schema.py             Citation{file_id, filename, snippet, score}; RetrievedChunk{text, metadata, score}
      synthesizer.py        ChatSynthesizer Protocol
                              · FakeChatSynthesizer  → yields deterministic tokens
                              · LLMChatSynthesizer    → get_chat_model().astream(...) (pragma no cover)
      graph.py              run_chat(): retrieve → build citations → guard → stream tokens
  api/v1/agents.py          + POST /agents/chat → StreamingResponse(text/event-stream)
  dependencies.py           + get_knowledge_search(), get_chat_synthesizer()
```

`run_chat` is an async generator. It first yields a `("sources", list[Citation])` item (citations are
known the moment retrieval returns, before any generation), then a sequence of `("token", str)` items.
The endpoint serializes those into SSE frames. The synthesizer depends only on the LangChain chat
model returned by the factory, so it runs on any configured provider (Groq, Claude, …) unchanged.

## Data flow (SSE protocol)

`POST /api/v1/agents/chat` body `{ org_id: "default", question: str, collection?: "documents" }`
→ `200 text/event-stream`:

1. Retrieve top-k chunks (k ≈ 5) via knowledge-service `/search`.
2. `event: sources` — `data:` the citations array `[{file_id, filename, snippet, score}]`, built from
   each match's `metadata` + `text` + `score`.
3. **No relevant chunks:** `event: token` frames stream a fixed grounded message
   ("I couldn't find anything about that in the knowledge base."), then `event: done`. No LLM call.
4. **Chunks found:** build a numbered-context prompt with strict grounding instructions ("answer only
   from the numbered context; if the answer isn't there, say you don't know"), then `event: token`
   frames as `astream()` yields, then `event: done`.
5. A failure in retrieval or generation emits `event: error` (`data:` a short static message) and
   closes — consistent with the agents' boundary-error convention.

Each SSE frame is `event: <name>\ndata: <json>\n\n`.

## Components — frontend

| Module | Change |
|---|---|
| `frontend/lib/api/chat.ts` (new) | `streamChat(question, {onSources, onToken, onError, signal})`: `fetch` POST, read `response.body` reader, decode and split on `\n\n`, dispatch parsed frames. The frame parser is a **pure exported function** (`parseSseFrames`) so it can be unit-tested without a network. |
| `frontend/lib/api/types.ts` | add `Citation` |
| `frontend/app/chat/page.tsx` | each turn becomes `{ id, question, answer, citations, status }`; `answer` accumulates from `onToken`; `citations` render as cards linking to `/knowledge` doc view; orb stays `intensity="active"` while streaming; empty-state copy drops the "later release" line. |

## Testing

The whole pipeline is testable with Fakes; only the HTTP and LLM impls touch the network and are
excluded from coverage.

- `KnowledgeSearch`: `HttpKnowledgeSearch` is `# pragma: no cover`; `FakeKnowledgeSearch` returns
  canned matches. 
- `ChatSynthesizer`: `FakeChatSynthesizer` yields a deterministic token list (assert order +
  concatenation); `LLMChatSynthesizer` is `# pragma: no cover`.
- `run_chat`: (a) citations are built correctly from matches (filename/file_id/snippet/score),
  (b) the **no-match guard** streams the grounded message and never calls the synthesizer,
  (c) token order is preserved end-to-end.
- Endpoint: FastAPI `TestClient` streaming — assert frames arrive as `sources` → `token…` → `done`,
  with Fakes injected through dependency-overrides; assert the error frame on a forced failure.
- Frontend: Vitest on `parseSseFrames` (partial frames, multiple frames per chunk, the `sources` /
  `token` / `done` / `error` events) plus light Chat-page wiring. Existing API-client tests stay green.
- Gates per task: `ruff check` + `pytest` (ai-orchestrator); `npx tsc --noEmit`, `npm run lint`,
  `npx vitest run`, `npm run build` (frontend).

## Infra / deps

- No new backend dependencies: `httpx` and the LLM factory are already present, and LangChain chat
  models stream natively via `astream()`.
- No new frontend dependencies: native `fetch` body streaming + `TextDecoder`.
- No new env vars (`knowledge_service_url` is already configured) and no compose changes.

## Milestone decomposition (for the plan)

1. `KnowledgeSearch` collaborator — Protocol + `HttpKnowledgeSearch` + `FakeKnowledgeSearch` (+ tests).
2. Chat `schema` + `ChatSynthesizer` — Protocol + Fake + `LLMChatSynthesizer` (+ tests).
3. `run_chat` graph — retrieve → citations → grounding guard → token stream (+ tests).
4. SSE endpoint `POST /agents/chat` + dependency wiring (+ streaming endpoint tests).
5. Frontend — `streamChat` + `parseSseFrames` (+ Vitest) and the Chat-page rewrite to stream the
   answer and render citations.

Each milestone leaves the services building, the suites green, and the app runnable; the Chat page
degrades to a clear message if retrieval or generation fails.
