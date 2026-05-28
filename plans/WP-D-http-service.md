---
wp: D
title: HTTP Service (API Service)
status: not_started
owner: unassigned
depends_on: [WP-0]
blocks: [WP-E]
started: null
completed: null
blocker: null
artifacts:
  - packages/osmpid-service/src/osmpid_service/app.py
  - packages/osmpid-service/src/osmpid_service/routes/validate.py
  - packages/osmpid-service/src/osmpid_service/routes/generate.py
  - packages/osmpid-service/src/osmpid_service/schemas.py
  - packages/osmpid-service/Dockerfile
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

- [ ] `pyproject.toml` for `osmpid-service`, depending on `osmpid-core`.
- [ ] FastAPI app skeleton with lifespan (init httpx client + cache).
- [ ] `schemas.py` — pydantic models generated from `openapi.yaml` (or hand-written + validated against spec via `schemathesis`).
- [ ] `deps.py` — DI for `OsmClient`; bind to Overpass impl in production, `fake.OsmClient` in tests.
- [ ] `/validate` route:
  - [ ] Parse OSMPID → catch `MalformedOsmpidError` → 422.
  - [ ] Call `osmpid_core.validate(pid, client)`.
  - [ ] Map `ValidationResult` to response body per SPECS §6.
  - [ ] Set `Last-Modified` header.
- [ ] `/generate` route.
- [ ] `/healthz` — also probe Overpass with a 2s timeout, surface degraded status.
- [ ] Add OSM-result LRU cache (TTL ~60s) keyed on `(type, id)`.
- [ ] CORS middleware allowing UI origin.
- [ ] Request-ID middleware → correlation header `X-Request-ID`.
- [ ] Structured JSON logging (handoff to WP-H).
- [ ] Dockerfile: multi-stage, `python:3.12-slim`, non-root user.
- [ ] `schemathesis run contracts/openapi.yaml` against the running service — must pass.

## Acceptance Criteria

- `schemathesis` passes with zero failures.
- All five SPECS §5 result cases produce the correct response body.
- `docker compose up` makes the service available on `localhost:8000`.
- Cold-start to first response < 2 s on a developer laptop.
- WP-E can integrate against the running service using only the OpenAPI spec.

## Progress Log

<!-- Append entries here -->
