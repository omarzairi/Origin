from app.agents.chat.schema import Citation, citation_from_chunk
from app.agents.knowledge_search import RetrievedChunk


def test_citation_from_chunk_maps_metadata():
    chunk = RetrievedChunk(
        text="the answer is 42",
        score=0.87,
        metadata={"file_id": "f1", "filename": "guide.md"},
    )
    c = citation_from_chunk(chunk)
    assert c == Citation(file_id="f1", filename="guide.md", snippet="the answer is 42", score=0.87)


def test_citation_truncates_snippet_to_280_chars():
    chunk = RetrievedChunk(text="x" * 500, score=0.1, metadata={})
    c = citation_from_chunk(chunk)
    assert len(c.snippet) == 280
    assert c.file_id is None and c.filename is None
