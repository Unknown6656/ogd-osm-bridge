# OGD-OSM Bridge — Project Structure & Work Packages

Derived from the whiteboard architecture (User → UI → API Service → Core Library [Core Logic + Data Query] → OSM) and [SPECS.md](./SPECS.md). The layout below enables interface-first contracts so multiple developers can work in parallel.

## 1. Project Structure

```
ogd-osm-bridge/
├── packages/
│   ├── osmpid-core/                  # Core Library (pure Python, no I/O at boundary)
│   │   ├── src/osmpid_core/
│   │   │   ├── model.py              # PersistentId, Tag, ValidationResult
│   │   │   ├── parser.py             # Grammar §3.1 — parse / serialize
│   │   │   ├── grammar.lark          # or hand-rolled parser
│   │   │   ├── compare.py            # version / child / tag diff logic
│   │   │   ├── validator.py          # orchestrates checks (§4)
│   │   │   ├── generator.py          # build OSMPID from OSM element
│   │   │   └── osm_client/           # Data Query Services
│   │   │       ├── base.py           # Protocol / ABC
│   │   │       ├── overpass.py
│   │   │       └── osm_api.py        # api.openstreetmap.org
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── osmpid-service/               # HTTP API (FastAPI)
│   │   ├── src/osmpid_service/
│   │   │   ├── app.py                # FastAPI app
│   │   │   ├── routes/validate.py    # GET /validate
│   │   │   ├── routes/generate.py    # GET /generate
│   │   │   ├── schemas.py            # pydantic response models §6
│   │   │   └── deps.py               # DI: client, cache
│   │   ├── tests/
│   │   ├── Dockerfile
│   │   └── pyproject.toml
│   │
│   └── osmpid-ui/                    # Web UI
│       ├── src/                      # React / Svelte / HTMX
│       ├── tests/
│       └── package.json
│
├── contracts/
│   ├── openapi.yaml                  # source of truth for HTTP API
│   └── osmpid-grammar.ebnf           # SPECS §3.1 formalized
├── docs/
│   ├── SPECS.md
│   └── adr/                          # architecture decision records
├── .github/workflows/                # or .gitlab-ci.yml
│   ├── core.yml
│   ├── service.yml
│   └── ui.yml
├── docker-compose.yml                # service + UI + mock OSM for dev
└── README.md
```

## 2. Concurrent Work Packages

**Day-1 lockdown (blocks parallelism):** finalize `contracts/openapi.yaml` and the grammar EBNF. Once frozen, the streams below proceed independently against contracts and mocks.

| WP | Owner stream | Depends on | Can start immediately |
|---|---|---|---|
| **WP-A: Parser & Model** | osmpid-core | grammar frozen | ✅ |
| **WP-B: OSM Client** | osmpid-core | OSM API choice (Overpass vs. main) | ✅ — independent of parser |
| **WP-C: Core Validator / Generator** | osmpid-core | WP-A + WP-B *interfaces* (not impls) | ✅ — use stubs |
| **WP-D: HTTP Service** | osmpid-service | `openapi.yaml` | ✅ — mock core via Protocol |
| **WP-E: UI** | osmpid-ui | `openapi.yaml` | ✅ — mock server (Prism / MSW) |
| **WP-F: Test fixtures & golden data** | shared | grammar | ✅ — captured OSM samples, expected OSMPIDs |
| **WP-G: CI/CD, Docker, packaging** | infra | — | ✅ |
| **WP-H: Observability** (logging, `/healthz`, metrics) | osmpid-service | — | ✅ |
| **WP-I: Docs & ADRs** | docs | — | ✅ |

### Integration Phases (sequential after parallel work)

1. WP-A + WP-B → wired into WP-C (replace stubs)
2. WP-C → wired into WP-D (replace mock core)
3. WP-D → wired into WP-E (replace mock server)
4. End-to-end tests on real OSM fixtures (WP-F)

## 3. Best-Practice Service Notes

- **Contract-first**: OpenAPI + EBNF are the *only* shared artifacts; everything else is mocked behind them.
- **Hexagonal in core**: `osm_client/base.py` as Protocol → tests inject a fake; no network in unit tests.
- **Core library is publishable standalone** (separate `pyproject.toml`) — third parties can use it without the service.
- **Service is stateless**; add a short-TTL cache for OSM lookups (WP-H) to avoid hammering Overpass.
- **Error model from §5** (Unchanged / Changed / Deleted / Unknown / Malformed) lives in `osmpid_core.model` as an enum, reused by service responses — no duplication.
- **One repo, three release cadences**: core (semver, PyPI), service (Docker tags), UI (static bundle).
