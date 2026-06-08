from __future__ import annotations

from functools import lru_cache
from typing import List, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the weather benchmark backend."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Weather Benchmark API"
    environment: str = "development"
    version: str = "0.1.0"
    database_url: str = "sqlite:///./weather_benchmark.db"
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"])
    auto_create_tables: bool = True
    seed_reference_on_startup: bool = True
    seed_demo_on_empty_db: bool = True
    demo_history_days: int = 21
    enable_scheduler: bool = False
    scheduler_timezone: str = "Europe/Paris"
    use_live_collectors: bool = False

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, list[str]]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
