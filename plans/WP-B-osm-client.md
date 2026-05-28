---
wp: B
title: OSM Client (Data Query Services)
status: done
owner: wp-b-agent
depends_on: [WP-0]
blocks: [WP-C]
started: 2026-05-28T00:00:00Z
completed: 2026-05-28T00:00:00Z
blocker: null
artifacts:
  - packages/osmpid-core/src/osmpid_core/osm_client/base.py
  - packages/osmpid-core/src/osmpid_core/osm_client/overpass.py
  - packages/osmpid-core/src/osmpid_core/osm_client/osm_api.py
  - packages/osmpid-core/src/osmpid_core/osm_client/fake.py
  - docs/adr/0001-osm-backend-choice.md
---

# WP-B — OSM Client (Data Query Services)

## Goal

Provide an abstraction over OSM data retrieval that the core validator can use without knowing whether the backend is Overpass, the main OSM API, or a fake. This is the "Data Query Services" box in the architecture diagram.

## Inputs

- SPECS §4 (recursive child traversal requirement)
- ADR (to be written): which OSM API(s) to support primary

## Deliverables

- `osm_client/base.py` — `OsmClient` Protocol.
- `osm_client/overpass.py` — Overpass implementation (preferred for batch child lookup).
- `osm_client/osm_api.py` — `api.openstreetmap.org` implementation.
- `osm_client/fake.py` — in-memory fake for unit tests, no network.
- Tests against the fake + recorded fixtures (no live network in CI).

## Public API (contract for WP-C)

```python
from osmpid_core.osm_client.base import OsmClient, OsmElement

class OsmClient(Protocol):
    def get_element(self, element_type: ElementType, element_id: int) -> OsmElement | None: ...
    def get_children(self, element: OsmElement) -> list[OsmElement]: ...

class OsmElement:
    element_type: ElementType
    element_id: int
    version: int
    timestamp: datetime          # UTC, tz-aware
    visible: bool
    tags: dict[str, str]
    member_refs: list[tuple[ElementType, int]]  # for ways/relations; [] for nodes
```

Notes:
- `get_element` returns `None` for unknown ids (SPECS §5 "Unknown" case).
- `get_element` of a deleted object must still return an element with `visible=False` (SPECS §5 "Deleted" case).
- `get_children` MUST be a single batched call where possible (Overpass `>;` or `recurse`).

## Tasks

- [x] Write ADR: `docs/adr/0001-osm-backend-choice.md` — Overpass primary, OSM API fallback.
- [x] Define `OsmElement` dataclass.
- [x] Define `OsmClient` Protocol in `base.py`.
- [x] Implement `fake.py` driven by a `dict[(type, id), OsmElement]`.
- [x] Implement `overpass.py` using `httpx` (async-capable, but expose sync API for v1).
  - [x] Endpoint configurable; default `https://overpass-api.de/api/interpreter`.
  - [x] Respect rate limits — exponential backoff on 429/504.
  - [x] Set descriptive User-Agent (required by Overpass etiquette).
- [x] Implement `osm_api.py` using `https://api.openstreetmap.org/api/0.6/`.
- [x] Cycle protection in recursive child queries (relations can self-reference).
- [~] Record fixtures for tests: `tests/fixtures/overpass/*.json`.
  - Reused the WP-F corpus at `tests/fixtures/osm/*.json` (same Overpass JSON
    schema). A dedicated `tests/fixtures/overpass/` directory would duplicate
    that material, so the WP-F path is the single source of truth.
- [x] Tests against fake + recorded fixtures (use `respx` to mock httpx).

## Acceptance Criteria

- `OsmClient` Protocol is importable and `fake.OsmClient` passes `isinstance` checks via `runtime_checkable`.
- Overpass impl retrieves a relation with 50+ members in a single batched call (measured).
- `mypy --strict` passes.
- WP-C can write code against the Protocol without importing any concrete impl.

## Progress Log

- 2026-05-28 (wp-b-agent): Implemented `osm_client` subpackage — Protocol +
  `OverpassClient` + `OsmApiClient` + `FakeOsmClient`. Adopted Overpass as the
  primary backend (ADR-0001, Accepted). Tests use `respx` to stub `httpx` and
  drive off the WP-F fixture corpus. `mypy --strict` clean; `ruff check` clean;
  full `osmpid-core` test suite 153 tests passing with **96.87 %** total
  coverage (gate 92 %). All `osm_client/*` source modules ≥91 % line coverage.
