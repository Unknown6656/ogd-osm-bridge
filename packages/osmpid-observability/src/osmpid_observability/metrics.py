"""Prometheus metric definitions and ``/metrics`` endpoint.

All metrics share the ``osmpid_`` prefix so they group cleanly in
Grafana. Histogram buckets follow the prometheus defaults plus a few
sub-second points relevant for an HTTP gateway in front of Overpass.

Metrics are defined at import time against the default registry. Tests
that need isolation can clear the registry or use a private
:class:`~prometheus_client.CollectorRegistry` — see ``tests/test_metrics.py``.
"""

from __future__ import annotations

from fastapi import APIRouter, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

# Bucket choice: < 1s dominated by network latency to Overpass; > 1s
# tail captures slow upstream queries which are the primary SLO risk.
_HTTP_BUCKETS: tuple[float, ...] = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    0.75,
    1.0,
    2.5,
    5.0,
    10.0,
)


requests_total: Counter = Counter(
    "osmpid_requests_total",
    "Total HTTP requests processed, labelled by route template and status.",
    labelnames=("route", "status"),
)

request_duration: Histogram = Histogram(
    "osmpid_request_duration_seconds",
    "End-to-end HTTP request duration in seconds.",
    labelnames=("route",),
    buckets=_HTTP_BUCKETS,
)

validate_result: Counter = Counter(
    "osmpid_validate_result_total",
    "Outcomes of /validate calls (unchanged, changed, deleted, unknown, malformed).",
    labelnames=("status",),
)

osm_requests: Counter = Counter(
    "osmpid_osm_requests_total",
    "Outgoing OSM/Overpass requests, labelled by backend and outcome.",
    labelnames=("backend", "outcome"),
)

osm_duration: Histogram = Histogram(
    "osmpid_osm_request_duration_seconds",
    "Duration of outbound OSM/Overpass calls, in seconds.",
    labelnames=("backend",),
    buckets=_HTTP_BUCKETS,
)

cache_hit_ratio: Gauge = Gauge(
    "osmpid_cache_hit_ratio",
    "Rolling cache hit ratio for the OSM lookup cache (0.0 - 1.0).",
)


def metrics_router() -> APIRouter:
    """Return a FastAPI router exposing ``GET /metrics``.

    The endpoint renders the default Prometheus text exposition format
    on the global registry. Mount once per application; mounting twice
    raises an error from FastAPI's router as the path collides.
    """
    router = APIRouter()

    @router.get("/metrics", include_in_schema=False)
    def _metrics() -> Response:
        payload = generate_latest()
        return Response(content=payload, media_type=CONTENT_TYPE_LATEST)

    return router


__all__ = [
    "cache_hit_ratio",
    "metrics_router",
    "osm_duration",
    "osm_requests",
    "request_duration",
    "requests_total",
    "validate_result",
]
