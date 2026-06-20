# File Ingestion + RAG Base — Design

**Date:** 2026-06-20
**Area:** Knowledge & Meetings (`knowledge-service`)
**Status:** Approved for planning

## Goal

Deliver the document **write path** for the knowledge base: a user uploads a document, and
its content ends up as searchable vectors in Qdrant. This is the foundation every Knowledge
& Meetings capability builds on (RAG search, PM Agent duplicate detection, meeting transcript
indexing).

Out of scope for this slice: the search/query API, MCP Qdrant server, hybrid BM25 retrieval,
audio/video ingestion, Celery, retry/DLQ, and JWT enforcement. Each is a deliberate later
step (see *Deferred*).

## Scope

**In:** upload endpoint, file storage (MinIO), text extraction (PDF, DOCX, Markdown — `.txt`
folded into the `markdown` kind), metadata persistence (Mongo), `file.ingestion.events`
emission (Kafka), a Kafka consumer worker that extracts → chunks → embeds → indexes into
`org_{id}_documents` (Qdrant), and lifecycle status tracking.

> File types are bounded by the `data.kind` enum in
> `shared/events/file.ingestion.events.json` (`pdf|docx|markdown|audio|video`). This slice
> handles `pdf`, `docx`, and `markdown` (audio/video belong to the Meeting agent). The
> enum has no `txt`, so `.txt` uploads are extracted as plain text and tagged `markdown`.

**Out:** anything in *Deferred*.

## Architecture

Two processes sharing one codebase and Docker image, decoupled by a Kafka topic:

```
POST /api/v1/documents (multipart)
          │  knowledge-service API (:8002)
          │  1. validate type + size
          │  2. put bytes → MinIO (storage_key)
          │  3. insert Mongo metadata (status=pending)
          │  4. emit file.ingestion.events
          ▼
   202 Accepted { document_id, status: "pending" }

file.ingestion.events ──► ingestion worker (Kafka consumer, `python -m app.worker`)
          a. get bytes ← MinIO
          b. extract text by mime          (status=processing)
          c. chunk (recursive + overlap)
          d. embed (provider factory)
          e. upsert chunk vectors → Qdrant org_{id}_documents
          f. update Mongo metadata          (status=indexed | failed)
```

The API never blocks on extraction/embedding; it returns `202` once the file is durably
stored and the `file.uploaded` event is emitted. The worker scales and restarts
independently. This matches the `file.ingestion.events` interface contract
(`docs/interface-contracts.md` §2): the API emits `file.uploaded`; the worker emits
`file.parsed` (after extraction), then `file.indexed` on success or `file.failed` on error.
Downstream consumers (e.g. ai-orchestrator agents) can subscribe to the same topic.

## Components

Each unit is small, single-purpose, and testable in isolation.

| Module | Responsibility | Depends on |
|---|---|---|
| `app/storage/` | `Storage` protocol + `MinioStorage` (put/get/delete by key) | boto3 (S3 API) |
| `app/extraction/` | `extract_text(data, mime) -> str`; one extractor per type via a mime registry | pypdf, python-docx |
| `app/chunking/` | `chunk(text) -> list[Chunk]`; recursive char splitter, configurable size/overlap | — |
| `app/embeddings/` | `EmbeddingProvider` protocol + factory by `EMBEDDING_PROVIDER`; exposes `dimension` | fastembed (default), openai (opt) |
| `app/vectorstore/` | Qdrant wrapper: ensure collection (HNSW, size from provider), upsert chunk points | qdrant-client |
| `app/events/` | Kafka producer (emit) + consumer loop (worker); payloads per `shared/events/` | kafka-python / aiokafka |
| `app/repositories/` | Mongo `documents` collection: metadata CRUD + status transitions | pymongo |
| `app/api/v1/documents.py` | `POST /documents` (upload), `GET /documents/{id}` (status) | the above |
| `app/worker.py` | Consumer entrypoint wiring extraction→chunk→embed→index | the above |

### Embedding factory

Mirrors `ai-orchestrator/app/llm/provider.py`. Selected by `EMBEDDING_PROVIDER`:
- **`fastembed` (default):** local BGE model, no API key, runs offline. Zero-config dev/CI.
- **`openai`:** `text-embedding-3-large`, 3072-dim, via env (blueprint-faithful path).

