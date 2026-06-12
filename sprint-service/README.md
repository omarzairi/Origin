# sprint-service — Sprint Intelligence

FastAPI backend owning sprints, velocity, burn-down, Jira sync, and the **MCP Jira server**.
Produces `sprint.events` and `ticket.events` on Kafka. Exposes `/api/v1/sprints`
(contract: `shared/api/sprints.openapi.yaml`).

## Run
```bash
# via Docker (from repo root)
docker compose --profile apps up -d --build sprint-service

# locally (needs Python 3.12)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

`GET /health` → `{"status": "ok", "service": "sprint-service"}`

## Status
Skeleton: health endpoint + `/api/v1/sprints` stub. Sprint CRUD, Jira OAuth sync, and Kafka
producers come next.
