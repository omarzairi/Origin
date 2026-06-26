import asyncio

from app.agents.chat.graph import NO_MATCH_MESSAGE, run_chat
from app.agents.chat.synthesizer import FakeChatSynthesizer
from app.agents.knowledge_search import FakeKnowledgeSearch, RetrievedChunk


def _collect(agen):
    async def run():
        return [item async for item in agen]
    return asyncio.run(run())


def _chunks():
    return [
        RetrievedChunk(text="alpha", score=0.9, metadata={"file_id": "f1", "filename": "a.md"}),
        RetrievedChunk(text="beta", score=0.4, metadata={"file_id": "f2", "filename": "b.md"}),
    ]


def test_emits_sources_then_tokens_in_order():
    search = FakeKnowledgeSearch(_chunks())
    synth = FakeChatSynthesizer(tokens=["He", "llo"])

    items = _collect(run_chat(search, synth, "default", "hi?"))

    assert items[0][0] == "sources"
    citations = items[0][1]
    assert [c.filename for c in citations] == ["a.md", "b.md"]
    assert items[1:] == [("token", "He"), ("token", "llo")]


def test_no_match_streams_grounded_message_without_calling_synthesizer():
    search = FakeKnowledgeSearch([])  # nothing retrieved
    synth = FakeChatSynthesizer(tokens=["should not run"])

    items = _collect(run_chat(search, synth, "default", "hi?"))

    assert items == [("sources", []), ("token", NO_MATCH_MESSAGE)]
    assert synth.calls == []


def test_passes_collection_and_top_k_to_search():
    search = FakeKnowledgeSearch(_chunks())
    _collect(run_chat(search, FakeChatSynthesizer(), "acme", "q", collection="tickets", top_k=3))
    assert search.calls == [("acme", "tickets", "q", 3)]
