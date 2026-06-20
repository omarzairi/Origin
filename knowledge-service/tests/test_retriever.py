from app.embeddings.stub import StubEmbeddingProvider
from app.retrieval.retriever import Match, Retriever


class FakePoint:
    def __init__(self, id, score, payload):
        self.id = id
        self.score = score
        self.payload = payload


class FakeStore:
    def __init__(self, points=None):
        self.points = points or []
        self.added = []

    def search(self, collection, vector, top_k):
        self.last_search = (collection, top_k)
        return self.points

    def add_point(self, collection, point_id, vector, payload):
        self.added.append((collection, point_id, payload))
        return point_id


def test_search_maps_points_to_matches():
    store = FakeStore(
        [FakePoint("p1", 0.8, {"text": "hello", "file_id": "f1"})]
    )
    r = Retriever(StubEmbeddingProvider(dimension=8), store)
    matches = r.search("default", "documents", "hi", top_k=3)
    assert store.last_search == ("org_default_documents", 3)
    assert matches == [
        Match(
            id="p1",
            score=0.8,
            text="hello",
            metadata={"text": "hello", "file_id": "f1"},
        )
    ]


def test_search_handles_missing_text_payload():
    store = FakeStore([FakePoint("p2", 0.5, {"file_id": "f9"})])
    r = Retriever(StubEmbeddingProvider(dimension=8), store)
    matches = r.search("default", "documents", "q", top_k=1)
    assert matches[0].text == ""
    assert matches[0].metadata == {"file_id": "f9"}


def test_add_text_embeds_and_upserts_with_payload():
    store = FakeStore()
    r = Retriever(StubEmbeddingProvider(dimension=8), store)
    pid = r.add_text("acme", "documents", "some text", {"source": "agent"})
    assert isinstance(pid, str) and len(pid) >= 32
    collection, point_id, payload = store.added[0]
    assert collection == "org_acme_documents"
    assert point_id == pid
    assert payload == {"source": "agent", "text": "some text", "org_id": "acme"}


def test_search_handles_none_payload():
    store = FakeStore([FakePoint("p3", 0.3, None)])
    r = Retriever(StubEmbeddingProvider(dimension=8), store)
    matches = r.search("default", "documents", "q", top_k=1)
    assert matches[0].text == ""
    assert matches[0].metadata == {}
