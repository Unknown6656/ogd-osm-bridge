# OGD-OSM Bridge

A persistent-identifier service and Python library for OpenStreetMap objects. Implements the [OSM Persistent ID (OSMPID)](./SPECS.md) specification: a small grammar plus validation/generation logic that lets downstream systems hold stable references to OSM elements and detect when the underlying object has semantically changed.

Built during the [Govtech Hackathon 2026](https://github.com/swiss/govtech-hackathon-2026/tree/main) — [Hacking-Challenge #44](https://govtech.digisus-lab.ch/project/44).

## Layout

```
ogd-osm-bridge/
├── osmpid-core/        Pure-Python library: parser, model, validator, generator, OSM clients.
├── osmpid-service/     FastAPI HTTP wrapper exposing /validate, /generate, /healthz.
├── osmpid-ui/          SvelteKit + TypeScript web UI.
├── contracts/          Frozen OpenAPI + EBNF grammar (single source of truth).
├── docs/               SPECS + this README.
└── docker-compose.yml  Local stack: service + UI.
```

Each package has its own `README.md` and `AGENTS.md` with package-specific conventions.

## Quickstart

Prerequisites: Docker (Compose v2), [uv](https://docs.astral.sh/uv/), [pnpm](https://pnpm.io/).

```bash
git clone <repo-url> ogd-osm-bridge
cd ogd-osm-bridge
docker compose up --build
```

When healthy:
- service: <http://localhost:8000> (OpenAPI: <http://localhost:8000/docs>)
- UI: <http://localhost:5173>

Per-package dev (run from repo root):

```bash
uv sync                                                             # Python workspace
uv run --package osmpid-service uvicorn osmpid_service.app:create_app --factory --port 8000
pnpm --filter osmpid-ui dev                                         # UI on :5173
```

## API at a glance

Authoritative contract: [`contracts/openapi.yaml`](../contracts/openapi.yaml). Semantics: [SPECS.md §6](./SPECS.md).

```bash
# /validate — does this OSMPID still match current OSM state?
curl --get --data-urlencode 'id=node/2641352539@7;2026-03-12T10:15:00Z?amenity' \
  http://localhost:8000/validate

# /generate — build a fresh OSMPID from an OSM element
curl --get --data-urlencode 'element_type=node' --data-urlencode 'element_id=2641352539' \
  --data-urlencode 'tags=amenity' http://localhost:8000/generate

# /healthz, /readyz — liveness / readiness probes
curl http://localhost:8000/healthz
```

Status outcomes: `unchanged | changed | deleted | unknown` → `200`; `malformed` → `422`. Successful `/validate` responses carry `Last-Modified`.

**Encoding:** the grammar uses `/`, `@`, `;`, `?`, `&`, `=` as separators. Always URL-encode them in query strings (`curl --data-urlencode` handles this).

## Architecture

```
User ──► UI ──► API Service ──► Core Logic ──► Data Query Services ──► OSM
                                  (parser, validator, generator)        (Overpass / OSM API)
```

| Layer | Responsibility | Tech |
|---|---|---|
| UI | Validate/generate forms, shareable links | SvelteKit |
| API Service | HTTP surface per `contracts/openapi.yaml`, DI, caching, observability | FastAPI + Pydantic |
| Core | Parse/serialize, version+child+tag comparison, validation, generation | Pure Python (no I/O) |
| Data Query | Fetch OSM elements + recursive children, pluggable via Protocol | Overpass primary, OSM API fallback |

Core is hexagonal: `OsmClient` Protocol is the only seam to the outside world. Service injects the concrete client via DI; tests inject a `FakeOsmClient` driven by fixtures in `tests/fixtures/osm/`.

## Contributing

- **Branches:** `wp-<id>-<slug>`, `feat/<scope>`, or `fix/<scope>`. Branch off `main`; rebase before opening a PR. Never push to `main`.
- **Commits:** [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
- **Reviews:** one approval + green CI before merge. Link the relevant `plans/WP-*.md` in the PR body.
- **Contracts are frozen.** Changes to `contracts/openapi.yaml` or `contracts/osmpid-grammar.ebnf` require a CHANGELOG entry and downstream sign-off.
- **Tests:** fixtures live in root `tests/fixtures/`, not per-package. Coverage gates enforced per package (core ≥92%, service ≥80%).

Pick up work from [`plans/`](../plans/README.md): each `WP-*.md` has frontmatter (`status`, `depends_on`, `blocks`) — claim a `not_started` WP whose deps are `done` and flip the frontmatter as you go.

## Team

Timon Erhart, Lars Hermann, Kevin Löffler, Abinas Kuganathan, Jan Leutwyler, David Funke.
