---
wp: C
title: Core Validator / Generator
status: done
owner: wp-c-agent
depends_on: [WP-A, WP-B]
blocks: [WP-D]
started: 2026-05-28T15:30:00Z
completed: 2026-05-28T15:56:46Z
blocker: null
artifacts:
  - packages/osmpid-core/src/osmpid_core/validator.py
  - packages/osmpid-core/src/osmpid_core/generator.py
  - packages/osmpid-core/src/osmpid_core/compare.py
  - packages/osmpid-core/src/osmpid_core/model.py
  - packages/osmpid-core/src/osmpid_core/__init__.py
  - packages/osmpid-core/tests/test_compare.py
  - packages/osmpid-core/tests/test_validator.py
  - packages/osmpid-core/tests/test_generator.py
---

# WP-C — Core Validator / Generator

## Goal

Implement the business logic that determines whether an OSMPID still matches current OSM state, and the inverse operation of building an OSMPID from a current OSM element. This is the "Core Logic" box in the architecture diagram.

**Can start in parallel with A and B** using the Protocol interfaces from WP-B and a stub `PersistentId` matching WP-A's public API. Swap stubs for real impls at integration M2.

## Inputs

- WP-A public API (interface only — stub if needed)
- WP-B `OsmClient` Protocol (interface only — use `fake.OsmClient` for tests)
- SPECS §4 (handling algorithm) and §5 (result enum)

## Deliverables

- `validator.py` — `validate(pid, client) -> ValidationResult`.
- `generator.py` — `generate(element_type, element_id, client, tags=None) -> PersistentId`.
- `compare.py` — pure helpers: `is_version_changed`, `latest_child_timestamp`, `tags_match`.
- `model.py` extension: `ValidationResult`, `ValidationStatus` enum, `ChangedReason`.

## Public API (contract for WP-D)

```python
from osmpid_core.validator import validate
from osmpid_core.generator import generate
from osmpid_core.model import ValidationResult, ValidationStatus, ChangedReason

result: ValidationResult = validate(pid, client)
# result.status: ValidationStatus  (unchanged | changed | deleted | unknown)
# result.changed_reason: ChangedReason | None  (None when unchanged/deleted/unknown)
# result.current_pid: PersistentId | None       (set when changed)
# result.latest_timestamp: datetime | None      (max over object + children)

new_pid: PersistentId = generate(ElementType.NODE, 123, client, tags=["amenity"])
```

`ChangedReason` is a dataclass per SPECS §6 JSON example:
```python
@dataclass(frozen=True)
class ChangedReason:
    version_changed: bool
    child_changed: bool
    tag_changed: bool
```

## Tasks

- [x] Extend `model.py` with `ValidationStatus`, `ChangedReason`, `ValidationResult`.
- [x] Implement `compare.py` pure helpers (no I/O).
- [x] Implement recursive child traversal with cycle protection (visited set keyed on `(type, id)`).
- [x] Implement `validate()`:
  - [x] Fetch current element → if `None`, return `unknown`.
  - [x] If `visible=False`, return `deleted`.
  - [x] Compute `version_changed`, `child_changed`, `tag_changed`.
  - [x] If any flag true, return `changed` with reasons + new `PersistentId`.
  - [x] Otherwise `unchanged`.
- [x] Implement `generate()` — recurse, compute max child timestamp, build `PersistentId`.
- [x] Unit tests using `fake.OsmClient`:
  - [x] node (no children) — unchanged / version changed / deleted / unknown / tag missing.
  - [x] way — child node timestamp newer → `child_changed`.
  - [x] relation — nested way → child node newer → `child_changed` (3-level recursion).
  - [x] relation cycle (A → B → A) — must terminate.
- [x] Property test: `validate(generate(x), client).status == unchanged`.

## Acceptance Criteria

- Coverage ≥90% on `validator.py`, `generator.py`, `compare.py`.
- All five SPECS §5 result cases reachable in tests.
- Cycle test terminates within 1 second.
- WP-D can call `validate()` and `generate()` without importing any concrete OSM client.

## Progress Log

<!-- Append entries here -->

### 2026-05-28T15:56:46Z — wp-c-agent — completed

Branched `wp-c-validator-generator` off `feat/implementation`. Added
`compare.py` (pure helpers, no I/O), `validator.py` (SPECS §4
orchestration), `generator.py` (PID construction from live state) plus
`ValidationStatus` / `ChangedReason` / `ValidationResult` in
`model.py`. Wired all new symbols through `osmpid_core/__init__.py`.

Tests are entirely fixture-driven via `FakeOsmClient.from_fixture_file`
against `tests/fixtures/osm/`:

| Scenario                     | Fixture                              |
|------------------------------|--------------------------------------|
| node unchanged               | `node-2641352539.json`               |
| node version bumped          | `node-2641352539--v2-bumped.json`    |
| node deleted                 | `node-deleted-example.json`          |
| node unknown                 | `unknown-id.json`                    |
| way 4-child stable           | `way-with-children.json`             |
| way child bumped             | `way-child-bumped.json`              |
| way tag removed              | `way-tag-removed.json`               |
| relation 2-level             | `relation-2level.json`               |
| relation 3-level             | `relation-3level.json`               |
| relation cycle (<1s)         | `relation-cycle.json`                |
| round-trip property test     | every baseline fixture above         |

Verification (from repo root):

* `uv sync` — clean.
* `uv run --package osmpid-core ruff check packages/osmpid-core` — clean.
* `uv run --package osmpid-core mypy --strict packages/osmpid-core/src` — clean.
* `uv run --package osmpid-core pytest packages/osmpid-core --cov=osmpid_core --cov-fail-under=92` — **210 passed**, total coverage **97.37%**.

Per-file coverage:

* `compare.py` — 100%
* `generator.py` — 100%
* `model.py` — 100%
* `validator.py` — 97% (only the defensive cycle-dedup `continue` is
  unhit because `FakeOsmClient.get_children` already dedupes).
* `osmpid_core/__init__.py` — 100%

Cycle test on `relation-cycle.json` returns in well under 1 second.

### 2026-05-28T16:30:00Z — M3-integration

The HTTP service (WP-D) now consumes this package directly: the
`_mock_core.py` shim in `packages/osmpid-service/` has been deleted and
`routes/{validate,generate}.py` + `deps.py` import `parse`, `serialize`,
`validate`, `generate`, `ElementType`, `Tag`, `PersistentId`,
`ValidationStatus`, `ChangedReason`, `MalformedOsmpidError` from
`osmpid_core`. The service exercises the real `validate(pid, client)` +
`generate(type, id, client, tags)` paths in its test suite (34 cases)
against WP-F fixtures via `FakeOsmClient.from_fixture_dir(...)`, and
the smoke test at M3 confirmed the real `OverpassClient` against
overpass-api.de returns the expected `unchanged` result for the
canonical `node/2641352539@7` example without any code changes to
this package.
