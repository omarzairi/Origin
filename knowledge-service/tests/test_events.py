import uuid

from app.events.schema import TOPIC, EventType, build_event


def test_topic_name():
    assert TOPIC == "file.ingestion.events"


def test_build_event_matches_contract_envelope():
    evt = build_event(EventType.UPLOADED, "default", {"file_id": "f1", "kind": "pdf"})
    assert evt["event_type"] == "file.uploaded"
    assert evt["org_id"] == "default"
    assert evt["data"] == {"file_id": "f1", "kind": "pdf"}
    # envelope
    assert uuid.UUID(evt["event_id"]).version == 4
    assert evt["occurred_at"].endswith("Z")


def test_event_types():
    assert EventType.UPLOADED == "file.uploaded"
    assert EventType.PARSED == "file.parsed"
    assert EventType.INDEXED == "file.indexed"
    assert EventType.FAILED == "file.failed"


def test_kafka_producer_emits_to_topic(monkeypatch):
    from app.events.schema import TOPIC

    sent = {}

    class FakeKafkaProducer:
        def __init__(self, **kwargs):
            pass

        def send(self, topic, value):
            sent["topic"] = topic
            sent["value"] = value

        def flush(self):
            sent["flushed"] = True

    # Patch before importing producer_mod which imports KafkaProducer
    import sys
    fake_kafka = type(sys)("kafka")
    fake_kafka.KafkaProducer = FakeKafkaProducer
    monkeypatch.setitem(sys.modules, "kafka", fake_kafka)

    import app.events.producer as producer_mod
    prod = producer_mod.KafkaEventProducer("dummy:9092")
    prod.emit("file.uploaded", "default", {"file_id": "f1", "kind": "pdf"})

    assert sent["topic"] == TOPIC
    assert sent["value"]["event_type"] == "file.uploaded"
    assert sent["value"]["data"] == {"file_id": "f1", "kind": "pdf"}
    assert sent["flushed"] is True
