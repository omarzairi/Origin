from collections.abc import AsyncIterator
from typing import Protocol

from app.agents.knowledge_search import RetrievedChunk


class ChatSynthesizer(Protocol):
    def stream(
        self, question: str, chunks: list[RetrievedChunk]
    ) -> AsyncIterator[str]: ...


class FakeChatSynthesizer:
    """Deterministic synthesizer for tests — yields canned tokens, records calls."""

    def __init__(self, tokens: list[str] | None = None):
        self._tokens = tokens or []
        self.calls: list[tuple] = []

    async def stream(
        self, question: str, chunks: list[RetrievedChunk]
    ) -> AsyncIterator[str]:
        self.calls.append((question, chunks))
        for token in self._tokens:
            yield token


class LLMChatSynthesizer:  # pragma: no cover - requires a configured provider
    """Real synthesizer: grounds the answer in the retrieved context, streamed."""

    _SYSTEM = (
        "You are a knowledge assistant. Answer the question using ONLY the numbered "
        "context below. If the context does not contain the answer, say you don't "
        "know. Where useful, cite sources inline as [n]."
    )

    def __init__(self, temperature: float = 0.2):
        self._temperature = temperature

    def _model(self):
        from app.llm.provider import get_chat_model

        return get_chat_model(temperature=self._temperature)

    async def stream(
        self, question: str, chunks: list[RetrievedChunk]
    ) -> AsyncIterator[str]:
        context = "\n\n".join(f"[{i + 1}] {c.text}" for i, c in enumerate(chunks))
        prompt = f"{self._SYSTEM}\n\nContext:\n{context}\n\nQuestion: {question}"
        async for part in self._model().astream(prompt):
            text = getattr(part, "content", "")
            if isinstance(text, str) and text:
                yield text
