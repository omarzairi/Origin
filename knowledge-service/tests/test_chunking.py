import pytest

from app.chunking import Chunk, chunk_text


def test_short_text_is_one_chunk():
    chunks = chunk_text("hello", size=100, overlap=10)
    assert chunks == [Chunk(index=0, text="hello")]


def test_long_text_splits_with_overlap():
    text = "abcdefghij" * 5  # 50 chars
    chunks = chunk_text(text, size=20, overlap=5)
    assert len(chunks) >= 3
    assert [c.index for c in chunks] == list(range(len(chunks)))
    # overlap: end of chunk 0 reappears at start of chunk 1
    assert chunks[0].text[-5:] == chunks[1].text[:5]


def test_blank_text_yields_no_chunks():
    assert chunk_text("   \n  ", size=10, overlap=2) == []


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_text("abc", size=10, overlap=10)


def test_overlap_one_below_size_is_allowed():
    chunks = chunk_text("abcdef", size=3, overlap=2)
    assert [c.index for c in chunks] == list(range(len(chunks)))
    assert chunks[0].text == "abc"


def test_blank_window_keeps_index_sequential():
    chunks = chunk_text("abc   def", size=3, overlap=0)
    assert [c.text for c in chunks] == ["abc", "def"]
    assert [c.index for c in chunks] == [0, 1]
