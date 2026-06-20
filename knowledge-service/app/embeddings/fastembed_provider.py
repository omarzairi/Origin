class FastEmbedProvider:
    """Local embeddings via fastembed (no API key). Model downloads once, then cached."""

    def __init__(self, model_name: str):
        from fastembed import TextEmbedding  # lazy: avoids heavy import at module load

        self._model = TextEmbedding(model_name=model_name)
        # fastembed exposes model dim via a sample embedding.
        self._dim = len(next(iter(self._model.embed(["_"]))))

    @property
    def dimension(self) -> int:
        return self._dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self._model.embed(texts)]
