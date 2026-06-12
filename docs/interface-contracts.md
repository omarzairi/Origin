# Interface Contracts

The two capability areas integrate at five seams. These are stable contracts — coordinate before
changing them. Machine-readable stubs live in `shared/`.

| # | Interface | Owner service | Consumer | Stub |
|---|-----------|---------------|----------|------|
| 1 | MCP Jira server | sprint-service | Knowledge & Meetings agents | `shared/mcp/tools.md` |
| 2 | Kafka `sprint.events` | sprint-service | Meeting agent | `shared/events/sprint.events.json` |
| 3 | REST `/api/v1/sprints` | sprint-service | Meeting agent | `shared/api/sprints.openapi.yaml` |
| 4 | Qdrant `org_{id}_tickets` | sprint-service | PM agent | (collection naming convention) |
| 5 | WS `sprint:ticket:updated` | sprint-service | Knowledge UI | `shared/events/websocket.events.md` |

## 1. MCP Jira server
Tools any agent can call: `jira_create_ticket`, `jira_update_sprint`, `jira_get_board`.
Defined in `shared/mcp/tools.md`. The PM and Meeting agents create tickets through these — never
by calling sprint-service REST directly.

## 2. Kafka topics
Four topics, 7-day retention (created by `infra/create-topics.sh`):

| Topic | Produced by | Consumed by |
|-------|-------------|-------------|
| `sprint.events` | sprint-service | ai-orchestrator, knowledge-service |
| `ticket.events` | sprint-service | ai-orchestrator |
| `file.ingestion.events` | knowledge-service | ai-orchestrator |
| `agent.events` | ai-orchestrator | sprint-service, knowledge-service |

Payload shape: `shared/events/*.json`. Every event carries `event_id`, `event_type`, `org_id`,
`occurred_at`, and a typed `data` object.

## 3. REST `/api/v1/sprints`
Sprint CRUD + "active sprint" lookup. Contract: `shared/api/sprints.openapi.yaml`. The Meeting
agent calls `GET /api/v1/sprints/active?org_id=...` to attach extracted action items to the right
sprint.

## 4. Qdrant `org_{id}_tickets`
sprint-service indexes tickets/sprints into `org_{id}_tickets`. The PM agent queries it (via the
MCP Qdrant server's `semantic_search`) to detect duplicate tickets before creating new ones. Always
namespace by org id.

## 5. WebSocket `sprint:ticket:updated`
Socket.IO event emitted when the board changes. The Knowledge UI subscribes to keep cross-feature
views in sync. Event name and payload are listed in `shared/events/websocket.events.md`.

---

**Rule of thumb:** anything in `shared/` is a cross-cutting contract — coordinate the change and get
a review before merging.
