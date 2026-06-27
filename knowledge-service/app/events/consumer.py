import json
from collections.abc import Callable

from app.events.schema import TOPIC


def consume(
    handler: Callable[[dict], None],
    *,
    bootstrap_servers: str,
    group_id: str,
) -> None:  # pragma: no cover - exercised by the worker, not unit tests
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        TOPIC,
        bootstrap_servers=bootstrap_servers,
        group_id=group_id,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )
    for message in consumer:
        handler(message.value)
