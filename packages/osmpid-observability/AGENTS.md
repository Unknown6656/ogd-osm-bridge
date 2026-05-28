# AGENTS.md — `osmpid-observability`

Drop-in observability stack for FastAPI services: structured JSON logging, Prometheus metrics, OpenTelemetry tracing, and request-id correlation. Consumed by `osmpid-service` via a single `instrument(app, ...)` call.

## Public API

```python
from osmpid_observability import (
    instrument,                  # one-call FastAPI integration
    configure_logging,           # standalone structlog setup
    configure_tracing,           # standalone OTel setup
    metrics_router,              # APIRouter exposing /metrics
    RequestIDMiddleware,         # ASGI raw middleware
    TimingMiddleware,            # ASGI raw middleware
)
```

`instrument(app, service_name, otlp_endpoint=None, log_level="INFO")` does the lot:
1. Calls `configure_logging(level=log_level)` — structlog JSON renderer + request-id contextvar.
2. Calls `configure_tracing(service_name, otlp_endpoint)` — OTLP/gRPC `BatchSpanProcessor` if endpoint is set, else console `SimpleSpanProcessor`.
3. Adds `RequestIDMiddleware` (echo or generate `X-Request-ID`) and `TimingMiddleware` (latency histograms + request counter).
4. Mounts `metrics_router()` at `/metrics`.
5. Invokes `FastAPIInstrumentor.instrument_app(app)` and `HTTPXClientInstrumentor().instrument()` so HTTP server and httpx outgoing spans land in OTel automatically.

## Layout

```
src/osmpid_observability/
  __init__.py     Re-exports public API. Bump __all__ when adding names.
  fastapi.py      instrument(app, ...) — the one call services should make.
  logging.py      structlog config. Named-logger factory so logger names survive.
  metrics.py      Prometheus metric definitions + metrics_router().
  middleware.py   RequestIDMiddleware + TimingMiddleware (raw ASGI, not BaseHTTPMiddleware).
  tracing.py      OpenTelemetry SDK setup.

tests/
  conftest.py
  test_logging.py     JSON output + request_id contextvar binding.
  test_metrics.py     Counter/histogram increments + /metrics text format.
  test_middleware.py  X-Request-ID echo + auto-generation.
  test_tracing.py     Span emission.
  test_fastapi.py     instrument(app, ...) end-to-end on a tiny app.
```

## Metrics Exposed

| Metric | Type | Labels | Meaning |
|---|---|---|---|
| `osmpid_requests_total` | Counter | `route`, `status` | HTTP requests handled. |
| `osmpid_request_duration_seconds` | Histogram | `route` | End-to-end request latency. |
| `osmpid_validate_result_total` | Counter | `status` | `/validate` outcomes (unchanged/changed/deleted/unknown). |
| `osmpid_osm_requests_total` | Counter | `backend`, `outcome` | Calls to OSM upstreams. |
| `osmpid_osm_request_duration_seconds` | Histogram | `backend` | OSM upstream latency. |
| `osmpid_cache_hit_ratio` | Gauge | — | Last computed cache hit ratio. |

SLOs and alert templates live in [`docs/observability.md`](../../docs/observability.md). Grafana dashboard starter: [`docs/dashboards/osmpid-service.json`](../../docs/dashboards/osmpid-service.json).

## Conventions

- **One-call integration.** Services should NOT pick-and-choose pieces from this package. If `instrument(app, ...)` doesn't fit a callsite, extend `instrument` rather than letting the service reach into submodules.
- **Middleware is raw ASGI** (not `BaseHTTPMiddleware`) for performance and to avoid the `BaseHTTPMiddleware` body-streaming bug in older Starlette. Don't switch back without checking that bug is fixed in current Starlette.
- **`request_id` lives in structlog's `contextvars`.** Any code that calls `structlog.get_logger().info(...)` inside a request scope automatically gets `request_id` in the output. Don't pass it as a kwarg — that defeats the contextvar binding.
- **Tracing fallback is console exporter, not silent.** If `otlp_endpoint` is unset, you'll see span JSON on stdout. This is intentional — silent observability is the worst failure mode.
- **All instruments are module-level globals.** Prometheus `Counter` / `Histogram` registration is one-shot — multiple `instrument()` calls in the same process will re-import safely because the metric registry de-duplicates by name.
- **OTel BatchSpanProcessor is used for OTLP**, SimpleSpanProcessor for console. Don't flip BatchSpanProcessor on for console — it buffers spans and you'll wonder why nothing prints.

## How to Run

From repo root:

```bash
uv run --package osmpid-observability ruff check packages/osmpid-observability
uv run --package osmpid-observability mypy --strict packages/osmpid-observability/src
uv run --package osmpid-observability pytest packages/osmpid-observability --cov=osmpid_observability --cov-fail-under=85
```

## Common Tasks

| Task | Files | Notes |
|---|---|---|
| Add a new metric | `metrics.py` + tests + bump dashboard JSON | Use stable label sets — high cardinality kills Prometheus. |
| Add a new structlog processor | `logging.py` | Put it before the JSON renderer. |
| Change OTel exporter (e.g., to HTTP) | `tracing.py` | Update `instrument()` docstring + service config. |
| Wire into a new service | Service's `app.py` adds `instrument(app, service_name="<new>")` | That's the only change required service-side. |

## Gotchas

- **`HTTPXClientInstrumentor().instrument()` is process-global.** Call it once. Calling it again in the same process is a no-op but worth knowing.
- **`FastAPIInstrumentor.instrument_app(app)` patches the app instance.** Don't recreate the app after this call without re-instrumenting.
- **Prometheus default registry is process-global.** Tests that spin up multiple apps in the same process must clear the registry or use a fresh `CollectorRegistry` — see `conftest.py`.
- **`X-Request-ID` echo:** trust client-supplied ids only inside an authenticated boundary. For a public service like this one, echoing is fine; if auth is added later, sanitize first.
- **OTel async context propagation** works automatically for FastAPI + httpx because of the auto-instrumentation. Don't manually call `tracer.start_as_current_span` unless you really want a custom span — the auto spans already cover request boundaries.

## Don't

- Don't add a global side effect to `__init__.py`. Setup must happen inside `instrument()` so tests can opt in.
- Don't write to disk (no log files). Logs are stdout JSON; aggregation is the deployment's job.
- Don't introduce a dependency on `osmpid-core` or `osmpid-service`. This package is upstream of both and must stay reusable.
- Don't add an OTel-specific metric here. Prometheus + OTLP traces is the split — don't blur it.
- Don't expose `/metrics` from anything other than `metrics_router()`. One source of truth.
