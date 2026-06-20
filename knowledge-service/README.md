# knowledge-service — Knowledge & Meetings

FastAPI backend owning file ingestion (PDF/DOCX/audio/video), the RAG pipeline
(chunking, embedding, hybrid dense+BM25 search), and the **MCP Qdrant server**.
Consumes `file.ingestion.events`. Indexes into Qdrant `org_{id}_documents`.

## Run
```bash
docker compose --profile apps up -d --build knowledge-service
# or locally (Python 3.12):
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

`GET /health` → `{"status": "ok", "service": "knowledge-service"}`

## Status
Skeleton: health endpoint + `/api/v1/documents` stub. Ingestion, embedding, and semantic
search come next.

## Local run

```bash
make up                 # infra incl. MinIO, Qdrant, Mongo, Kafka
make topics             # create Kafka topics (incl. file.ingestion.events)
docker compose --profile apps up -d --build knowledge-service knowledge-worker

# upload a document
curl -F "file=@README.md;type=text/markdown" -F org_id=default \
  http://localhost:8002/api/v1/documents
# poll status until "indexed"
curl http://localhost:8002/api/v1/documents/<file_id>
```

## Search & MCP

```bash
# semantic search over indexed documents
curl "http://localhost:8002/api/v1/search?org_id=default&query=onboarding&top_k=5"

# the MCP Qdrant server (semantic_search / add_document / get_project_context)
# runs as the knowledge-mcp service over streamable-http on :8004
docker compose --profile apps up -d --build knowledge-mcp
```
