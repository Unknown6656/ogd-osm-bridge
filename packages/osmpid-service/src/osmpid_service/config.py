"""Configuration via :mod:`pydantic_settings`.

All knobs are environment-driven with ``OSMPID_`` prefix; defaults are sane
for local dev (port 8000, Overpass public endpoint).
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

    # Upstream OSM data source.
    # ``osm_backend`` selects the client implementation:
    #   "overpass" -> :class:`osmpid_core.OverpassClient` (default, batched)
    #   "osm_api"  -> :class:`osmpid_core.OsmApiClient` (one GET per element)
    osm_backend: str = "overpass"

    # ``overpass_endpoint`` is consumed by :class:`osmpid_core.OverpassClient`.
    overpass_endpoint: str = "https://overpass-api.de/api/interpreter"
    overpass_timeout_s: float = 30.0

    # ``osm_api_endpoint`` is consumed by :class:`osmpid_core.OsmApiClient`.
    osm_api_endpoint: str = "https://api.openstreetmap.org/api/0.6/"
    osm_api_timeout_s: float = 30.0

    # Legacy alias used by /readyz to do a cheap upstream socket probe.
    # Defaults to the same host as ``overpass_endpoint``.
    overpass_url: str = "https://overpass-api.de/api/interpreter"

    # Observability — OTLP collector endpoint. ``None`` falls back to the
    # console span exporter (dev default).
    otlp_endpoint: str | None = None

    # CORS origins permitted for browser clients (UI dev origin by default).
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    """Return a freshly-loaded Settings instance.

    Not cached intentionally: tests need to override env vars between cases.
    Production startup calls this exactly once during ``create_app``.
    """
    return Settings()
