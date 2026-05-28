"""Observability primitives for OSMPID services.

This package bundles the cross-cutting concerns every service needs:

* structured JSON logging with request-id correlation (``structlog``)
* Prometheus metric definitions and the ``/metrics`` endpoint
* OpenTelemetry tracing wiring with OTLP / console exporters
* FastAPI middlewares + a one-line ``instrument(app)`` helper

The public surface is intentionally small. Services should normally only
import :func:`instrument` and rely on the defaults; everything else is
exposed for testing and advanced configuration.
"""

from __future__ import annotations

from .fastapi import instrument
from .logging import configure_logging, get_logger
from .metrics import (
    cache_hit_ratio,
    metrics_router,
    osm_duration,
    osm_requests,
    request_duration,
    requests_total,
    validate_result,
)
from .middleware import REQUEST_ID_HEADER, RequestIDMiddleware, TimingMiddleware
from .tracing import configure_tracing

__all__ = [
    "REQUEST_ID_HEADER",
    "RequestIDMiddleware",
    "TimingMiddleware",
    "cache_hit_ratio",
    "configure_logging",
    "configure_tracing",
    "get_logger",
    "instrument",
    "metrics_router",
    "osm_duration",
    "osm_requests",
    "request_duration",
    "requests_total",
    "validate_result",
]

__version__ = "0.1.0"
