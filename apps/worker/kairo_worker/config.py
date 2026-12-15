"""Worker configuration and environment settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DATABASE_URL: str = "sqlite+aiosqlite:///./kairo_dev.db"
    POLL_INTERVAL_SECONDS: float = 1.0
    CONCURRENCY: int = 4
    UPLOAD_DIR: str = "uploads"
    AI_REVIEW_ENABLED: bool = False
    MODEL_PROVIDER: str = "mock"
    MODEL_API_KEY: str = ""
    MODEL_BASE_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


worker_settings = WorkerSettings()
