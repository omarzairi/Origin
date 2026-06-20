"""Pure tool functions for the MCP Qdrant server.

Output shapes match shared/mcp/tools.md. Kept free of any MCP-framework import
so they are unit-testable with a fake retriever.
"""
from dataclasses import asdict


def semantic_search_tool(retriever, org_id, collection, query, top_k=5) -> dict:
    top_k = min(max(int(top_k), 1), 50)
    matches = retriever.search(org_id, collection, query, top_k)
    return {"matches": [asdict(m) for m in matches]}


def add_document_tool(retriever, org_id, collection, text, metadata=None) -> dict:
    point_id = retriever.add_text(org_id, collection, text, metadata or {})
    return {"point_id": point_id}


def get_project_context_tool(retriever, org_id, query) -> dict:
    matches = retriever.search(org_id, "documents", query, 5)
    return {"snippets": [{"text": m.text, "metadata": m.metadata} for m in matches]}
