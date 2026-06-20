from functools import lru_cache

from app.config import settings
from app.db.mongo import get_database
from app.events.producer import KafkaEventProducer, Producer
from app.repositories.documents import DocumentsRepo
from app.storage.base import Storage
from app.storage.minio import build_storage


@lru_cache(maxsize=1)
def get_storage() -> Storage:
    return build_storage()


@lru_cache(maxsize=1)
def get_repo() -> DocumentsRepo:
    return DocumentsRepo(get_database()["documents"])


@lru_cache(maxsize=1)
def get_producer() -> Producer:
    return KafkaEventProducer(settings.kafka_bootstrap_servers)