The Qdrant collection vector size is read from the active provider's `dimension` — never
hardcoded — so swapping providers is a config change (re-embedding required, per CONCERNS.md).

## Data

**Mongo `documents`:** `_id` is the `file_id` carried in events.
```
{ _id (= file_id), org_id, filename, mime, kind, size, storage_key,
  status: "pending" | "processing" | "indexed" | "failed",
  chunk_count, error, created_at, updated_at }
```
`kind` is the contract enum value (`pdf|docx|markdown`); `mime` is the raw upload content
type. `status` is the internal lifecycle and mirrors the emitted event types
(`pending`→`file.uploaded`, `processing`→`file.parsed`, `indexed`→`file.indexed`,
`failed`→`file.failed`).

**Qdrant `org_{id}_documents`:** one point per chunk, vector from the embedding provider,
payload `{ file_id, chunk_index, text, org_id }`. Point id is deterministic from
`(file_id, chunk_index)` so re-processing is idempotent.

**`org_id`:** auth is not yet enforced. The upload accepts `org_id` as a form field,
defaulting to `"default"` → collection `org_default_documents` (matches the blueprint's
initial collection). JWT-derived `org_id` is wired when auth lands.

## Event contract

`file.ingestion.events` payloads follow `shared/events/file.ingestion.events.json` exactly
(a locked `shared/` contract — not modified here):

- Envelope: `event_id` (uuid), `event_type`, `org_id`, `occurred_at` (date-time).
- `event_type` ∈ `file.uploaded | file.parsed | file.indexed | file.failed`.
- `data`: required `file_id`, `kind` (`pdf|docx|markdown`); optional `filename`,
  `collection` (e.g. `org_default_documents`), `chunk_count`.

The API emits `file.uploaded`; the worker consumes the topic and emits `file.parsed` /
`file.indexed` / `file.failed` as it progresses.

## Error handling

- **Upload:** unsupported mime → `400`; oversize → `413`; both rejected *before* storing.
- **Worker:** each stage wrapped; on failure set `status=failed` + `error`, then ack the
  message (no poison-pill loop in the base — retry/DLQ is deferred and noted in CONCERNS.md).
- **Idempotency:** deterministic point ids + status guard make event replay safe.

## Testing

- **Unit:** each extractor (sample fixtures), chunker (boundaries + overlap), embedding
  factory (deterministic stub provider), storage against a fake.
- **Integration:** `POST /documents` asserts MinIO put + Mongo record (`pending`) + event
  emitted, using fakes for Kafka/Qdrant/MinIO to keep CI fast; one worker test drives a fake
  event through extract→chunk→embed→upsert and asserts `status=indexed` + chunk count.
- Follows the existing `pytest` + per-service `tests/` convention.

## Infra delta

- Add **MinIO** to `docker-compose.yml` (console + API ports, volume) and to `.env.example`
  (`MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`).
- Add a **worker** service to compose (same `./knowledge-service` build, command
  `python -m app.worker`, `depends_on` qdrant/mongo/kafka/minio).
- `knowledge-service/requirements.txt`: `pypdf`, `python-docx`, `fastembed`,
  `qdrant-client`, `kafka-python` (or `aiokafka`), `boto3`, `pymongo`.
- `knowledge-service/app/config.py`: MinIO, Qdrant, Mongo, Kafka, and embedding settings.

## Deferred (YAGNI for this slice)

Search/query endpoint · MCP Qdrant server · hybrid BM25/sparse vectors · Celery ·
retry/DLQ · JWT-derived `org_id` · audio/video ingestion.

## Milestone decomposition (for the implementation plan)

1. Config + dependencies + MinIO in compose.
2. Storage abstraction (`MinioStorage`) + tests.
3. Mongo `documents` repository + status lifecycle + tests.
4. Upload endpoint (validate → store → metadata → emit) + `GET /documents/{id}` + tests.
5. Extraction registry (PDF/DOCX/MD/TXT) + tests.
6. Chunking + tests.
7. Embedding factory (fastembed default) + tests.
8. Qdrant vectorstore wrapper (collection ensure + upsert) + tests.
9. Worker: consume event → run pipeline → update status + test.
10. Compose worker service + end-to-end smoke + docs touch-up.

Each milestone is one or more atomic commits and leaves the service in a working state.
