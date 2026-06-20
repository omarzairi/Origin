import pytest

from app.embeddings.base import EmbeddingProvider
from app.embeddings.stub import StubEmbeddingProvider


def test_stub_provider_is_deterministic_and_sized():
    p: EmbeddingProvider = StubEmbeddingProvider(dimension=8)
    v1 = p.embed(["hello"])
    v2 = p.embed(["hello"])
    assert p.dimension == 8
    assert len(v1) == 1 and len(v1[0]) == 8
    assert v1 == v2  # deterministic
    assert p.embed(["hello", "world"])  # batch of 2
    assert len(p.embed(["a", "b"])) == 2


def test_factory_returns_stub_when_configured(monkeypatch):
    from app.config import settings
    from app.embeddings.factory import build_embedding_provider

    monkeypatch.setattr(settings, "embedding_provider", "stub")
    provider = build_embedding_provider()
    assert provider.dimension > 0
    vec = provider.embed(["smoke"])
    assert len(vec) == 1
    assert len(vec[0]) == provider.dimension


def test_factory_rejects_unknown(monkeypatch):
    from app.config import settings
    from app.embeddings.factory import build_embedding_provider

    monkeypatch.setattr(settings, "embedding_provider", "nope")
    with pytest.raises(ValueError):
        build_embedding_provider()


def test_factory_openai_not_yet_wired(monkeypatch):
    from app.config import settings
    from app.embeddings.factory import build_embedding_provider

    monkeypatch.setattr(settings, "embedding_provider", "openai")
    with pytest.raises(ValueError, match="not yet wired"):
        build_embedding_provider()
