import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_retriever
from app.main import app
from app.retrieval.retriever import Match


class FakeRetriever:
    def __init__(self):
        self.calls = []

    def search(self, org_id, collection, query, top_k=5):
        self.calls.append((org_id, collection, query, top_k))
        if collection == "empty":
            return []
        return [Match(id="p1", score=0.7, text="hit", metadata={"file_id": "f1", "text": "hit"})]


retriever = FakeRetriever()
app.dependency_overrides[get_retriever] = lambda: retriever
client = TestClient(app)


def test_search_returns_matches():
    resp = client.get("/api/v1/search", params={"query": "hello", "org_id": "default"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["matches"][0]["id"] == "p1"
    assert body["matches"][0]["text"] == "hit"
    assert body["matches"][0]["score"] == pytest.approx(0.7)
    assert retriever.calls[-1] == ("default", "documents", "hello", 5)


def test_search_empty_collection_returns_empty_list():
    resp = client.get("/api/v1/search", params={"query": "x", "collection": "empty"})
    assert resp.status_code == 200
    assert resp.json() == {"matches": []}


def test_search_requires_query():
    assert client.get("/api/v1/search").status_code == 422


def test_search_rejects_out_of_range_top_k():
    assert client.get("/api/v1/search", params={"query": "x", "top_k": 999}).status_code == 422


def test_search_rejects_empty_org_id():
    assert client.get("/api/v1/search", params={"query": "x", "org_id": ""}).status_code == 422
