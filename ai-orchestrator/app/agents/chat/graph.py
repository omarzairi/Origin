import asyncio
from collections.abc import AsyncIterator

from app.agents.chat.schema import Citation, citation_from_chunk
from app.agents.chat.synthesizer import ChatSynthesizer
from app.agents.knowledge_search import KnowledgeSearch

NO_MATCH_MESSAGE = "I couldn't find anything about that in the knowledge base."


async def run_chat(
    search: KnowledgeSearch,
    synthesizer: ChatSynthesizer,
    org_id: str,
    question: str,
    collection: str = "documents",
    top_k: int = 5,
) -> AsyncIterator[tuple[str, object]]:
    """Retrieve, emit citations, then stream a grounded answer.

    Yields ("sources", list[Citation]) once, then ("token", str) for each token.
    When retrieval finds nothing, streams a fixed grounded message and skips the LLM.
    """
    chunks = await asyncio.to_thread(search.search, org_id, collection, question, top_k)
    citations: list[Citation] = [citation_from_chunk(c) for c in chunks]
    yield ("sources", citations)

    if not chunks:
        yield ("token", NO_MATCH_MESSAGE)
        return

    async for token in synthesizer.stream(question, chunks):
        yield ("token", token)
