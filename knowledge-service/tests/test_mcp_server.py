import asyncio

from mcp.server.fastmcp import FastMCP

from app.mcp.server import build_mcp
from app.retrieval.retriever import Match


class FakeRetriever:
    def search(self, org_id, collection, query, top_k=5):
        return [Match(id="p1", score=0.9, text="hit", metadata={"text": "hit"})]

    def add_text(self, org_id, collection, text, metadata):
        return "pid-1"


def test_build_mcp_returns_fastmcp():
    assert isinstance(build_mcp(FakeRetriever()), FastMCP)


def test_build_mcp_registers_the_three_tools():
    mcp = build_mcp(FakeRetriever())
    names = {t.name for t in asyncio.run(mcp.list_tools())}
    assert names == {"semantic_search", "add_document", "get_project_context"}
