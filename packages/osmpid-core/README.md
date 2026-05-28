# osmpid-core

Core library for OSM Persistent IDs (OSMPID): parsing, validation, generation.

This package is the canonical, pure-Python implementation of the OSMPID
string format defined in `contracts/osmpid-grammar.ebnf` (frozen as part of
contracts v0.1.0). It contains **no I/O** and pulls in **no third-party
runtime dependencies**.

## Public API

```python
from osmpid_core import (
    ElementType,
    PersistentId,
    Tag,
    MalformedOsmpidError,
    parse,
    serialize,
)

pid = parse("node/2641352539@7?amenity=bar&building")
# PersistentId(element_type=ElementType.NODE, element_id=2641352539, ...)

s = serialize(pid)
# "node/2641352539@7?amenity=bar&building"
```

## Design highlights

- `PersistentId` and `Tag` are frozen, slotted dataclasses — hashable and
  cheap to share across threads.
- `parse()` enforces every grammar rule strictly; deviations raise
  `MalformedOsmpidError` with an `offset` pointing at the failure site.
- Timestamps must use the trailing `Z` form (`YYYY-MM-DDTHH:MM:SSZ`).
  Offsets like `+00:00` are rejected even though they denote UTC.
- Duplicate tag keys (after URL-decoding) are rejected.
- `parse(serialize(pid)) == pid` for every valid `PersistentId`
  (round-trip property, verified by Hypothesis).

## Development

All commands are run from the **repository root** via `uv`, which resolves
the workspace defined in the root `pyproject.toml`.

```bash
# Install workspace and dev tooling.
uv sync

# Lint.
uv run --package osmpid-core ruff check packages/osmpid-core

# Type-check (strict).
uv run --package osmpid-core mypy --strict packages/osmpid-core/src

# Test with coverage gate (>=95% on parser.py).
uv run --package osmpid-core pytest packages/osmpid-core \
    --cov=osmpid_core.parser --cov-fail-under=95
```

To run a single test file:

```bash
uv run --package osmpid-core pytest packages/osmpid-core/tests/test_parser.py -v
```

## Layout

```
packages/osmpid-core/
├── pyproject.toml          # PEP 621 metadata, hatchling backend
├── README.md
├── src/osmpid_core/
│   ├── __init__.py         # public API re-exports + __version__
│   ├── py.typed            # PEP 561 marker
│   ├── model.py            # PersistentId, Tag, ElementType
│   └── parser.py           # parse / serialize / MalformedOsmpidError
└── tests/
    ├── __init__.py
    ├── test_model.py
    └── test_parser.py
```
