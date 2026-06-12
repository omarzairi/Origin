# ai-orchestrator

The AI plane: LangGraph agent runtime, the **multi-provider LLM factory**, RAG calls, MCP routing.
Emits `agent.events`. Hosts all four agents (Scrum Master, Sprint Risk, PM, Meeting) as they come
online.

> Cross-cutting — both capability areas depend on it, so changes here get extra review.

## Multi-provider LLM — "even the free ones"

`app/llm/provider.py` builds a LangChain chat model from env, so agents never hardcode a vendor:

| `LLM_PROVIDER` | Model example | Cost |
|----------------|---------------|------|
| `anthropic` (default) | `claude-opus-4-8`, `claude-sonnet-4-6` | paid |
| `groq` | `llama-3.3-70b-versatile` | free tier |
| `openrouter` | `meta-llama/llama-3.1-8b-instruct:free` | free |
| `ollama` | `llama3.1` (local) | free |

```python
from app.llm.provider import get_chat_model
llm = get_chat_model()          # respects LLM_PROVIDER / LLM_MODEL
```

## Run
```bash
docker compose --profile apps up -d --build ai-orchestrator
# or locally (Python 3.12):
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8003
```

`GET /health` → `{"status": "ok", "service": "ai-orchestrator"}`
`GET /api/v1/llm/info` → the resolved provider/model (no secrets).

## Status
Skeleton: health endpoint + LLM factory + provider-info endpoint. LangGraph agents come next.
