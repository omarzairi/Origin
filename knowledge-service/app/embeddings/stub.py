import hashlib


class StubEmbeddingProvider:
    """Deterministic, offline embedding for tests and local smoke runs."""

    def __init__(self, dimension: int = 384):
        self._dim = dimension

    @property
    def dimension(self) -> int:
        return self._dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            # Repeat the 32-byte digest to fill `dimension` floats in [0, 1).
            vec = [digest[i % len(digest)] / 255.0 for i in range(self._dim)]
            vectors.append(vec)
        return vectors
