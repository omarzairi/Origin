from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """sprint-service configuration, read from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "sprint-service"
    port: int = 8001

    database_url: str = "postgresql://origin:origin@localhost:5432/origin"
    kafka_bootstrap_servers: str = "localhost:9092"


settings = Settings()
