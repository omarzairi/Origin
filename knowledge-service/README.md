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
