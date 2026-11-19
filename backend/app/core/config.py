from functools import lru_cache
from math import isfinite
from typing import Literal

from pydantic import Field, SecretStr, model_validator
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
    gemini_api_key: SecretStr = SecretStr("")
    deepseek_api_key: SecretStr = SecretStr("")
    google_cloud_project: str = "fraudtriage"
    google_cloud_location: str = "global"
    vertex_auth_mode: Literal["adc", "gcloud"] = "adc"
    vertex_gcloud_account: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-2"
    ragas_judge_model: str = "deepseek-flash"
    rag_rerank: bool = True
    rag_bm25_k1: float = Field(default=1.2, gt=0, allow_inf_nan=False)
    rag_bm25_b: float = Field(default=.75, ge=0, le=1, allow_inf_nan=False)
    rag_bm25_weight: float = Field(default=.2, ge=0, allow_inf_nan=False)
    rag_vector_weight: float = Field(default=.8, ge=0, allow_inf_nan=False)
    embedding_dimensions: int = 768
    playbook_version: str = "demo-v3"
    max_backlog: int = 10000
    max_ingest_per_second: int = 250
    max_attempts: int = 4
    llm_timeout: float = 90
    monitoring_low_sample_rate: float = Field(default=.01, ge=0, le=1, allow_inf_nan=False)
    monitoring_interval_seconds: int = Field(default=300, ge=30)
    monitoring_token_prices: dict[str, tuple[float, float]] = Field(default_factory=dict)
    monitoring_price_version: str = "unconfigured"

    @model_validator(mode="after")
    def check_retrieval_weights(self):
        if self.rag_bm25_weight + self.rag_vector_weight <= 0:
            raise ValueError("At least one retrieval weight must be positive")
        if any(not isfinite(price) or price < 0 for prices in self.monitoring_token_prices.values()
               for price in prices):
            raise ValueError("Monitoring token prices must be finite and nonnegative")
        return self


@lru_cache
def settings() -> Settings:
    return Settings()
