"""Tests for ``/healthz`` and ``/readyz``."""

from __future__ import annotations

from fastapi.testclient import TestClient
from osmpid_core import FakeOsmClient
from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement
from osmpid_service.app import create_app
from osmpid_service.config import Settings


class _BrokenOsmClient:
    """An :class:`OsmClient` whose ``get_element_and_children`` always raises.

    Used to drive the /readyz degraded branch deterministically.
    """

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        raise ConnectionError("simulated upstream unreachable")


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
    assert body["detail"] == "OSM upstream unreachable"
