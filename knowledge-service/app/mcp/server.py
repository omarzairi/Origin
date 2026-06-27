from mcp.server.fastmcp import FastMCP

from app.config import settings
from app.mcp.tools import (
    add_document_tool,
    get_project_context_tool,
    semantic_search_tool,
)


def build_mcp(retriever) -> FastMCP:
    """Build the MCP Qdrant server with the three contract tools bound to a retriever."""
    mcp = FastMCP("knowledge-qdrant", host=settings.mcp_host, port=settings.mcp_port)

    @mcp.tool()
    def semantic_search(org_id: str, collection: str, query: str, top_k: int = 5) -> dict:
        """Dense semantic search over an org's Qdrant collection."""
        return semantic_search_tool(retriever, org_id, collection, query, top_k)

    @mcp.tool()
    def add_document(org_id: str, collection: str, text: str, metadata: dict | None = None) -> dict:
        """Embed text and upsert it as a single point; returns the point id."""
        return add_document_tool(retriever, org_id, collection, text, metadata)

    @mcp.tool()
    def get_project_context(org_id: str, query: str) -> dict:
        """Convenience retrieval over the org's documents collection."""
        return get_project_context_tool(retriever, org_id, query)

    return mcp
