# Meeting Intelligence Agent (Recording → Meeting Proposal) — Design

**Date:** 2026-06-21
**Area:** Knowledge & Meetings (Meeting Intelligence Agent) — code lives in `ai-orchestrator`
(cross-cutting plane)
**Status:** Approved for planning
**Builds on:** the PM Agent's LangGraph + injectable-collaborator pattern (merged on this branch)

## Goal

Turn a meeting recording — or a raw transcript — into a reviewable `MeetingProposal`: a summary,
action items (the draftable "tickets"), decisions, risks/blockers, and discussion topics, surfaced
for human approval. This is the second AI agent in the system; it reuses the LangGraph +
provider-factory pattern the PM Agent established and adds audio transcription behind an injectable
interface.

Two heavy/external dependencies are isolated behind injectable interfaces so CI runs fully offline:
**Whisper** (transcription) and the **LLM** (extraction).

## Scope

**In:** a LangGraph agent (`ingest → analyze → assemble`) in `ai-orchestrator` behind an injectable
`MeetingAnalyzer`; a `POST /api/v1/agents/meeting/plan` endpoint accepting **exactly one of** a
`transcript` text field or an audio `file` upload (multipart); an injectable `Transcriber`
(local faster-whisper default, env-swappable via a factory) that transcribes the upload in-process.

**Out (deferred):** diarization / participant attribution; Jira/MCP ticket write + sprint linking
(sprint-service does not exist yet — human-in-the-loop, the proposal *is* the deliverable); RAG
indexing of the transcript (knowledge-service owns the document write path); long-transcript
chunking/segmentation; hosted transcriber providers beyond the factory's extension point;
`agent.events` emission; Mongo persistence of proposals; token streaming; and frontend wiring
(the next slice).

## Why these boundaries

- **No Jira write / no sprint link.** sprint-service's MCP Jira server and `/api/v1/sprints/active`
  do not exist yet, and the project rule is human-in-the-loop (agents never auto-create tickets).
  The proposal is the deliverable; the write is a later slice.
