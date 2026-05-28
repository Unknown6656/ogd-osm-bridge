"""FastAPI ``instrument`` integration tests."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from osmpid_observability import REQUEST_ID_HEADER, instrument


def test_instrument_attaches_everything() -> None:
    app = FastAPI()

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"pong": "ok"}

    instrument(app, service_name="test-svc", otlp_endpoint=None)

    client = TestClient(app)

    # /metrics is mounted.
    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    assert "osmpid_requests_total" in metrics_resp.text

    # Request-id middleware is in place.
    ping_resp = client.get("/ping")
    assert ping_resp.status_code == 200
    assert REQUEST_ID_HEADER in ping_resp.headers
