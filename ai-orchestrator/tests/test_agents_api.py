from fastapi.testclient import TestClient

from app.agents.document_source import FakeDocumentSource
from app.agents.pm.planner import FakePlanner
from app.agents.pm.schema import Epic, Requirement, Story
from app.dependencies import get_document_source, get_planner
from app.main import app

planner = FakePlanner(
    requirements=[Requirement(id="R1", text="login")],
    epics=[Epic(title="Auth", stories=[Story(title="Login", acceptance_criteria=["ok"])])],
)
doc_source = FakeDocumentSource({"f1": "a prd from a file", "empty": "   "})

app.dependency_overrides[get_planner] = lambda: planner
app.dependency_overrides[get_document_source] = lambda: doc_source
client = TestClient(app)


def test_plan_from_text():
    resp = client.post(
        "/api/v1/agents/pm/plan", json={"org_id": "default", "prd_text": "build login"}
    )
    assert resp.status_code == 200
    proposal = resp.json()["proposal"]
    assert proposal["source"] == "text"
    assert proposal["requirement_count"] == 1
    assert proposal["epics"][0]["stories"][0]["title"] == "Login"


def test_plan_from_file_id():
    resp = client.post("/api/v1/agents/pm/plan", json={"file_id": "f1"})
    assert resp.status_code == 200
    assert resp.json()["proposal"]["source"] == "file:f1"


def test_plan_requires_exactly_one_input():
    assert client.post("/api/v1/agents/pm/plan", json={}).status_code == 422
    assert client.post(
        "/api/v1/agents/pm/plan", json={"prd_text": "x", "file_id": "f1"}
    ).status_code == 422


def test_plan_unknown_file_returns_404():
    assert client.post("/api/v1/agents/pm/plan", json={"file_id": "nope"}).status_code == 404


def test_plan_empty_document_returns_422():
    resp = client.post("/api/v1/agents/pm/plan", json={"file_id": "empty"})
    assert resp.status_code == 422


def test_plan_planner_failure_returns_502():
    class BoomPlanner:
        def extract_requirements(self, prd_text):
            raise RuntimeError("boom")

        def generate_epics(self, requirements):
            return []

    app.dependency_overrides[get_planner] = lambda: BoomPlanner()
    try:
        resp = client.post("/api/v1/agents/pm/plan", json={"prd_text": "build login"})
        assert resp.status_code == 502
    finally:
        app.dependency_overrides[get_planner] = lambda: planner
