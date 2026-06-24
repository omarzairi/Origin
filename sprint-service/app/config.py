from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """sprint-service configuration, read from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "sprint-service"
    port: int = 8001

    database_url: str = "postgresql+asyncpg://origin:origin@postgres:5432/origin"
    kafka_bootstrap_servers: str = "localhost:9092"

    jira_client_id: str = ""
    jira_client_secret: str = ""
    jira_redirect_uri: str = "http://localhost:8001/api/v1/jira/callback"


settings = Settings()
