---
wp: C
title: Core Validator / Generator
status: not_started
owner: unassigned
depends_on: [WP-A, WP-B]
blocks: [WP-D]
started: null
completed: null
blocker: null
artifacts:
  - packages/osmpid-core/src/osmpid_core/validator.py
  - packages/osmpid-core/src/osmpid_core/generator.py
  - packages/osmpid-core/src/osmpid_core/compare.py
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

- [ ] Extend `model.py` with `ValidationStatus`, `ChangedReason`, `ValidationResult`.
- [ ] Implement `compare.py` pure helpers (no I/O).
- [ ] Implement recursive child traversal with cycle protection (visited set keyed on `(type, id)`).
- [ ] Implement `validate()`:
  - [ ] Fetch current element → if `None`, return `unknown`.
  - [ ] If `visible=False`, return `deleted`.
  - [ ] Compute `version_changed`, `child_changed`, `tag_changed`.
  - [ ] If any flag true, return `changed` with reasons + new `PersistentId`.
  - [ ] Otherwise `unchanged`.
- [ ] Implement `generate()` — recurse, compute max child timestamp, build `PersistentId`.
- [ ] Unit tests using `fake.OsmClient`:
  - [ ] node (no children) — unchanged / version changed / deleted / unknown / tag missing.
  - [ ] way — child node timestamp newer → `child_changed`.
  - [ ] relation — nested way → child node newer → `child_changed` (3-level recursion).
  - [ ] relation cycle (A → B → A) — must terminate.
- [ ] Property test: `validate(generate(x), client).status == unchanged`.

## Acceptance Criteria

- Coverage ≥90% on `validator.py`, `generator.py`, `compare.py`.
- All five SPECS §5 result cases reachable in tests.
- Cycle test terminates within 1 second.
- WP-D can call `validate()` and `generate()` without importing any concrete OSM client.

## Progress Log

<!-- Append entries here -->
