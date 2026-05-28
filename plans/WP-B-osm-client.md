---
wp: B
title: OSM Client (Data Query Services)
status: not_started
owner: unassigned
depends_on: [WP-0]
blocks: [WP-C]
started: null
completed: null
blocker: null
artifacts:
  - packages/osmpid-core/src/osmpid_core/osm_client/base.py
  - packages/osmpid-core/src/osmpid_core/osm_client/overpass.py
  - packages/osmpid-core/src/osmpid_core/osm_client/osm_api.py
  - packages/osmpid-core/src/osmpid_core/osm_client/fake.py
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

- [ ] Write ADR: `docs/adr/0001-osm-backend-choice.md` — Overpass primary, OSM API fallback.
- [ ] Define `OsmElement` dataclass.
- [ ] Define `OsmClient` Protocol in `base.py`.
- [ ] Implement `fake.py` driven by a `dict[(type, id), OsmElement]`.
- [ ] Implement `overpass.py` using `httpx` (async-capable, but expose sync API for v1).
  - [ ] Endpoint configurable; default `https://overpass-api.de/api/interpreter`.
  - [ ] Respect rate limits — exponential backoff on 429/504.
  - [ ] Set descriptive User-Agent (required by Overpass etiquette).
- [ ] Implement `osm_api.py` using `https://api.openstreetmap.org/api/0.6/`.
- [ ] Cycle protection in recursive child queries (relations can self-reference).
- [ ] Record fixtures for tests: `tests/fixtures/overpass/*.json`.
- [ ] Tests against fake + recorded fixtures (use `respx` to mock httpx).

## Acceptance Criteria

- `OsmClient` Protocol is importable and `fake.OsmClient` passes `isinstance` checks via `runtime_checkable`.
- Overpass impl retrieves a relation with 50+ members in a single batched call (measured).
- `mypy --strict` passes.
- WP-C can write code against the Protocol without importing any concrete impl.

## Progress Log

<!-- Append entries here -->
