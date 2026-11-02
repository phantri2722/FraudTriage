from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service: str = "ingestion"
    case_url: str = "http://case-service:8000"
    database_url: str = "postgresql+psycopg://fraudtriage:local@localhost:5432/fraudtriage"
    rabbitmq_url: SecretStr = SecretStr("amqp://fraud:local@localhost:5672/%2F")
    model_path: str = "artifacts/model.joblib"
    ingest_api_key: SecretStr = SecretStr("")
    analyst_api_key: SecretStr = SecretStr("")
    lead_api_key: SecretStr = SecretStr("")
    internal_api_key: SecretStr = SecretStr("")
    session_hours: int = 8
    session_cookie_secure: bool = False
    public_origin: str | None = None
    openai_api_key: SecretStr = SecretStr("")
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 768
    playbook_version: str = "demo-v1"
    max_backlog: int = 10000
    max_ingest_per_second: int = 250
    max_attempts: int = 4
    llm_timeout: float = 25


@lru_cache
def settings() -> Settings:
    return Settings()
