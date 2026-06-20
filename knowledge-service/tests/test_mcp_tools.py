from app.mcp.tools import (
    add_document_tool,
    get_project_context_tool,
    semantic_search_tool,
)
from app.retrieval.retriever import Match


class FakeRetriever:
    def __init__(self):
        self.added = []

    def search(self, org_id, collection, query, top_k=5):
        self.last = (org_id, collection, query, top_k)
        return [Match(id="p1", score=0.9, text="hit", metadata={"file_id": "f1", "text": "hit"})]

    def add_text(self, org_id, collection, text, metadata):
        self.added.append((org_id, collection, text, metadata))
        return "pid-1"


def test_semantic_search_tool_shape():
    out = semantic_search_tool(FakeRetriever(), "default", "documents", "q", 3)
    assert out == {"matches": [{"id": "p1", "score": 0.9, "text": "hit",
                                "metadata": {"file_id": "f1", "text": "hit"}}]}


def test_semantic_search_tool_clamps_top_k():
    r = FakeRetriever()
    semantic_search_tool(r, "default", "documents", "q", 999)
    assert r.last[3] == 50
    semantic_search_tool(r, "default", "documents", "q", 0)
    assert r.last[3] == 1


def test_add_document_tool_returns_point_id():
    r = FakeRetriever()
    out = add_document_tool(r, "acme", "documents", "text", {"source": "x"})
    assert out == {"point_id": "pid-1"}
    assert r.added[0] == ("acme", "documents", "text", {"source": "x"})


def test_add_document_tool_defaults_metadata():
    r = FakeRetriever()
    add_document_tool(r, "acme", "documents", "text")
    assert r.added[0][3] == {}


def test_get_project_context_tool_returns_snippets():
    out = get_project_context_tool(FakeRetriever(), "default", "q")
    assert out == {"snippets": [{"text": "hit", "metadata": {"file_id": "f1", "text": "hit"}}]}
