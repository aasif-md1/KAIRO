"""Runner agent configuration and environment settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class RunnerSettings(BaseSettings):
    RUNNER_ID: str = "runner_dev_01"
    API_URL: str = "http://localhost:8000"
    API_TOKEN: str = "kairo_runner_dev_token"
    STARTUP_TIMEOUT_SECONDS: float = 120.0
    LEASE_TIMEOUT_SECONDS: float = 120.0
    SCRATCH_DIR: str = "scratch/runner"
    ENABLE_GVISOR: bool = False
    SANDBOX_MODE: str = "auto"  # "auto" (Docker if available, else dev), "docker", or "dev"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


runner_settings = RunnerSettings()
