from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Edtronaut Live Code Execution API"
    env: str = "dev"
    database_url: str = "sqlite:///./data/app.db"

    redis_url: str = "redis://redis:6379/0"
    queue_name: str = "code-execution"
    rq_async: bool = True

    default_language: str = "python"
    supported_languages: list[str] = Field(default_factory=lambda: ["python"])

    execution_timeout_seconds: int = 3
    execution_memory_mb: int = 128
    run_rate_limit_per_minute: int = 10
    job_max_retries: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()
