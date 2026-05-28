# osmpid-observability

Reusable observability primitives for the OGD-OSM Bridge services.

The package bundles:

- **Structured logging** — `structlog` with JSON output and request-id
  contextvars.
- **Metrics** — Prometheus metric definitions and a `/metrics` FastAPI
  router.
- **Tracing** — OpenTelemetry SDK wiring with OTLP/gRPC (production)
  or console (dev) exporters.
- **Middlewares** — `RequestIDMiddleware` + `TimingMiddleware` as raw
  ASGI middlewares.
- **One-liner integration** — `instrument(app, ...)` for FastAPI.

## Install

The package lives in this repo's `uv` workspace, so a top-level
`uv sync` is all you need:

```bash
uv sync
```

When consuming it from another package in the workspace (for example
`osmpid-service`), add it as a dependency:

```toml
[project]
dependencies = [
  "osmpid-observability",
]

[tool.uv.sources]
osmpid-observability = { workspace = true }
```

## Quick start

```python
from fastapi import FastAPI
from osmpid_observability import instrument

app = FastAPI()
instrument(app, service_name="osmpid-service", otlp_endpoint="http://otel:4317")
```

That single call:

1. Configures `structlog` for JSON output at `INFO`.
2. Configures the OpenTelemetry tracer-provider with the OTLP exporter.
3. Adds `RequestIDMiddleware` and `TimingMiddleware`.
4. Mounts `/metrics` on the app.
5. Instruments FastAPI and the `httpx` client globally.

Set `otlp_endpoint=None` for local development — spans are then printed
to stdout via `ConsoleSpanExporter`.

### Logging a request-scoped event

```python
from osmpid_observability import get_logger

log = get_logger(__name__)

@app.get("/example")
def example() -> dict[str, str]:
    log.info("hello", route="/example")
    return {"ok": "yes"}
```

`request_id` is bound automatically from the inbound or freshly
generated `X-Request-ID` header.

### Recording a custom metric

```python
from osmpid_observability import validate_result, osm_requests, osm_duration

validate_result.labels(status="unchanged").inc()
osm_requests.labels(backend="overpass", outcome="ok").inc()
osm_duration.labels(backend="overpass").observe(elapsed_seconds)
```

## Metrics catalogue

| Metric | Type | Labels | Meaning |
|---|---|---|---|
| `osmpid_requests_total` | Counter | `route`, `status` | Total HTTP requests handled. |
| `osmpid_request_duration_seconds` | Histogram | `route` | End-to-end HTTP latency. |
| `osmpid_validate_result_total` | Counter | `status` | Outcome of `/validate`. |
| `osmpid_osm_requests_total` | Counter | `backend`, `outcome` | Outbound OSM calls. |
| `osmpid_osm_request_duration_seconds` | Histogram | `backend` | Outbound OSM latency. |
| `osmpid_cache_hit_ratio` | Gauge | — | Rolling hit ratio of the OSM lookup cache. |

See `docs/observability.md` for SLO targets, alert rules, and runbook
stubs.

## Development

All commands run from the **repo root**.

```bash
# Install workspace + dev deps
uv sync

# Lint
uv run --package osmpid-observability ruff check packages/osmpid-observability

# Type-check (strict)
uv run --package osmpid-observability mypy --strict packages/osmpid-observability/src

# Run tests with coverage gate
uv run --package osmpid-observability pytest packages/osmpid-observability \
    --cov=osmpid_observability --cov-fail-under=85
```
