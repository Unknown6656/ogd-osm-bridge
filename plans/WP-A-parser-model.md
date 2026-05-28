---
wp: A
title: Parser & Model
status: not_started
owner: unassigned
depends_on: [WP-0]
blocks: [WP-C]
started: null
completed: null
blocker: null
artifacts:
  - packages/osmpid-core/src/osmpid_core/model.py
  - packages/osmpid-core/src/osmpid_core/parser.py
  - packages/osmpid-core/tests/test_parser.py
---

# WP-A — Parser & Model

## Goal

Implement pure-Python parsing, serialization, and data classes for the OSMPID string. Zero I/O. No OSM client dependency. Strict adherence to the frozen EBNF from WP-0.

## Inputs

- `contracts/osmpid-grammar.ebnf` (from WP-0)
- SPECS §3.1, §3.3 (examples)

## Deliverables

- `model.py` — immutable dataclasses: `PersistentId`, `Tag`, `ElementType` enum.
- `parser.py` — `parse(s: str) -> PersistentId` and `serialize(pid: PersistentId) -> str`.
- Custom exception `MalformedOsmpidError` with offset/message.
- Tests: 100% line coverage on `parser.py`.

## Public API (contract for WP-C)

```python
from osmpid_core.model import PersistentId, Tag, ElementType
from osmpid_core.parser import parse, serialize, MalformedOsmpidError

pid: PersistentId = parse("node/2641352539@7?amenity=bar&building")
s: str = serialize(pid)
```

`PersistentId` fields:
- `element_type: ElementType`
- `element_id: int`
- `element_version: int`
- `latest_child_timestamp: datetime | None`  (UTC, tz-aware)
- `tags: tuple[Tag, ...]`  (immutable, order-preserving)

`Tag` fields:
- `key: str`  (decoded from URL-encoding)
- `value: str | None`

## Tasks

- [ ] Create `packages/osmpid-core/pyproject.toml` (PEP 621, name `osmpid-core`).
- [ ] Set up `ruff`, `mypy --strict`, `pytest`.
- [ ] Implement `model.py` with frozen dataclasses.
- [ ] Implement `parser.py`:
  - [ ] Tokenize on `/`, `@`, `;`, `?`, `&`, `=`.
  - [ ] URL-decode tag keys and values.
  - [ ] Validate ISO 8601 UTC timestamp (must end in `Z`).
  - [ ] Reject duplicate tag keys (or document accepted behavior in ADR).
- [ ] Implement `serialize()` — round-trips with `parse()`.
- [ ] Property-based tests with `hypothesis`: `parse(serialize(pid)) == pid`.
- [ ] Negative tests: every malformed example raises `MalformedOsmpidError` with a useful message.
- [ ] All examples from SPECS §3.3 parse successfully.
- [ ] Publish API surface in `__init__.py`.

## Acceptance Criteria

- `pytest --cov=osmpid_core.parser` shows ≥95% coverage.
- `mypy --strict` passes.
- All four SPECS §3.3 examples round-trip via `serialize(parse(x)) == x`.
- WP-C can import the package and use the API without changes.

## Progress Log

<!-- Append entries here -->
