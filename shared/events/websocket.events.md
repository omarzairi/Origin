# WebSocket (Socket.IO) events

Realtime events pushed to the `frontend`. Namespaced `domain:entity:action`.

| Event | Emitted by | Payload | Consumer |
|-------|-----------|---------|----------|
| `sprint:ticket:updated` | sprint-service | `{ org_id, sprint_id, ticket_id, status, assignee }` | Sprint Board, Knowledge UI |
| `sprint:burndown:updated` | sprint-service | `{ org_id, sprint_id, remaining_points, date }` | Risk Dashboard |
| `agent:token` | ai-orchestrator | `{ run_id, token }` | Chat / agent-streaming views (token-by-token) |
| `agent:status` | ai-orchestrator | `{ run_id, agent, node, requires_human }` | All agent UIs |

Rooms are scoped per `org_id` (e.g. `org_{id}`) so tenants never receive each other's events.
