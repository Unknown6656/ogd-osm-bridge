# AGENTS.md — `osmpid-service`

FastAPI HTTP wrapper around `osmpid-core`. Stateless. Implements `contracts/openapi.yaml` v0.1.0. Observability is provided by `osmpid-observability`, which is wired in `app.py` via a single `instrument(app, ...)` call.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/validate?id=<url-encoded-OSMPID>` | Check whether an OSMPID still matches OSM state. |
| GET | `/generate?element_type=&element_id=&tags=` | Build a fresh OSMPID from current OSM state. |
| GET | `/healthz` | Liveness — always 200 if process alive. |
| GET | `/readyz` | Readiness — 503 if Overpass unreachable within 2 s. |
| GET | `/metrics` | Prometheus scrape endpoint (mounted by observability). |
| GET | `/openapi.json` | FastAPI-generated; validated against `contracts/openapi.yaml` on startup. |

## Layout

```
src/osmpid_service/
  app.py           create_app() factory + run() entrypoint. Calls instrument(app, ...).
  config.py        pydantic-settings. All keys prefixed OSMPID_.
  deps.py          DI factory for OsmClient. Lifespan builds the production client.
  schemas.py       Hand-written pydantic v2 models. Must match contracts/openapi.yaml.
  routes/
    validate.py    GET /validate. Parse → validate → map ValidationResult → response.
    generate.py    GET /generate. Tag coercion + ValueError → 422 / 404.
    health.py      /healthz + /readyz.

tests/
  conftest.py                Injects FakeOsmClient over app.state.osm_client.
  test_validate.py           5-status matrix driven by tests/fixtures/osm/.
  test_generate.py           Generate + round-trip checks.
  test_health.py             Liveness + readiness probes.
  test_openapi_conformance.py  schemathesis property test (response_schema_conformance).

Dockerfile         Multi-stage. python:3.12-slim. Non-root uid 1000.
```

## Conventions

- **Response shape MUST match `contracts/openapi.yaml`.** `schemas.py` is hand-written for clarity, but `test_openapi_conformance.py` enforces conformance.
- **All routes return `200` for the four "domain" outcomes** (unchanged, changed, deleted, unknown). `422` is reserved for malformed input only. `502/503` for upstream errors.
- **Custom 422 envelope:** `_contract_422_handler` in `app.py` collapses FastAPI's default validation envelope to `{"status":"malformed"}` for `/validate` and to the contract's `ErrorResponse` elsewhere.
- **OsmClient injection:** routes get the client via `Depends(get_osm_client)` (see `deps.py`). Production wires `OverpassClient` in the lifespan; tests override via `app.dependency_overrides`.
- **Settings come from `pydantic-settings`** with `OSMPID_` prefix:
  - `OSMPID_OVERPASS_ENDPOINT` (default Overpass public)
  - `OSMPID_OTLP_ENDPOINT` (default unset → console exporter)
  - `OSMPID_LOG_LEVEL`
  - `OSMPID_CORS_ORIGINS`
- **Logging, metrics, tracing, request-id are NOT implemented here.** They come from `osmpid_observability.instrument(app, ...)`. If you find yourself adding middleware in this package, ask whether it belongs in observability instead.
- **`Last-Modified` header** on `/validate` responses uses RFC 7231 HTTP-date format, derived from `ValidationResult.latest_timestamp`.

## How to Run

From repo root:

**Tests:**
```bash
uv run --package osmpid-service ruff check packages/osmpid-service
uv run --package osmpid-service mypy --strict packages/osmpid-service/src
uv run --package osmpid-service pytest packages/osmpid-service --cov=osmpid_service --cov-fail-under=80
```

**Dev server (live Overpass):**
```bash
uv run --package osmpid-service uvicorn osmpid_service.app:create_app --factory --port 8000
```

**Dev server (with traces to local Jaeger):**
```powershell
$env:OSMPID_OTLP_ENDPOINT = "http://localhost:4317"
uv run --package osmpid-service uvicorn osmpid_service.app:create_app --factory --port 8000
```

**Container:**
```bash
docker build -t osmpid-service:dev packages/osmpid-service
docker run -p 8000:8000 osmpid-service:dev
```

**Smoke test:**
```bash
curl -i "http://localhost:8000/validate?id=node%2F2641352539%407"
curl -s http://localhost:8000/metrics | head -30
```

## Common Tasks

| Task | Files to touch | Notes |
|---|---|---|
| Add a new endpoint | `routes/<name>.py` + `app.py` (mount router) + `schemas.py` + `contracts/openapi.yaml` + tests | Contract change → CHANGELOG entry. |
| Change a response field | `schemas.py` + `contracts/openapi.yaml` + tests | `test_openapi_conformance.py` will catch drift. |
| Cache OSM lookups | Add layer in `deps.py` (wrap `OsmClient`) | Don't modify core's clients. TTL via `cachetools.TTLCache` or similar. |
| Add a new auth scheme | `app.py` middleware + `deps.py` `Depends(...)` | Only if there's a real ask — currently public. |
| Tune CORS | `config.py` `cors_origins` + `app.py` middleware | UI dev origin is `http://localhost:5173`. |

## Gotchas

- **`schemathesis` 4.x removed `from_pytest`.** Current test uses `schemathesis.openapi.from_path(...).parametrize()` and only enforces `response_schema_conformance`. `positive_data_acceptance` would flag legitimate 422s because the OSMPID grammar is stricter than `string + minLength`. If you re-enable other checks, expect false positives.
- **Lifespan runs after `app.state` setup.** Tests pre-populate `app.state.osm_client` before TestClient triggers the lifespan; production builds it inside the lifespan. Don't move client construction outside the lifespan in production code — Overpass might be down at startup.
- **`/readyz` is a real Overpass probe** with a 2 s timeout. CI without network will fail it. Mock in tests.
- **`mypy --strict` includes `disallow_untyped_defs`.** Async route handlers need annotated returns.
- **`response_model_exclude_none=True`** is set on routes that produce optional fields, so e.g. `current_pid: None` doesn't leak into responses.
- **Importing from `osmpid_core` is fine.** Don't import from `osmpid_observability` outside of `app.py` — observability should remain a single-call integration.

## Don't

- Don't add business logic here — that belongs in `osmpid-core`. This package only translates HTTP ↔ core API.
- Don't add ad-hoc logging. Use the structlog logger that observability configures (`structlog.get_logger()`).
- Don't add database / Redis / persistence. The service is stateless by design.
- Don't change the response shape without a `contracts/openapi.yaml` bump.
- Don't put fixtures in `packages/osmpid-service/tests/fixtures/`. Use the root `tests/fixtures/` corpus.
