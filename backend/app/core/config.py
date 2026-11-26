"""Centralized application configuration.

Every tunable value is read here from environment variables (or a local `.env`).
Other modules import `get_settings()` instead of reading `os.environ` directly.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application -------------------------------------------------------
    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "Answer Evaluation Lab"
    log_level: str = "INFO"
    log_json: bool = True
    api_v1_prefix: str = "/api/v1"
    # Comma-separated list, e.g. "http://localhost:5173,http://127.0.0.1:5173"
    allowed_origins: str = "http://localhost:5173"

    # --- Database ----------------------------------------------------------
    database_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/answer_eval"
    test_database_url: str | None = None
    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)
    db_echo: bool = False

    # --- Redis / Celery ----------------------------------------------------
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str | None = None
    celery_result_backend: str | None = None
    max_worker_concurrency: int = Field(default=2, ge=1)
    task_max_retries: int = Field(default=3, ge=0)
    task_retry_backoff_max_seconds: int = Field(default=300, ge=1)
    task_soft_time_limit_seconds: int = Field(default=300, ge=1)
    task_time_limit_seconds: int = Field(default=360, ge=1)

    # --- Gemini (backend only; never exposed to the frontend) --------------
    gemini_api_key: SecretStr | None = None
    # Model IDs must be verified against Google's docs before Phase 2.
    default_ocr_model: str = "gemini-3.5-flash-lite"
    default_grading_model: str = "gemini-3.8-flash"
    default_rubric_model: str = "gemini-3.8-flash"
    run_live_gemini_tests: bool = False

    # --- Documents / storage -----------------------------------------------
    max_pages_per_demo: int = Field(default=10, ge=1)
    max_upload_size_mb: int = Field(default=25, ge=1)
    storage_backend: Literal["local"] = "local"
    local_storage_path: Path = Path("./storage")

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def _empty_key_is_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def broker_url(self) -> str:
        return self.celery_broker_url or self.redis_url

    @property
    def result_backend(self) -> str:
        return self.celery_result_backend or self.redis_url

    @property
    def sync_database_url(self) -> str:
        """Same database, psycopg driver — used by the (synchronous) Celery worker."""
        return to_sync_url(self.database_url)

    @property
    def gemini_configured(self) -> bool:
        return self.gemini_api_key is not None

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


def to_sync_url(url: str) -> str:
    return url.replace("+asyncpg", "+psycopg", 1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
