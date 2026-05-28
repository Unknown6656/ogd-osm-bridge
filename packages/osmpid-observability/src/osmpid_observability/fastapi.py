"""FastAPI one-liner integration: ``instrument(app, ...)``.

The helper wires up everything observability-related so service code
needs exactly one import + one call:

.. code-block:: python

    from fastapi import FastAPI
    from osmpid_observability import instrument

    app = FastAPI()
    instrument(app, service_name="osmpid-service", otlp_endpoint="http://otel:4317")
"""

from __future__ import annotations

from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

from .logging import configure_logging
from .metrics import metrics_router
from .middleware import RequestIDMiddleware, TimingMiddleware
from .tracing import configure_tracing


def instrument(
    app: FastAPI,
    service_name: str,
    otlp_endpoint: str | None = None,
    *,
    log_level: str = "INFO",
    json_logs: bool = True,
) -> None:
    """Attach logging, metrics, tracing, and middlewares to ``app``.

    Args:
        app: The FastAPI application instance to instrument.
        service_name: Logical service identifier — used in OTel resource
            attributes and surfaced on every span.
        otlp_endpoint: OTLP/gRPC collector endpoint. When ``None`` spans
            are written to stdout (development default).
        log_level: Root log level. Defaults to ``INFO``.
        json_logs: When ``True`` emit JSON log lines; ``False`` uses the
            developer console renderer.
    """
    configure_logging(level=log_level, json=json_logs)
    configure_tracing(service_name=service_name, otlp_endpoint=otlp_endpoint)

    # Middleware ordering: outermost runs first on the request path and
    # last on the response path. We want request_id bound before the
    # timing layer logs/records, so add RequestID *after* Timing — ASGI
    # middlewares are LIFO when added via ``add_middleware``.
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RequestIDMiddleware)

    app.include_router(metrics_router())

    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()


__all__ = ["instrument"]
