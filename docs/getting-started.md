# Getting Started

Clone-to-running in under five minutes. This guide is intentionally minimal; consult the linked work-package plans for deeper detail.

## Prerequisites

- **Docker** (with Compose v2) — required to bring up the service stack
- **uv** — Python project + dependency manager (see <https://docs.astral.sh/uv/>)
- **pnpm** — Node package manager for the UI (see <https://pnpm.io/>)

A POSIX-ish shell (bash, zsh, or PowerShell 7+) is assumed.

## Bring Up the Stack

> Scaffold only — the compose file and Dockerfiles land with WP-D (HTTP service) and WP-G (CI/CD, infra). Until then the commands below are placeholders.

```bash
git clone <repo-url> ogd-osm-bridge
cd ogd-osm-bridge
docker compose up --build
```

When the stack is healthy:

- service: <http://localhost:8000>
- UI: <http://localhost:5173>
- OpenAPI: <http://localhost:8000/docs>

## Smoke Test: `/validate`

Once the service is up, the canonical "did this object change?" call (per [SPECS.md §6](../SPECS.md)) is:

```bash
curl --get \
  --data-urlencode 'id=node/2641352539@7;2026-03-12T10:15:00Z?amenity' \
  http://localhost:8000/validate
```

Expected outcome for an unchanged object: HTTP `200` with `{"status": "unchanged", ...}` and a `Last-Modified` header.

See [api-usage.md](./api-usage.md) for `/generate` and `/healthz` examples.

## Local Development per Package

Each package has its own README and test suite. The packages do not yet exist as separate directories; they will be created by the owning work packages.

- **`packages/osmpid-core/`** — pure-Python library. See `packages/osmpid-core/README.md` (TBD, WP-A). Build with `uv sync && uv run pytest`.
- **`packages/osmpid-service/`** — FastAPI HTTP layer. See `packages/osmpid-service/README.md` (TBD, WP-D). Build with `uv sync && uv run uvicorn osmpid_service.app:app --reload`.
- **`packages/osmpid-ui/`** — web UI. See `packages/osmpid-ui/README.md` (TBD, WP-E). Build with `pnpm install && pnpm dev`.

## Next Steps

- Read the [architecture overview](./architecture.md) for how the layers talk to each other.
- Browse the [ADR index](./adr/README.md) for the rationale behind significant choices.
- If you intend to contribute code, read [contributing.md](./contributing.md).
