from fastapi.testclient import TestClient

from app.agents.chat.graph import NO_MATCH_MESSAGE
from app.agents.chat.synthesizer import FakeChatSynthesizer
from app.agents.knowledge_search import FakeKnowledgeSearch, RetrievedChunk
from app.dependencies import get_chat_synthesizer, get_knowledge_search
from app.main import app

CHUNKS = [RetrievedChunk(text="alpha", score=0.9, metadata={"file_id": "f1", "filename": "a.md"})]

app.dependency_overrides[get_knowledge_search] = lambda: FakeKnowledgeSearch(CHUNKS)
app.dependency_overrides[get_chat_synthesizer] = lambda: FakeChatSynthesizer(tokens=["Hel", "lo"])
client = TestClient(app)


def test_chat_streams_sources_tokens_and_done():
    resp = client.post("/api/v1/agents/chat", json={"question": "hi?"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    body = resp.text
    assert "event: sources" in body
    assert '"filename": "a.md"' in body
    assert "event: token" in body
    assert '"Hel"' in body and '"lo"' in body
    assert "event: done" in body
    assert body.index("event: sources") < body.index("event: token") < body.index("event: done")


def test_chat_no_match_streams_grounded_message():
    app.dependency_overrides[get_knowledge_search] = lambda: FakeKnowledgeSearch([])
    try:
        body = client.post("/api/v1/agents/chat", json={"question": "hi?"}).text
        assert "event: sources\ndata: []" in body
        assert NO_MATCH_MESSAGE in body
    finally:
        app.dependency_overrides[get_knowledge_search] = lambda: FakeKnowledgeSearch(CHUNKS)


def test_chat_empty_question_returns_422():
    assert client.post("/api/v1/agents/chat", json={"question": "  "}).status_code == 422


def test_chat_synthesizer_failure_emits_error_frame():
    class BoomSynthesizer:
        async def stream(self, question, chunks):
            raise RuntimeError("boom")
            yield  # pragma: no cover - marks this an async generator

    app.dependency_overrides[get_chat_synthesizer] = lambda: BoomSynthesizer()
    try:
        body = client.post("/api/v1/agents/chat", json={"question": "hi?"}).text
        assert "event: error" in body
        assert "boom" not in body
        assert "RuntimeError" not in body
    finally:
        app.dependency_overrides[get_chat_synthesizer] = lambda: FakeChatSynthesizer(
            tokens=["Hel", "lo"]
        )
