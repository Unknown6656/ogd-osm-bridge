---
wp: A
title: Parser & Model
status: done
owner: wp-a-agent
depends_on: [WP-0]
blocks: [WP-C]
started: 2026-05-28T16:50:00Z
completed: 2026-05-28T17:05:00Z
blocker: null
artifacts:
  - packages/osmpid-core/pyproject.toml
  - packages/osmpid-core/README.md
  - packages/osmpid-core/src/osmpid_core/__init__.py
  - packages/osmpid-core/src/osmpid_core/model.py
  - packages/osmpid-core/src/osmpid_core/parser.py
  - packages/osmpid-core/src/osmpid_core/py.typed
  - packages/osmpid-core/tests/test_model.py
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

- [x] Create `packages/osmpid-core/pyproject.toml` (PEP 621, name `osmpid-core`).
- [x] Set up `ruff`, `mypy --strict`, `pytest` (via shared root config).
- [x] Implement `model.py` with frozen dataclasses.
- [x] Implement `parser.py`:
  - [x] Tokenize on `/`, `@`, `;`, `?`, `&`, `=`.
  - [x] URL-decode tag keys and values.
  - [x] Validate ISO 8601 UTC timestamp (must end in `Z`).
  - [x] Reject duplicate tag keys (documented in parser docstring).
- [x] Implement `serialize()` — round-trips with `parse()`.
- [x] Property-based tests with `hypothesis`: `parse(serialize(pid)) == pid`.
- [x] Negative tests: every malformed example raises `MalformedOsmpidError` with a useful message.
- [x] All examples from SPECS §3.3 parse successfully.
- [x] Publish API surface in `__init__.py`.

## Acceptance Criteria

- `pytest --cov=osmpid_core.parser` shows ≥95% coverage.
- `mypy --strict` passes.
- All four SPECS §3.3 examples round-trip via `serialize(parse(x)) == x`.
- WP-C can import the package and use the API without changes.

## Progress Log

<!-- Append entries here -->

### 2026-05-28 — wp-a-agent

Scaffolded `packages/osmpid-core` with PEP 621 metadata, hatchling backend,
and the public API surface (`ElementType`, `Tag`, `PersistentId`,
`MalformedOsmpidError`, `parse`, `serialize`) re-exported via the package
`__init__.py`. Tests use `hypothesis` (declared under
`[project.optional-dependencies].test`) for round-trip property checks.

Verification (all from repo root):

- `uv sync` — succeeded under uv 0.9.15 with CPython 3.14.1.
- `uv run --package osmpid-core ruff check packages/osmpid-core` — clean.
- `uv run --package osmpid-core mypy --strict packages/osmpid-core/src` — clean
  (3 source files, no issues).
- `uv run --package osmpid-core pytest packages/osmpid-core --cov=osmpid_core.parser --cov-fail-under=95`
  — **91 tests pass**, **100% coverage on `parser.py`** (also 100% on
  `model.py` and `__init__.py`).

Notes for downstream WPs:

- Duplicate tag keys (after URL-decoding) are rejected by the parser; the
  decision is documented in the module-level docstring of `parser.py`.
- `serialize()` widens the percent-encoding `safe` set to include `:` so
  OSM keys like `addr:city` remain human-readable on the wire (still
  grammar-compliant — `:` is in the EBNF unreserved class).
- `MalformedOsmpidError` carries an `offset` attribute (int | None) for
  callers that want to underline the error location.
