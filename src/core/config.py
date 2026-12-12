"""Application configuration powered by Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized, strongly-typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "job-hunter-agent"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    log_level: str = "INFO"
    allowed_origins_raw: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        alias="ALLOWED_ORIGINS",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://jobhunter:jobhunter@localhost:5432/jobhunter",
        alias="DATABASE_URL",
    )

    # Google Gemini LLM (Job Hunter Agent)
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    gemini_embedding_model: str = Field(
        default="models/gemini-embedding-001",
        alias="GEMINI_EMBEDDING_MODEL",
    )
    # Google Gemini LLM (Dedicated Resume Agent - isolated RPM quota when set)
    resume_gemini_api_key: str = Field(default="", alias="RESUME_GEMINI_API_KEY")
    resume_gemini_model: str = Field(default="gemini-2.5-flash", alias="RESUME_GEMINI_MODEL")
    embedding_dimension: int = Field(default=768, ge=1, alias="EMBEDDING_DIMENSION")
    llm_max_concurrency: int = Field(default=2, ge=1, le=20, alias="LLM_MAX_CONCURRENCY")
    llm_max_retries: int = Field(default=5, ge=1, le=10, alias="LLM_MAX_RETRIES")
    llm_retry_min_seconds: float = Field(default=2.0, ge=0.1, alias="LLM_RETRY_MIN_SECONDS")
    llm_retry_max_seconds: float = Field(default=30.0, ge=1.0, alias="LLM_RETRY_MAX_SECONDS")
    llm_temperature: float = Field(default=0.0, ge=0.0, le=2.0, alias="LLM_TEMPERATURE")

    # Job Search
    search_provider: Literal["tavily", "serpapi", "mock"] = Field(
        default="tavily",
        alias="SEARCH_PROVIDER",
    )
    tavily_api_key: str = Field(default="", alias="TAVILY_API_KEY")
    serpapi_api_key: str = Field(default="", alias="SERPAPI_API_KEY")
    default_search_queries_raw: str = Field(
        default=(
            "vaga ai engineer junior remoto,vaga engenheiro de ia llm rag langgraph junior remoto"
        ),
        alias="DEFAULT_SEARCH_QUERIES",
    )

    # Rule Gatekeeper
    disallowed_seniorities_raw: str = Field(
        default="pleno,senior",
        alias="DISALLOWED_SENIORITIES",
    )
    allowed_onsite_regions_raw: str = Field(
        default="manaus,am,amazonas",
        alias="ALLOWED_ONSITE_REGIONS",
    )
    max_job_age_days: int = Field(default=60, ge=1, le=365, alias="MAX_JOB_AGE_DAYS")
    min_notify_score: int = Field(default=75, ge=0, le=100, alias="MIN_NOTIFY_SCORE")

    # Profile RAG
    profile_docs_dir: str = Field(default="data/profile_docs", alias="PROFILE_DOCS_DIR")

    # Notifier
    notifier_backend: Literal["log", "webhook", "telegram"] = Field(
        default="log",
        alias="NOTIFIER_BACKEND",
    )
    notification_webhook_url: str = Field(default="", alias="NOTIFICATION_WEBHOOK_URL")
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", alias="TELEGRAM_CHAT_ID")

    # Observability
    observability_provider: Literal["none", "langsmith", "phoenix"] = Field(
        default="none",
        alias="OBSERVABILITY_PROVIDER",
    )
    langchain_tracing_v2: bool = Field(default=False, alias="LANGCHAIN_TRACING_V2")
    langchain_api_key: str = Field(default="", alias="LANGCHAIN_API_KEY")
    langchain_project: str = Field(default="job-hunter-agent", alias="LANGCHAIN_PROJECT")
    phoenix_collector_endpoint: str = Field(
        default="http://localhost:6006/v1/traces",
        alias="PHOENIX_COLLECTOR_ENDPOINT",
    )

    @property
    def effective_resume_api_key(self) -> str:
        """Return dedicated Resume Agent API key, falling back to GEMINI_API_KEY."""
        return self.resume_gemini_api_key.strip() or self.gemini_api_key.strip()

    @property
    def allowed_origins(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [item.strip() for item in self.allowed_origins_raw.split(",") if item.strip()]

    @property
    def default_search_queries(self) -> list[str]:
        """Parse comma-separated default job search queries."""
        return [item.strip() for item in self.default_search_queries_raw.split(",") if item.strip()]

    @property
    def disallowed_seniorities(self) -> set[str]:
        """Parse comma-separated disallowed seniorities."""
        return {
            item.strip().lower()
            for item in self.disallowed_seniorities_raw.split(",")
            if item.strip()
        }

    @property
    def allowed_onsite_regions(self) -> set[str]:
        """Parse comma-separated allowed onsite regions."""
        return {
            item.strip().lower()
            for item in self.allowed_onsite_regions_raw.split(",")
            if item.strip()
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
