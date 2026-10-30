from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service: str = "ingestion"
    database_url: str = "postgresql+psycopg://ingestion:local@localhost:5432/ingestion"
    rabbitmq_url: SecretStr = SecretStr("amqp://fraud:local@localhost:5672/%2F")
    model_path: str = "artifacts/model.joblib"
    ingest_api_key: SecretStr = SecretStr("")
    analyst_api_key: SecretStr = SecretStr("")
    lead_api_key: SecretStr = SecretStr("")
    internal_api_key: SecretStr = SecretStr("")
    scoring_url: str = "http://scoring-api:8000"
    case_url: str = "http://case-api:8000"
    session_hours: int = 8
    session_cookie_secure: bool = False
    gemini_api_key: SecretStr = SecretStr("")
    llm_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768
    playbook_version: str = "demo-v1"
    max_backlog: int = 10000
    max_ingest_per_second: int = 250
    max_attempts: int = 4
    llm_timeout: float = 25


@lru_cache
def settings():
    return Settings()
