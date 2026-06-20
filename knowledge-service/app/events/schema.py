import uuid
from datetime import UTC, datetime

TOPIC = "file.ingestion.events"


class EventType:
    UPLOADED = "file.uploaded"
    PARSED = "file.parsed"
    INDEXED = "file.indexed"
    FAILED = "file.failed"


def build_event(event_type: str, org_id: str, data: dict) -> dict:
    """Build a file.ingestion.events payload per shared/events/file.ingestion.events.json."""
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "org_id": org_id,
        "occurred_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data": data,
    }
