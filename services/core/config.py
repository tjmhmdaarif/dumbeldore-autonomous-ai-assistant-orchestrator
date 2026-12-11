"""Configuration for the Dumbeldore core service (Day 3).

Environment variables are prefixed with ``CORE_``. The default configuration is
local-only and contains no secrets. Add secret fields later through the OS/Hermes
secret store, never through the repository.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="CORE_",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "dumbeldore-core"
    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    version: str = "0.3.0"
    docs_enabled: bool = True


def get_settings() -> Settings:
    """Return a fresh settings instance.

    No cache: tests and short-lived processes should be able to pick up changed
    environment variables without restarting the interpreter.
    """
    return Settings()
