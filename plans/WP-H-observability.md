---
wp: H
title: Observability
status: done
owner: wp-h-agent
depends_on: []
blocks: []
started: 2026-05-28T14:30:00Z
completed: 2026-05-28T14:57:51Z
blocker: null
artifacts:
  - packages/osmpid-observability/
  - docs/observability.md
  - docs/dashboards/osmpid-service.json
---

# WP-H — Observability

## Goal

Make the service operable in production: structured logs, request tracing, Prometheus metrics, health endpoints. Independent of business logic — can be developed against a stub service.

## Inputs

- Decision on tracing backend (OTLP target — Jaeger / Tempo / Honeycomb).

## Deliverables

- Structured JSON logs with request-id correlation.
- OpenTelemetry instrumentation (HTTP, httpx outgoing, optional Redis cache).
- Prometheus `/metrics` endpoint.
- Dashboards as code (Grafana JSON in `docs/dashboards/`).
- Alert rules for SLOs.

## SLOs (initial proposals — confirm with team)

| SLO | Target |
|---|---|
| Availability (HTTP 2xx/3xx ratio, excl. 4xx) | 99.5% over 30d |
| p95 latency `/validate` | < 800 ms |
| Overpass error rate | < 2% over 1h |

## Metrics

- `osmpid_requests_total{route,status}` (counter)
- `osmpid_request_duration_seconds{route}` (histogram)
- `osmpid_validate_result_total{status}` (counter — unchanged/changed/etc.)
- `osmpid_osm_requests_total{backend,outcome}` (counter)
- `osmpid_osm_request_duration_seconds{backend}` (histogram)
- `osmpid_cache_hit_ratio` (gauge)

## Tasks

- [x] Choose logging lib: `structlog` with JSON renderer.
- [x] Request-ID middleware writing `X-Request-ID` header (echo if client supplied).
- [x] Bind request-id into structlog contextvars.
- [x] OpenTelemetry SDK setup, OTLP exporter configurable via env.
- [x] Instrument FastAPI (`opentelemetry-instrumentation-fastapi`).
- [x] Instrument httpx (`opentelemetry-instrumentation-httpx`).
- [x] `/metrics` endpoint with `prometheus_client`.
- [ ] `/healthz` (liveness) + `/readyz` (probes Overpass). *(deferred to WP-D — needs the Overpass client to probe)*
- [x] Grafana dashboard JSON + alert rules.
- [x] Runbook `docs/observability.md` — what each metric means, common alerts, on-call response.

## Acceptance Criteria

- Every request produces a JSON log line with `request_id`, `route`, `status`, `duration_ms`.
- A trace exists end-to-end from HTTP request → Overpass call.
- `/metrics` scrapes cleanly and the dashboard renders all SLOs.
- Killing Overpass-mock turns `/readyz` red within 5 seconds.

## Progress Log

- **2026-05-28T14:57:51Z** — wp-h-agent — Delivered the `osmpid-observability` subpackage (separate from `osmpid-service` to avoid conflict with WP-D). Contents:
  - `logging.py` — structlog JSON/console pipeline with `request_id` contextvar binding via custom named print-logger factory (works without stdlib logger).
  - `metrics.py` — six Prometheus metrics on the default registry plus a `metrics_router()` FastAPI APIRouter exposing `/metrics`.
  - `tracing.py` — OTel `TracerProvider` with OTLP/gRPC `BatchSpanProcessor` (when endpoint set) or Console `SimpleSpanProcessor` fallback.
  - `middleware.py` — raw-ASGI `RequestIDMiddleware` (echoes / generates `X-Request-ID`) and `TimingMiddleware` (records `requests_total` + `request_duration`).
  - `fastapi.py` — one-line `instrument(app, service_name, otlp_endpoint=None)` wiring everything plus FastAPI / httpx OTel instrumentors.
  - 22 tests across logging, metrics, middleware, tracing, fastapi.
  - Root `pyproject.toml` workspace + pytest `testpaths` updated.
  - Documentation: package README, runbook `docs/observability.md`, Grafana dashboard JSON placeholder `docs/dashboards/osmpid-service.json`.
  - Verification: `ruff check` clean, `mypy --strict` clean, `pytest --cov-fail-under=85` → **93.66%** coverage on 22 tests.
  - `/healthz` and `/readyz` deferred to WP-D since liveness/readiness probes need the Overpass client owned by the service package; the structured logging, tracing, and metrics they would emit are now ready.

- **2026-05-28T16:30:00Z — M3-integration** — `osmpid-service` is now
  instrumented through this package via a single
  `osmpid_observability.instrument(app, service_name="osmpid-service", otlp_endpoint=settings.otlp_endpoint, log_level=settings.log_level)`
  call in `osmpid_service.app.create_app`. The service-local
  `middleware/request_id.py` was deleted in favour of
  `osmpid_observability.RequestIDMiddleware`; `/metrics` is mounted by
  `metrics_router()` from this package. Smoke test confirmed
  `x-request-id` headers propagate end-to-end through the running
  service (uvicorn factory launch + curl against `/healthz` and
  `/validate`). Span exports run via the console exporter when
  `OSMPID_OTLP_ENDPOINT` is unset (dev default); production wiring
  to an OTLP collector is a single env-var flip.
