"""Centralized, environment-based application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings, validated at startup."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Google Gemini API key (free tier via Google AI Studio).
    google_api_key: str = ""

    # Model for all agents — gemini-2.0-flash has 1,500 free req/day.
    model_name: str = "gemini-2.0-flash"
    market_model_name: str = "gemini-2.0-flash"

    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()