from app.config import settings
from app.embeddings.base import EmbeddingProvider


def build_embedding_provider() -> EmbeddingProvider:
    provider = settings.embedding_provider
    if provider == "stub":
        from app.embeddings.stub import StubEmbeddingProvider

        return StubEmbeddingProvider()
    if provider == "fastembed":
        from app.embeddings.fastembed_provider import FastEmbedProvider

        return FastEmbedProvider(settings.embedding_model)
    if provider == "openai":
        raise ValueError(
            "openai embedding provider not yet wired (set EMBEDDING_PROVIDER=fastembed)"
        )
    raise ValueError(f"unknown embedding provider: {provider}")
