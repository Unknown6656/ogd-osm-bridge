"""Prometheus metrics tests."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from osmpid_observability import (
    cache_hit_ratio,
    metrics_router,
    osm_duration,
    osm_requests,
    request_duration,
    requests_total,
    validate_result,
)
from prometheus_client import CONTENT_TYPE_LATEST


def test_requests_total_increments() -> None:
    requests_total.labels(route="/validate", status="200").inc()
    requests_total.labels(route="/validate", status="200").inc()
    sample = requests_total.labels(route="/validate", status="200")
    assert sample._value.get() == 2.0  # type: ignore[attr-defined]


def test_validate_result_counter_records_status() -> None:
    validate_result.labels(status="unchanged").inc()
    validate_result.labels(status="changed").inc(3)
    assert validate_result.labels(status="unchanged")._value.get() == 1.0  # type: ignore[attr-defined]
    assert validate_result.labels(status="changed")._value.get() == 3.0  # type: ignore[attr-defined]


def test_osm_requests_and_duration() -> None:
    osm_requests.labels(backend="overpass", outcome="ok").inc()
    osm_duration.labels(backend="overpass").observe(0.123)
    assert osm_requests.labels(backend="overpass", outcome="ok")._value.get() == 1.0  # type: ignore[attr-defined]
    hist = osm_duration.labels(backend="overpass")
    # Histogram exposes _sum/_count via its child class.
    assert hist._sum.get() > 0.0  # type: ignore[attr-defined]


def test_cache_hit_ratio_gauge() -> None:
    cache_hit_ratio.set(0.42)
    assert cache_hit_ratio._value.get() == 0.42  # type: ignore[attr-defined]


def test_request_duration_observes() -> None:
    request_duration.labels(route="/x").observe(0.5)
    hist = request_duration.labels(route="/x")
    assert hist._sum.get() == 0.5  # type: ignore[attr-defined]


def test_metrics_endpoint_returns_prometheus_text() -> None:
    app = FastAPI()
    app.include_router(metrics_router())
    requests_total.labels(route="/validate", status="200").inc()

    client = TestClient(app)
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(CONTENT_TYPE_LATEST.split(";")[0])
    body = response.text
    assert "osmpid_requests_total" in body
    assert 'route="/validate"' in body
    assert "osmpid_validate_result_total" in body
    assert "osmpid_cache_hit_ratio" in body
