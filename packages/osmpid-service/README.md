# osmpid-service

HTTP service exposing the **OSM Persistent ID** (OSMPID) validation and
generation endpoints defined in [`contracts/openapi.yaml`](../../contracts/openapi.yaml).

> Status: **scaffold** — the routes are wired against an in-package
> [`_mock_core`](src/osmpid_service/_mock_core.py). At integration milestone
> **M3** the mock will be replaced by the real `osmpid-core` package.

## Endpoints

| Method | Path        | Purpose                                         |
| ------ | ----------- | ----------------------------------------------- |
| GET    | `/validate` | Validate an OSMPID against current OSM state.   |
| GET    | `/generate` | Generate a fresh OSMPID for an OSM element.     |
| GET    | `/healthz`  | Liveness probe.                                 |
| GET    | `/readyz`   | Readiness probe (checks upstream OSM).          |

## Quickstart (uv)

All commands are run from the **repo root** unless otherwise noted.

```bash
# Install the workspace (creates .venv at the root).
uv sync

# Lint and type-check this package.
uv run --package osmpid-service ruff check packages/osmpid-service
uv run --package osmpid-service mypy --strict packages/osmpid-service/src

# Run the test suite with coverage.
uv run --package osmpid-service pytest packages/osmpid-service \
       --cov=osmpid_service --cov-fail-under=80

# Run the service locally on :8000 (factory mode).
uv run --package osmpid-service uvicorn osmpid_service.app:create_app \
       --factory --port 8000

# OR via the console entrypoint:
uv run --package osmpid-service osmpid-service
```

## Configuration

Environment variables (prefix `OSMPID_`, loaded by `pydantic-settings`):

| Variable                     | Default                                     | Description                              |
| ---------------------------- | ------------------------------------------- | ---------------------------------------- |
| `OSMPID_HOST`                | `0.0.0.0`                                   | Bind address.                            |
| `OSMPID_PORT`                | `8000`                                      | Bind port.                               |
| `OSMPID_LOG_LEVEL`           | `INFO`                                      | Log level (DEBUG/INFO/WARNING/ERROR).    |
| `OSMPID_OVERPASS_URL`        | `http://localhost:1080/api/interpreter`     | Upstream Overpass endpoint.              |
| `OSMPID_OVERPASS_TIMEOUT_S`  | `2.0`                                       | Timeout for upstream probes.             |
| `OSMPID_CORS_ORIGINS`        | `["http://localhost:5173"]`                 | Permitted browser origins.               |

## Docker

```bash
docker build -t osmpid-service -f packages/osmpid-service/Dockerfile packages/osmpid-service
docker run --rm -p 8000:8000 osmpid-service
```

The image is multi-stage (builder → `python:3.12-slim` runtime), runs as a
non-root user (`uid 1000`), and exposes port 8000.

## Integration roadmap

* **M3** — delete `src/osmpid_service/_mock_core.py`, add `osmpid-core` to
  `pyproject.toml` dependencies, and adjust `deps.get_core` to import the real
  package.
* **M4** — add the LRU + TTL cache on top of `OsmClient` (see WP-H).

## Layout

```
packages/osmpid-service/
├── pyproject.toml
├── Dockerfile
├── README.md
└── src/osmpid_service/
    ├── app.py              # FastAPI factory + entrypoint
    ├── config.py           # pydantic-settings
    ├── deps.py             # DI: settings, http client, core
    ├── schemas.py          # pydantic v2 response models
    ├── _mock_core.py       # DELETED at M3
    ├── routes/
    │   ├── validate.py
    │   ├── generate.py
    │   └── health.py
    └── middleware/
        └── request_id.py   # X-Request-ID correlation
```