- **Transcription at the endpoint, not in the graph.** Transcription is isolated at the request
  boundary (like the PM Agent's document fetch) so the graph always operates on text and stays
  deterministically testable — no fake transcriber threaded through the graph.
- **Heavy steps behind interfaces.** Whisper and the LLM are the only places real models are
  touched; both are `# pragma: no cover`. Tests inject fakes — no model download, no provider key.
- **Single LLM extraction call.** One structured `analyze(transcript)` call returns the whole
  extraction. Per-segment extraction over chunked long transcripts is an additive node best added
  once the core is proven.

## Architecture

```
POST /api/v1/agents/meeting/plan   (multipart)        (ai-orchestrator :8003)
   org_id, exactly one of: transcript (form field) | file (audio upload)
        │  validate exactly one of transcript / file (else 422)
        │  if file → Transcriber.transcribe(bytes, filename) → transcript   (run_in_threadpool)
        │  empty / whitespace transcript → 422
        ▼
   MeetingAgent — LangGraph StateGraph(MeetingState)
     ingest  : normalise transcript onto state
     analyze : MeetingAnalyzer.analyze(transcript) -> MeetingExtraction   (one structured LLM call)
     assemble: build MeetingProposal from state
        ▼
   200 { proposal: MeetingProposal }            ← surfaced for human approval
```

Both LLM and Whisper steps are isolated in `LLMMeetingAnalyzer` and `FasterWhisperTranscriber`.
The graph orchestration, assembly, endpoint, validation, and transcription wiring are exercised
with fakes — no real model, no audio decode.

## Components — ai-orchestrator

| Module | Responsibility |
|---|---|
| `app/agents/meeting/__init__.py` | package marker |
| `app/agents/meeting/schema.py` | Pydantic v2: `ActionItem`, `MeetingExtraction`, `MeetingProposal` |
| `app/agents/meeting/analyzer.py` | `MeetingAnalyzer` Protocol (`analyze(transcript) -> MeetingExtraction`); `FakeMeetingAnalyzer` (canned + `.calls`); `LLMMeetingAnalyzer` (real, `get_chat_model().with_structured_output(...)`, `# pragma: no cover`) |
| `app/agents/transcription.py` | `Transcriber` Protocol (`transcribe(audio, filename) -> str`); `FakeTranscriber` (canned + `.calls`); `FasterWhisperTranscriber` (lazy import, `# pragma: no cover`); `get_transcriber()` factory selecting on `TRANSCRIBER_PROVIDER` (default `faster-whisper`) |
| `app/agents/meeting/graph.py` | `MeetingState` TypedDict; `build_meeting_agent(analyzer) -> CompiledStateGraph`; `run_meeting_agent(analyzer, org_id, transcript, source) -> MeetingProposal` |
| `app/api/v1/agents.py` | add `POST /agents/meeting/plan` — validate exactly-one, transcribe if `file`, run agent, return `{proposal}` |
| `app/dependencies.py` | add `get_meeting_analyzer()`, `get_transcriber()` — overridable in tests |
| `app/config.py` | add `transcriber_provider: str = "faster-whisper"`, `whisper_model: str = "base"` |

`transcription.py` is a sibling of the existing `document_source.py` (a cross-agent collaborator),
not under `meeting/`, since transcription is reusable by future agents.

## Data shapes

```
ActionItem        = { task: str, owner: str | None, context: str }
MeetingExtraction = { summary: str, action_items: list[ActionItem],
                      decisions: list[str], risks: list[str], topics: list[str] }
MeetingProposal   = { org_id: str, source: str, transcript_chars: int,
                      summary: str, action_items: list[ActionItem],
                      decisions: list[str], risks: list[str], topics: list[str] }
```

`source` is `"transcript"` or `"audio:<filename>"`. `owner` is `null` when no assignee is named.
All list fields default to empty via `Field(default_factory=list)`. `MeetingProposal` carries the
extraction fields plus provenance (`org_id`, `source`, `transcript_chars`).

## Transcription strategy

`get_transcriber()` mirrors the LLM and embedding factories: it reads `TRANSCRIBER_PROVIDER`
(default `faster-whisper`) and returns a `Transcriber`. `FasterWhisperTranscriber` lazily imports
`faster_whisper`, loads the model named by `WHISPER_MODEL` (default `base`), and transcribes audio
bytes on CPU — no API key required. The factory leaves a clear extension point for hosted providers
(e.g. Groq / OpenAI Whisper); those are a deferred follow-up. CI never instantiates a real
transcriber (tests inject `FakeTranscriber`), so no model download happens in CI.

## LLM strategy

`LLMMeetingAnalyzer` is the only place a real model is touched for extraction. It builds the chat
model via the existing factory (`app.llm.provider.get_chat_model`) and uses LangChain
`.with_structured_output(MeetingExtraction)` for the single `analyze` step. It is intentionally
thin; CI never instantiates it (tests inject `FakeMeetingAnalyzer`). The shared `get_chat_model`
factory is **not modified**.

## Error handling

- `POST /api/v1/agents/meeting/plan`: neither or both of `transcript`/`file` → 422; empty/whitespace
  transcript (typed or transcribed) → 422; transcription failure → 502 (`"transcription failed"`,
  static); analyzer/LLM failure → 502 (`"analysis failed"`, static). Clean messages, no partial
  proposal, no exception leak (the redaction lesson from the PM slice).
- `org_id` default `"default"` (JWT deferred).

## Testing

- **Schema** (`MeetingProposal` / `MeetingExtraction` / `ActionItem`): defaults, nesting, list
  defaults via `default_factory`.
- **Analyzer** (`FakeMeetingAnalyzer`): canned extraction returned; `.calls` records the transcript.
- **Transcriber** (`FakeTranscriber`): canned transcript returned; `.calls` records input.
  `FasterWhisperTranscriber` is `# pragma: no cover` (real model).
- **Graph** (`FakeMeetingAnalyzer`): canned extraction → assert nodes run in order and the
  `MeetingProposal` assembles (`transcript_chars`, action-item nesting, `source` value).
- **Endpoint** (TestClient + `dependency_overrides`): transcript path returns a proposal; audio
  (`file`) path calls `FakeTranscriber`; 422 (neither/both/empty); 502 (analyzer raises).
- All offline with fakes — no real LLM, no audio decode, no model downloads.
- Reuses the `ai-orchestrator/.venv` (Python 3.12) provisioned for the PM slice.

## Infra / deps

- `ai-orchestrator/requirements.txt`: add `faster-whisper` (local transcription) and
  `python-multipart` (FastAPI multipart form/file parsing).
- `ai-orchestrator/app/config.py`: add `transcriber_provider`, `whisper_model`.
- `.env.example`: `TRANSCRIBER_PROVIDER=faster-whisper`, `WHISPER_MODEL=base`.
- `ffmpeg` is required locally to decode non-WAV audio (documented in the testing instructions);
  CI is unaffected because it never runs a real transcriber.
- No new compose service (the agent runs in ai-orchestrator's FastAPI). No Kafka/Mongo this slice.

## Milestone decomposition (for the plan)

1. ai-orchestrator deps/config (`faster-whisper`, `python-multipart`, `transcriber_provider`,
   `whisper_model`) + `.env.example`.
2. Meeting schemas (`ActionItem`, `MeetingExtraction`, `MeetingProposal`) (+ tests).
3. `MeetingAnalyzer` protocol + `FakeMeetingAnalyzer` + `LLMMeetingAnalyzer` (skeleton) (+ tests).
4. `Transcriber` protocol + `FakeTranscriber` + `FasterWhisperTranscriber` + `get_transcriber()`
   factory (+ tests for the fake; real is `# pragma: no cover`).
5. LangGraph `build_meeting_agent` / `run_meeting_agent` over the analyzer (+ graph tests with
   `FakeMeetingAnalyzer`).
6. `POST /api/v1/agents/meeting/plan` endpoint + dependencies + router mount (+ endpoint tests).

Each milestone is one or more atomic commits leaving ai-orchestrator working and tests green.
