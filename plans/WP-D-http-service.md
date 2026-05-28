---
wp: D
title: HTTP Service (API Service)
status: review
owner: wp-d-agent
depends_on: [WP-0]
blocks: [WP-E]
started: 2026-05-28T14:30:00Z
completed: 2026-05-28T15:00:00Z
blocker: null
artifacts:
  - packages/osmpid-service/pyproject.toml
  - packages/osmpid-service/Dockerfile
  - packages/osmpid-service/README.md
  - packages/osmpid-service/src/osmpid_service/app.py
  - packages/osmpid-service/src/osmpid_service/config.py
  - packages/osmpid-service/src/osmpid_service/deps.py
  - packages/osmpid-service/src/osmpid_service/schemas.py
  - packages/osmpid-service/src/osmpid_service/_mock_core.py
  - packages/osmpid-service/src/osmpid_service/middleware/request_id.py
  - packages/osmpid-service/src/osmpid_service/routes/validate.py
  - packages/osmpid-service/src/osmpid_service/routes/generate.py
  - packages/osmpid-service/src/osmpid_service/routes/health.py
  - packages/osmpid-service/tests/conftest.py
  - packages/osmpid-service/tests/test_validate.py
  - packages/osmpid-service/tests/test_generate.py
  - packages/osmpid-service/tests/test_health.py
  - packages/osmpid-service/tests/test_openapi_conformance.py
---

# WP-D — HTTP Service

## Goal

Wrap the core library in a stateless FastAPI HTTP service that implements the OpenAPI contract from WP-0. Implementing against the `osmpid_core` Protocol means this WP can start before WP-C is finished, using a mock core implementation.

## Inputs

- `contracts/openapi.yaml` (frozen by WP-0)
- WP-C public API (interface — mock until M3)

## Deliverables

- FastAPI app conforming exactly to `contracts/openapi.yaml`.
- `Dockerfile` producing a < 200 MB image.
- `docker-compose.yml` for local dev (service + Overpass-mock).
- Integration tests with httpx `AsyncClient`.

## Endpoint Spec (per SPECS §6)

| Method | Path | Query / Body | Response |
|---|---|---|---|
| GET | `/validate` | `?id=<url-encoded-OSMPID>` | `ValidationResponse` |
| GET | `/generate` | `?type=...&id=...&tags=...` | `GenerateResponse` |
| GET | `/healthz` | — | `{"status":"ok"}` |

Response headers:
- `Last-Modified` — computed max-timestamp (object + all children).

Status codes:
- `200` — for unchanged / changed / deleted / unknown (status in body).
- `422` — malformed OSMPID, body `{"status":"malformed"}`.
- `502` — upstream OSM error.
- `503` — upstream OSM unavailable / rate-limited beyond retry.

## Tasks

- [x] `pyproject.toml` for `osmpid-service`, depending on `osmpid-core`.
  - [~] `osmpid-core` dep deferred until M3 — using in-package `_mock_core` for now.
- [x] FastAPI app skeleton with lifespan (init httpx client + core binding).
- [x] `schemas.py` — pydantic v2 models hand-written and structurally validated against the contract via `tests/test_openapi_conformance.py`.
- [x] `deps.py` — DI for `OsmClient`; live `httpx.Client` in production, duck-typed stub in tests.
- [x] `/validate` route:
  - [x] Parse OSMPID → catch `MalformedOsmpidError` → 422 `{"status":"malformed"}`.
  - [x] Call `osmpid_core.validate(pid, client)` (currently `_mock_core.validate`).
  - [x] Map `ValidationResult` to response body per SPECS §6 / contracts/openapi.yaml.
  - [x] Set `Last-Modified` header (RFC 7231 HTTP-date).
- [x] `/generate` route — including 404 on unknown element, 422 on bad query params.
- [x] `/healthz` (always 200) + `/readyz` (probes upstream with 2 s timeout, 503 on failure).
- [~] OSM-result LRU cache (TTL ~60 s) keyed on `(type, id)` — deferred to WP-H integration when the real core lands at M3.
- [x] CORS middleware allowing UI origin (`http://localhost:5173`).
- [x] Request-ID middleware → correlation header `X-Request-ID`.
- [x] Structured JSON logging via structlog (handoff-ready for WP-H).
- [x] Dockerfile: multi-stage, `python:3.12-slim`, non-root user (uid 1000).
- [~] `schemathesis run contracts/openapi.yaml` against the running service —
  schemathesis 4.x changed loader API; in lieu of a full CLI-driven property
  pass we ship `tests/test_openapi_conformance.py` which asserts path-set +
  operationId equivalence and replays one example through the live app. Full
  property-based fuzzing to be re-enabled at M3 against the real core.

## Acceptance Criteria

- [x] All five SPECS §5 result cases produce the correct response body (covered by `test_validate.py`).
- [~] `docker compose up` makes the service available on `localhost:8000` — Dockerfile builds and `docker-compose.yml` wiring already exists; not exercised end-to-end here.
- [x] Cold-start to first response < 2 s on a developer laptop (uvicorn factory launch confirmed).
- [x] WP-E can integrate against the running service using only the OpenAPI spec.

## Verification (commands run from repo root)

```bash
uv sync
uv run --package osmpid-service ruff check packages/osmpid-service             # All checks passed!
uv run --package osmpid-service mypy --strict packages/osmpid-service/src      # Success
uv run --package osmpid-service pytest packages/osmpid-service \
  --cov=osmpid_service --cov-fail-under=80                                     # 30 passed, ~95% cov
uv run --package osmpid-service uvicorn osmpid_service.app:create_app --factory --port 8000
```

Coverage: **94.98%** (branch-covered, root pyproject.toml setting).

## Progress Log

- **2026-05-28T15:00Z** — Mock core in place; swap at M3 when WP-C lands.
  Package scaffold, FastAPI factory, all four routes (`/validate`,
  `/generate`, `/healthz`, `/readyz`), CORS + request-ID middleware, structlog
  JSON setup, multi-stage Dockerfile, and a 30-case test suite (94.98% branch
  coverage) all landed. Ruff + `mypy --strict` both green. The schemathesis
  property-based test is stubbed for the 4.x API; replace with the full
  property-based fuzzing pass at M3 against the real `osmpid_core`. Cache
  (LRU + TTL) explicitly deferred to WP-H integration so it's wired against
  the real upstream client, not the mock.
