import asyncio

from app.agents.chat.synthesizer import FakeChatSynthesizer
from app.agents.knowledge_search import RetrievedChunk


def _collect(agen):
    async def run():
        return [item async for item in agen]
    return asyncio.run(run())


def test_fake_streams_tokens_in_order_and_records_call():
    synth = FakeChatSynthesizer(tokens=["Hel", "lo", " world"])
    chunks = [RetrievedChunk(text="ctx", score=1.0, metadata={})]

    out = _collect(synth.stream("hi?", chunks))

    assert out == ["Hel", "lo", " world"]
    assert synth.calls == [("hi?", chunks)]


def test_fake_no_tokens_streams_nothing():
    assert _collect(FakeChatSynthesizer().stream("q", [])) == []
