"""Tests for ``/healthz`` and ``/readyz``."""

from __future__ import annotations

from fastapi.testclient import TestClient
from osmpid_core import FakeOsmClient
from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement
from osmpid_service.app import create_app
from osmpid_service.config import Settings


class _BrokenOsmClient:
    """An :class:`OsmClient` whose ``get_element`` always raises.

    Used to drive the /readyz degraded branch deterministically.
    """

    def get_element(
        self, element_type: ElementType, element_id: int
    ) -> OsmElement | None:
        raise ConnectionError("simulated upstream unreachable")

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        return []


def test_healthz_always_ok(client: TestClient) -> None:
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_readyz_ok_when_upstream_reachable(client: TestClient) -> None:
    r = client.get("/readyz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_readyz_degraded_when_upstream_unreachable(
    settings: Settings, fake_osm_client: FakeOsmClient
) -> None:
    """Inject a broken OsmClient -> /readyz returns 503 degraded."""
    app = create_app(settings)
    app.state.osm_client = _BrokenOsmClient()
    with TestClient(app) as c:
        r = c.get("/readyz")
    assert r.status_code == 503
    body = r.json()
    assert body["status"] == "degraded"
    assert body["detail"] == "Overpass unreachable"


def test_request_id_header_round_trips(client: TestClient) -> None:
    """Caller-supplied X-Request-ID echoes back on the response."""
    r = client.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert r.headers["x-request-id"] == "abc-123"


def test_request_id_generated_when_absent(client: TestClient) -> None:
    """If the caller didn't send X-Request-ID, the middleware adds one."""
    r = client.get("/healthz")
    assert "x-request-id" in r.headers
    assert len(r.headers["x-request-id"]) > 0


def test_metrics_endpoint_available(client: TestClient) -> None:
    """``instrument()`` mounts /metrics — sanity check it scrapes cleanly."""
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "osmpid_requests_total" in r.text
