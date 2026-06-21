from fastapi.testclient import TestClient

from app.agents.meeting.analyzer import FakeMeetingAnalyzer
from app.agents.meeting.schema import ActionItem, MeetingExtraction
from app.agents.transcription import FakeTranscriber
from app.dependencies import get_meeting_analyzer, get_transcriber
from app.main import app

analyzer = FakeMeetingAnalyzer(
    MeetingExtraction(
        summary="planning",
        action_items=[ActionItem(task="write tests", owner="omar")],
    )
)
transcriber = FakeTranscriber("transcribed audio text")

app.dependency_overrides[get_meeting_analyzer] = lambda: analyzer
app.dependency_overrides[get_transcriber] = lambda: transcriber
client = TestClient(app)


def test_plan_from_transcript_text():
    resp = client.post(
        "/api/v1/agents/meeting/plan",
        data={"org_id": "default", "transcript": "we planned the sprint"},
    )
    assert resp.status_code == 200
    proposal = resp.json()["proposal"]
    assert proposal["source"] == "transcript"
    assert proposal["summary"] == "planning"
    assert proposal["action_items"][0]["task"] == "write tests"


def test_plan_from_audio_file_calls_transcriber():
    resp = client.post(
        "/api/v1/agents/meeting/plan",
        data={"org_id": "default"},
        files={"file": ("meeting.wav", b"\x00\x01\x02", "audio/wav")},
    )
    assert resp.status_code == 200
    assert resp.json()["proposal"]["source"] == "audio:meeting.wav"
    assert transcriber.calls[-1][1] == "meeting.wav"


def test_plan_requires_exactly_one_input():
    assert client.post("/api/v1/agents/meeting/plan", data={}).status_code == 422
    both = client.post(
        "/api/v1/agents/meeting/plan",
        data={"transcript": "x"},
        files={"file": ("m.wav", b"\x00", "audio/wav")},
    )
    assert both.status_code == 422


def test_plan_empty_transcript_returns_422():
    resp = client.post("/api/v1/agents/meeting/plan", data={"transcript": "   "})
    assert resp.status_code == 422


def test_plan_analyzer_failure_returns_502():
    class BoomAnalyzer:
        def analyze(self, transcript):
            raise RuntimeError("boom")

    app.dependency_overrides[get_meeting_analyzer] = lambda: BoomAnalyzer()
    try:
        resp = client.post(
            "/api/v1/agents/meeting/plan", data={"transcript": "hello"}
        )
        assert resp.status_code == 502
        assert "boom" not in resp.json()["detail"]
    finally:
        app.dependency_overrides[get_meeting_analyzer] = lambda: analyzer


def test_plan_transcription_failure_returns_502():
    class BoomTranscriber:
        def transcribe(self, audio, filename):
            raise RuntimeError("boom")

    app.dependency_overrides[get_transcriber] = lambda: BoomTranscriber()
    try:
        resp = client.post(
            "/api/v1/agents/meeting/plan",
            data={"org_id": "default"},
            files={"file": ("m.wav", b"\x00\x01", "audio/wav")},
        )
        assert resp.status_code == 502
        assert "boom" not in resp.json()["detail"]
    finally:
        app.dependency_overrides[get_transcriber] = lambda: transcriber
