from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    index: int
    text: str


def chunk_text(text: str, *, size: int = 1000, overlap: int = 200) -> list[Chunk]:
    """Split text into overlapping character windows.

    Empty / whitespace-only windows are dropped. `index` is sequential from 0.
    """
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    if not text.strip():
        return []

    step = size - overlap
    chunks: list[Chunk] = []
    start = 0
    idx = 0
    while start < len(text):
        window = text[start : start + size]
        if window.strip():
            chunks.append(Chunk(index=idx, text=window))
            idx += 1
        start += step
    return chunks
