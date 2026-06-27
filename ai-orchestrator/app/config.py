from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """ai-orchestrator configuration, read from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "ai-orchestrator"
    port: int = 8003
    # Browser clients allowed to call this API (comma-separated origins)
    cors_origins: str = "http://localhost:3000"

    # ---- LLM (multi-provider) ----
    # anthropic (default) | groq | openrouter | ollama | huggingface
    llm_provider: str = "anthropic"
    llm_model: str = "claude-opus-4-8"

    anthropic_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""
    huggingface_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # ---- Backing stores ----
    redis_url: str = "redis://localhost:6379/0"
    mongo_url: str = "mongodb://origin:origin@localhost:27017"
    kafka_bootstrap_servers: str = "localhost:9092"

    # ---- Cross-service ----
    knowledge_service_url: str = "http://localhost:8002"

    # ---- Transcription (multi-provider; local default needs no key) ----
    # faster-whisper (default, local CPU) | future: groq | openai
    transcriber_provider: str = "faster-whisper"
    whisper_model: str = "base"


settings = Settings()
