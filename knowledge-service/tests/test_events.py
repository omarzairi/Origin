from app.events.schema import TOPIC, EventType, build_event


def test_topic_name():
    assert TOPIC == "file.ingestion.events"


def test_build_event_matches_contract_envelope():
    evt = build_event(EventType.UPLOADED, "default", {"file_id": "f1", "kind": "pdf"})
    assert evt["event_type"] == "file.uploaded"
    assert evt["org_id"] == "default"
    assert evt["data"] == {"file_id": "f1", "kind": "pdf"}
    # envelope
    assert "event_id" in evt and len(evt["event_id"]) >= 32
    assert evt["occurred_at"].endswith("Z")


def test_event_types():
    assert EventType.UPLOADED == "file.uploaded"
    assert EventType.PARSED == "file.parsed"
    assert EventType.INDEXED == "file.indexed"
    assert EventType.FAILED == "file.failed"
