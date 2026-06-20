import logging

from app.chunking import chunk_text
from app.config import settings
from app.embeddings.base import EmbeddingProvider
from app.events.producer import Producer
from app.events.schema import EventType
from app.extraction import extract_text
from app.repositories.documents import DocumentsRepo
from app.storage.base import Storage
from app.vectorstore.qdrant_store import QdrantStore, collection_for_org

logger = logging.getLogger("knowledge.worker")


class IngestionPipeline:
    """Consume file.uploaded events: extract -> chunk -> embed -> index."""

    def __init__(
        self,
        *,
        storage: Storage,
        repo: DocumentsRepo,
        embedder: EmbeddingProvider,
        vectorstore: QdrantStore,
        producer: Producer,
        chunk_size: int,
        chunk_overlap: int,
    ):
        self._storage = storage
        self._repo = repo
        self._embedder = embedder
        self._vectorstore = vectorstore
        self._producer = producer
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

    def handle(self, event: dict) -> None:
        if event.get("event_type") != EventType.UPLOADED:
            return
        org_id = event.get("org_id", "default")
        file_id = event["data"]["file_id"]
        kind = event["data"].get("kind", "unknown")
        try:
            self._index(org_id, file_id)
        except Exception as exc:  # noqa: BLE001 - boundary: any failure -> failed status
            logger.exception("indexing failed for %s", file_id)
            self._repo.set_status(file_id, "failed", error=str(exc))
            self._producer.emit(EventType.FAILED, org_id, {"file_id": file_id, "kind": kind})

    def _index(self, org_id: str, file_id: str) -> None:
        record = self._repo.get(file_id)
        if record is None:
            raise ValueError(f"no document record for {file_id}")

        self._repo.set_status(file_id, "processing")
        kind = record["kind"]
        data = self._storage.get(record["storage_key"])
        text = extract_text(data, kind)
        self._producer.emit(EventType.PARSED, org_id, {"file_id": file_id, "kind": kind})

        chunks = chunk_text(text, size=self._chunk_size, overlap=self._chunk_overlap)
        vectors = self._embedder.embed([c.text for c in chunks]) if chunks else []

        collection = collection_for_org(org_id)
        self._vectorstore.ensure_collection(collection)
        if chunks:
            self._vectorstore.upsert_chunks(
                collection, file_id=file_id, org_id=org_id, chunks=chunks, vectors=vectors
            )

        self._repo.set_status(file_id, "indexed", chunk_count=len(chunks))
        self._producer.emit(
            EventType.INDEXED,
            org_id,
            {
                "file_id": file_id,
                "kind": kind,
                "collection": collection,
                "chunk_count": len(chunks),
            },
        )


def main() -> None:  # pragma: no cover - process entrypoint
    from app.dependencies import get_repo, get_storage
    from app.embeddings.factory import build_embedding_provider
    from app.events.consumer import consume
    from app.events.producer import KafkaEventProducer
    from app.vectorstore.qdrant_store import build_qdrant_store

    logging.basicConfig(level=logging.INFO)
    embedder = build_embedding_provider()
    pipeline = IngestionPipeline(
        storage=get_storage(),
        repo=get_repo(),
        embedder=embedder,
        vectorstore=build_qdrant_store(embedder),
        producer=KafkaEventProducer(settings.kafka_bootstrap_servers),
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    consume(
        pipeline.handle,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id="knowledge-indexer",
    )


if __name__ == "__main__":  # pragma: no cover
    main()
