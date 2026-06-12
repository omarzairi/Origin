from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """knowledge-service configuration, read from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "knowledge-service"
    port: int = 8002

    qdrant_url: str = "http://localhost:6333"
    mongo_url: str = "mongodb://origin:origin@localhost:27017"
    kafka_bootstrap_servers: str = "localhost:9092"
    embedding_provider: str = "openai"  # openai | bge-m3


settings = Settings()
