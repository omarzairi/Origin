from app.config import Settings


def test_settings_have_ingestion_defaults():
    s = Settings(_env_file=None)
    assert s.minio_bucket == "origin-documents"
    assert s.max_upload_bytes == 50 * 1024 * 1024
    assert s.chunk_size > s.chunk_overlap
    assert s.embedding_provider == "fastembed"
    assert s.embedding_model == "BAAI/bge-small-en-v1.5"
