"""Configuration via :mod:`pydantic_settings`.

All knobs are environment-driven with ``OSMPID_`` prefix; defaults are sane
for local dev (port 8000, Overpass mock at ``localhost:1080``).
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service runtime settings."""

    model_config = SettingsConfigDict(
        env_prefix="OSMPID_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "0.0.0.0"  # bind-all is intentional in container.
    port: int = 8000
    log_level: str = "INFO"

    # Upstream OSM data source (Overpass for now; might switch to OSM API).
    overpass_url: str = "http://localhost:1080/api/interpreter"
    overpass_timeout_s: float = 2.0

    # CORS origins permitted for browser clients (UI dev origin by default).
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    """Return a freshly-loaded Settings instance.

    Not cached intentionally: tests need to override env vars between cases.
    Production startup calls this exactly once during ``create_app``.
    """
    return Settings()
