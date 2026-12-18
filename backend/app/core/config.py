import os
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: SeaGuide/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SQLITE_PATH = PROJECT_ROOT / "storage" / "seaguide.db"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    app_name: str = "SeaGuide API"
    app_env: str = "development"
    debug: bool = True
    database_url: str = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

    # JWT & Cookie authentication settings (read from env in production)
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    cookie_secure: bool = False
    cors_origins: list[str] = ["http://localhost:5173"]

    # Attendance & Work Management settings
    daily_work_target_hours: float = 8.0
    weekly_work_target_hours: float = 40.0
    working_days: list[str] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    display_timezone: str = "Asia/Kolkata"

    # AI / ML & RAG settings
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-20b"
    groq_timeout_seconds: float = 20.0
    embedding_model: str = "all-MiniLM-L6-v2"
    chroma_persist_directory: str = "./storage/chroma"
    rag_chunk_size: int = 500
    rag_chunk_overlap: int = 100
    rag_top_k: int = 4
    rag_relevance_threshold: float = 0.35

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.app_env.lower() == "production" and not os.getenv("SECRET_KEY"):
            raise ValueError("SECRET_KEY environment variable must be set in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
