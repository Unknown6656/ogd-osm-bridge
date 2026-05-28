---
wp: H
title: Observability
status: not_started
owner: unassigned
depends_on: []
blocks: []
started: null
completed: null
blocker: null
artifacts:
  - packages/osmpid-service/src/osmpid_service/observability/
  - docs/observability.md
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

- [ ] Choose logging lib: `structlog` with JSON renderer.
- [ ] Request-ID middleware writing `X-Request-ID` header (echo if client supplied).
- [ ] Bind request-id into structlog contextvars.
- [ ] OpenTelemetry SDK setup, OTLP exporter configurable via env.
- [ ] Instrument FastAPI (`opentelemetry-instrumentation-fastapi`).
- [ ] Instrument httpx (`opentelemetry-instrumentation-httpx`).
- [ ] `/metrics` endpoint with `prometheus_client`.
- [ ] `/healthz` (liveness) + `/readyz` (probes Overpass).
- [ ] Grafana dashboard JSON + alert rules.
- [ ] Runbook `docs/observability.md` — what each metric means, common alerts, on-call response.

## Acceptance Criteria

- Every request produces a JSON log line with `request_id`, `route`, `status`, `duration_ms`.
- A trace exists end-to-end from HTTP request → Overpass call.
- `/metrics` scrapes cleanly and the dashboard renders all SLOs.
- Killing Overpass-mock turns `/readyz` red within 5 seconds.

## Progress Log

<!-- Append entries here -->
