from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """knowledge-service configuration, read from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "knowledge-service"
    port: int = 8002
    # Browser clients allowed to call this API (comma-separated origins)
    cors_origins: str = "http://localhost:3000"

    qdrant_url: str = "http://localhost:6333"
    mongo_url: str = "mongodb://origin:origin@localhost:27017"
    kafka_bootstrap_servers: str = "localhost:9092"

    # File storage (MinIO / S3-compatible)
    minio_endpoint: str = "http://localhost:9000"
    minio_access_key: str = "origin"
    minio_secret_key: str = "origin123"
    minio_bucket: str = "origin-documents"
    minio_secure: bool = False

    # Ingestion
    max_upload_bytes: int = 50 * 1024 * 1024  # 50 MiB
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Embeddings (factory-selected). fastembed runs locally with no API key.
    embedding_provider: str = "fastembed"  # fastembed | openai | stub
    embedding_model: str = "BAAI/bge-small-en-v1.5"

    # MCP server
    mcp_host: str = "0.0.0.0"
    mcp_port: int = 8004


settings = Settings()
