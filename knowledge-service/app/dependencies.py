from functools import lru_cache
from typing import TYPE_CHECKING

from app.config import settings

if TYPE_CHECKING:
    from app.retrieval.retriever import Retriever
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


@lru_cache(maxsize=1)
def get_retriever() -> "Retriever":
    from app.embeddings.factory import build_embedding_provider
    from app.retrieval.retriever import Retriever
    from app.vectorstore.qdrant_store import build_qdrant_store

    embedder = build_embedding_provider()
    return Retriever(embedder, build_qdrant_store(embedder))
