"""Shared pytest fixtures for the osmpid-service test suite."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from osmpid_core import FakeOsmClient
from osmpid_service.app import create_app
from osmpid_service.config import Settings


@pytest.fixture
def fixture_dir() -> Path:
    """Absolute path to the WP-F Overpass-shaped fixture directory.

    Pinned via ``parents[3]`` (this file → tests/ → osmpid-service/ →
    packages/ → repo root) so the resolution doesn't depend on the
    current working directory at pytest invocation time.
    """
    return Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "osm"


@pytest.fixture
def fake_osm_client(fixture_dir: Path) -> FakeOsmClient:
    """A single :class:`FakeOsmClient` populated from every WP-F fixture file."""
    return FakeOsmClient.from_fixture_dir(fixture_dir)


@pytest.fixture
def settings() -> Settings:
    """A deterministic settings instance for tests."""
    return Settings(
        host="127.0.0.1",
        port=8000,
        log_level="WARNING",
        osm_backend="overpass",
        overpass_endpoint="http://upstream.invalid/api/interpreter",
        overpass_url="http://upstream.invalid/api/interpreter",
        overpass_timeout_s=0.1,
        osm_api_endpoint="https://api.openstreetmap.org/api/0.6/",
        osm_api_timeout_s=0.1,
        otlp_endpoint=None,
        cors_origins=["http://localhost:5173"],
    )


@pytest.fixture
def app(settings: Settings, fake_osm_client: FakeOsmClient) -> FastAPI:
    """A fresh FastAPI app per test, pre-wired with the merged fixture client."""
    app = create_app(settings)
    app.state.osm_client = fake_osm_client
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """TestClient that runs the app's lifespan automatically."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_client(
    settings: Settings,
) -> Callable[[FakeOsmClient], Iterator[TestClient]]:
    """Factory that builds a :class:`TestClient` wired to a specific OSM client.

    Used by per-scenario tests that need a client containing only a
    single fixture file rather than the merged baseline.

    Usage:

    .. code-block:: python

        with make_client(FakeOsmClient.from_fixture_file(path)) as c:
            r = c.get("/validate?id=...")
    """

    @contextmanager
    def _factory(osm_client: FakeOsmClient) -> Iterator[TestClient]:
        app = create_app(settings)
        app.state.osm_client = osm_client
        with TestClient(app) as c:
            yield c

    return cast("Callable[[FakeOsmClient], Iterator[TestClient]]", _factory)


@pytest.fixture
def contracts_openapi_path() -> Path:
    """Locate ``contracts/openapi.yaml`` by walking up from this file."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "contracts" / "openapi.yaml"
        if candidate.exists():
            return candidate
    raise FileNotFoundError("contracts/openapi.yaml not found")
