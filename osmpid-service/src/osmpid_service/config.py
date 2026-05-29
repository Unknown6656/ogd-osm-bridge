"""Service runtime settings (env-driven, ``OSMPID_`` prefix)."""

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

    host: str = "0.0.0.0"
    port: int = 4010
    log_level: str = "INFO"

    # ``osm_backend`` selects the OsmClient implementation:
    # "overpass" | "osm_api" | "geoparquet".
    osm_backend: str = "osm_api"

    overpass_endpoint: str = "https://overpass-api.de/api/interpreter"
    overpass_timeout_s: float = 30.0

    osm_api_endpoint: str = "https://api.openstreetmap.org/api/0.6/"
    osm_api_timeout_s: float = 30.0

    # Path to an osm-pbf-parquet dataset (Hive-partitioned directory or single
    # ``.parquet`` file). Required when ``osm_backend == "geoparquet"``.
    geoparquet_path: str | None = None

    # ``None`` falls back to the console span exporter (dev default).
    otlp_endpoint: str | None = None

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


def get_settings() -> Settings:
    """Return a freshly-loaded Settings instance.

    Not cached: tests need to override env vars between cases.
    """
    return Settings()
