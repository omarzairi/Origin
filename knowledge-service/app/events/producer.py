import json
from typing import Protocol

from app.events.schema import build_event


class Producer(Protocol):
    def emit(self, event_type: str, org_id: str, data: dict) -> None: ...


class KafkaEventProducer:
    def __init__(self, bootstrap_servers: str):
        from kafka import KafkaProducer

        self._topic = "file.ingestion.events"
        self._producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )

    def emit(self, event_type: str, org_id: str, data: dict) -> None:
        event = build_event(event_type, org_id, data)
        self._producer.send(self._topic, event)
        self._producer.flush()
