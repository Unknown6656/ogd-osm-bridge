"""Middleware integration tests."""

from __future__ import annotations

import re

from fastapi import FastAPI
from fastapi.testclient import TestClient
from osmpid_observability import (
    REQUEST_ID_HEADER,
    RequestIDMiddleware,
    TimingMiddleware,
    metrics_router,
    requests_total,
)

_UUID_HEX_RE = re.compile(r"^[0-9a-f]{32}$")


def _make_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.include_router(metrics_router())

    @app.get("/echo")
    def echo() -> dict[str, str]:
        return {"ok": "yes"}

    @app.get("/boom")
    def boom() -> dict[str, str]:
        raise RuntimeError("nope")

    return app


def test_request_id_generated_when_missing() -> None:
    client = TestClient(_make_app())
    response = client.get("/echo")
    assert response.status_code == 200
    request_id = response.headers.get(REQUEST_ID_HEADER)
    assert request_id is not None
    assert _UUID_HEX_RE.match(request_id)


def test_request_id_echoed_when_supplied() -> None:
    client = TestClient(_make_app())
    response = client.get("/echo", headers={REQUEST_ID_HEADER: "client-supplied-id"})
    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER] == "client-supplied-id"


def test_timing_middleware_increments_counter() -> None:
    client = TestClient(_make_app())
    before = _counter_value("/echo", "200")
    client.get("/echo")
    client.get("/echo")
    after = _counter_value("/echo", "200")
    assert after - before == 2


def test_timing_middleware_records_error_status() -> None:
    client = TestClient(_make_app(), raise_server_exceptions=False)
    client.get("/boom")
    assert _counter_value("/boom", "500") >= 1


def test_request_id_does_not_leak_between_requests() -> None:
    client = TestClient(_make_app())
    r1 = client.get("/echo", headers={REQUEST_ID_HEADER: "first"})
    r2 = client.get("/echo")
    assert r1.headers[REQUEST_ID_HEADER] == "first"
    assert r2.headers[REQUEST_ID_HEADER] != "first"


def _counter_value(route: str, status: str) -> float:
    return float(requests_total.labels(route=route, status=status)._value.get())  # type: ignore[attr-defined]
