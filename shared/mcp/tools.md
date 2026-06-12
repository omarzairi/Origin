# MCP Tool Contracts

Agents call tools through MCP servers, never by hitting another service's REST API directly.
Two MCP servers:

## MCP Jira server (`sprint-service`)

| Tool | Input | Output | Notes |
|------|-------|--------|-------|
| `jira_create_ticket` | `{ org_id, sprint_id?, title, description, priority, assignee? }` | `{ ticket_id, url }` | Human-in-the-loop: surfaces for approval before write |
| `jira_update_sprint` | `{ org_id, sprint_id, fields }` | `{ ok }` | |
| `jira_get_board` | `{ org_id, sprint_id }` | `{ columns, tickets[] }` | Read-only |
| `jira_get_tickets` | `{ org_id, sprint_id?, status? }` | `{ tickets[] }` | Read-only |

## MCP Qdrant server (`knowledge-service`)

| Tool | Input | Output | Notes |
|------|-------|--------|-------|
| `semantic_search` | `{ org_id, collection, query, top_k }` | `{ matches[] }` | Hybrid dense + BM25 |
| `add_document` | `{ org_id, collection, text, metadata }` | `{ point_id }` | Embeds then upserts |
| `get_project_context` | `{ org_id, query }` | `{ snippets[] }` | Convenience over documents collection |

**Collections:** `org_{id}_tickets` (sprint-service indexes; the PM agent queries it for duplicate
detection), `org_{id}_documents` (knowledge-service indexes PRDs/transcripts).

> These signatures are the agreed contract so both areas can build against them independently.
