"""Shared pytest fixtures for the osmpid-service test suite."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from osmpid_service.app import create_app
from osmpid_service.config import Settings


class _StubOsmClient:
    """A minimal stand-in for httpx.Client that records calls.

    Used by /readyz tests so we don't actually open sockets.
    """

    def __init__(self, *, reachable: bool = True) -> None:
        self.reachable = reachable
        self.calls: list[str] = []

    def head(self, url: str, timeout: float | None = None) -> httpx.Response:
        self.calls.append(url)
        if not self.reachable:
            raise httpx.ConnectError("simulated upstream unreachable")
        req = httpx.Request("HEAD", url)
        return httpx.Response(200, request=req)

    def close(self) -> None:
        pass


@pytest.fixture
def settings() -> Settings:
    """A deterministic settings instance for tests."""
    return Settings(
        host="127.0.0.1",
        port=8000,
        log_level="WARNING",
        overpass_url="http://upstream.invalid/api/interpreter",
        overpass_timeout_s=0.1,
        cors_origins=["http://localhost:5173"],
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """A fresh FastAPI app per test (the lifespan opens its own httpx client)."""
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """TestClient that runs the app's lifespan automatically.

    Replaces the real httpx client in ``app.state`` with a stub so /readyz
    never tries to open a real socket. Individual tests can swap the stub.
    """
    import contextlib

    with TestClient(app) as c:
        # Replace the live client with the stub for hermetic tests.
        with contextlib.suppress(Exception):
            c.app.state.osm_client.close()
        c.app.state.osm_client = _StubOsmClient(reachable=True)
        yield c


@pytest.fixture
def stub_osm_client(client: TestClient) -> _StubOsmClient:
    """Return the stub installed by the ``client`` fixture for assertions."""
    stub = client.app.state.osm_client
    assert isinstance(stub, _StubOsmClient)
    return stub


@pytest.fixture
def contracts_openapi_path() -> Path:
    """Locate ``contracts/openapi.yaml`` by walking up from this file."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "contracts" / "openapi.yaml"
        if candidate.exists():
            return candidate
    raise FileNotFoundError("contracts/openapi.yaml not found")
