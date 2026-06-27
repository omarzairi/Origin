from app.agents.knowledge_search import FakeKnowledgeSearch, RetrievedChunk


def test_fake_returns_chunks_and_records_call():
    chunks = [
        RetrievedChunk(text="alpha", score=0.9, metadata={"filename": "a.md"}),
        RetrievedChunk(text="beta", score=0.5, metadata={"filename": "b.md"}),
    ]
    search = FakeKnowledgeSearch(chunks)

    out = search.search("default", "documents", "q", top_k=5)

    assert [c.text for c in out] == ["alpha", "beta"]
    assert search.calls == [("default", "documents", "q", 5)]


def test_fake_respects_top_k():
    chunks = [RetrievedChunk(text=str(i), score=1.0, metadata={}) for i in range(5)]
    out = FakeKnowledgeSearch(chunks).search("o", "documents", "q", top_k=2)
    assert [c.text for c in out] == ["0", "1"]


def test_fake_empty_by_default():
    assert FakeKnowledgeSearch().search("o", "documents", "q", top_k=5) == []
