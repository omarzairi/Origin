from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    service_name: str = "sprint-service"
    port: int = 8001

    database_url: str = (
        "postgresql+asyncpg://origin:origin@postgres:5432/origin"
    )

    kafka_bootstrap_servers: str = "kafka:29092"

    jira_client_id: str = ""
    jira_client_secret: str = ""

    jira_redirect_uri: str = (
        "http://localhost:8001/api/v1/jira/callback"
    )

    jira_project_key: str = "DOUAS3"


settings = Settings()