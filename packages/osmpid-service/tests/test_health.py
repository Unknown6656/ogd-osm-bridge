"""Tests for ``/healthz`` and ``/readyz``."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from tests.conftest import _StubOsmClient


def test_healthz_always_ok(client: TestClient) -> None:
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "detail": None}


def test_readyz_ok_when_upstream_reachable(client: TestClient) -> None:
    r = client.get("/readyz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_readyz_degraded_when_upstream_unreachable(client: TestClient) -> None:
    """Swap the stub for one that raises -> /readyz returns 503 degraded."""
    bad = _StubOsmClient(reachable=False)
    client.app.state.osm_client = bad
    r = client.get("/readyz")
    assert r.status_code == 503
    body = r.json()
    assert body["status"] == "degraded"
    assert body["detail"] == "Overpass unreachable"


def test_readyz_handles_timeout(client: TestClient) -> None:
    """Any httpx.HTTPError counts as degraded — not just ConnectError."""

    class _TimeoutClient(_StubOsmClient):
        def head(
            self, url: str, timeout: float | None = None
        ) -> httpx.Response:
            raise httpx.ReadTimeout("simulated timeout")

    client.app.state.osm_client = _TimeoutClient()
    r = client.get("/readyz")
    assert r.status_code == 503


def test_request_id_header_round_trips(client: TestClient) -> None:
    """Caller-supplied X-Request-ID echoes back on the response."""
    r = client.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert r.headers["X-Request-ID"] == "abc-123"


def test_request_id_generated_when_absent(client: TestClient) -> None:
    """If the caller didn't send X-Request-ID, the middleware adds one."""
    r = client.get("/healthz")
    assert "X-Request-ID" in r.headers
    assert len(r.headers["X-Request-ID"]) > 0
