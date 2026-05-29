# AGENTS.md — `osmpid-core`

Pure-Python library for OSMPID parsing, validation, and generation. No I/O at module boundaries — the only seam to the outside world is the `OsmClient` Protocol.

## Public API

Everything below is re-exported from `osmpid_core`. Don't add new names without bumping `__all__` in `__init__.py`.

```python
from osmpid_core import (
    # Model
    ElementType, Tag, PersistentId,
    ValidationStatus, ChangedReason, ValidationResult,

    # Parsing
    parse, serialize, MalformedOsmpidError,

    # OSM client abstraction
    OsmClient, OsmElement,
    FakeOsmClient, OverpassClient, OsmApiClient,

    # Core logic
    validate, generate,
    is_version_changed, is_child_changed, tags_match, latest_child_timestamp,
)
```

## Layout

```
src/osmpid_core/
  model.py             Frozen, slotted dataclasses + enums. Validation in __post_init__.
  parser.py            parse() / serialize(). Strict grammar adherence. URL-encoding here only.
  compare.py           Pure helpers. No I/O. Used by validator.py.
  validator.py         validate(pid, client) — SPECS §4 algorithm.
  generator.py         generate(type, id, client, tags=None) — inverse of validate.
  osm_client/
    base.py            OsmClient Protocol, OsmElement dataclass.
    fake.py            FakeOsmClient — for tests. Loads fixtures from tests/fixtures/osm/.
    overpass.py        Primary client. Sync httpx. Batched recursion via `>;` / `>>;`.
    osm_api.py         Fallback client against api.openstreetmap.org/api/0.6.

tests/
  test_model.py        Model invariants.
  test_parser.py       Hypothesis property tests + all SPECS §3.3 examples.
  test_compare.py      Pure helper unit tests.
  test_validator.py    5-status matrix driven by tests/fixtures/osm/.
  test_generator.py    Round-trip property: validate(generate(...)).status == unchanged.
  test_osm_client_fake.py     Fixture-driven Protocol conformance.
  test_osm_client_overpass.py respx-mocked httpx, 429/504 backoff.
```

## Conventions

- **Runtime deps: `httpx`, `pydantic`.** No FastAPI, no SQLAlchemy. Anything heavier goes in another package.
- **All models are `@pydantic.dataclasses.dataclass(frozen=True, config=ConfigDict(strict=True))`.** Field constraints go on `Annotated[..., Field(...)]` (see `PositiveInt`, `NonEmptyStr` in `model.py`). Use `@field_validator` only for rules pydantic can't express directly (e.g. tz-aware UTC). If you can't make it frozen, justify in a code comment.
- **Timestamps are tz-aware UTC** (`datetime` with `tzinfo=UTC`). Naive datetimes are rejected at construction.
- **Tag-value semantics in `parse`:** `key` without `=` → `Tag(key, value=None)`. `key=` (empty after `=`) is also `value=None`. `key=foo` → `Tag(key, value="foo")`. URL-decode both sides.
- **Tag serialization:** widen `safe` set to include `:` so OSM keys like `addr:city` stay readable.
- **Duplicate tag keys are rejected by `parse`.** Documented in `parser.py` docstring.
- **Grammar separator before tags is `?`** (not `;`). See `contracts/CHANGELOG.md` v0.1.0 decision.
- **OsmClient is a Protocol, not an ABC.** Use `@runtime_checkable` so callers can `isinstance` check the Fake.
- **`get_element` returns `None` for unknown ids**, but returns `OsmElement(visible=False, ...)` for deleted elements — these are distinct cases per SPECS §5.
- **Cycle protection** in validator and OsmApiClient is keyed on `(ElementType, int)` tuples. Don't change the key shape without updating both.

## How to Run

From repo root (NOT this directory):

```bash
uv sync
uv run --package osmpid-core ruff check osmpid-core
uv run --package osmpid-core mypy --strict osmpid-core/src
uv run --package osmpid-core pytest osmpid-core --cov=osmpid_core --cov-fail-under=92
```

Single test:
```bash
uv run --package osmpid-core pytest osmpid-core/tests/test_validator.py::test_node_unchanged -v
```

Build wheel:
```bash
uv build --package osmpid-core
```

## Common Tasks

| Task | Files to touch | Notes |
|---|---|---|
| Add a new tag-matching mode | `compare.py::tags_match` + tests | Don't change `Tag` shape — it's frozen contract. |
| Add a new OSM backend | `osm_client/<name>.py` + `__init__.py` | Must satisfy the Protocol. Add a respx test. |
| Speed up Overpass | `overpass.py` query string | Profile first. Recursion is already batched. |
| Add a new ValidationStatus | `model.py` enum + `validator.py` + tests + `contracts/openapi.yaml` | Coordinate with service WP — this is a contract change. |
| Tighten parser | `parser.py` + add to invalid corpus in `tests/fixtures/osmpid-strings.jsonl` | Run hypothesis tests to catch regressions. |

## Gotchas

- **`hypothesis` is a test-only dep**, in `[project.optional-dependencies].test`. Don't import it from `src/`.
- **`respx` mocks httpx clients globally per test.** If you spin up an `httpx.Client` outside the patched context, the request escapes.
- **The fixture corpus at `tests/fixtures/osm/` is the source of truth.** If a test needs new data, add a fixture there — don't inline JSON in the test.
- **Property-based round-trip for `parse(serialize(x)) == x`:** if a new field on `PersistentId` doesn't round-trip, the property test will surface it across hundreds of generated examples.
- **`mypy --strict` is enforced.** `# type: ignore` needs a code (e.g., `# type: ignore[arg-type]`) or it triggers `unused-ignore`.
- **OSM API 0.6 doesn't have recursion.** `OsmApiClient.get_children` does BFS with N calls. For relations, prefer `OverpassClient`.

## Don't

- Don't add I/O to `parser.py`, `compare.py`, `validator.py`, `generator.py`. They must remain pure.
- Don't import from `osmpid_service` or `osmpid_observability` here. This package is downstream of nothing.
- Don't widen the grammar without updating `contracts/osmpid-grammar.ebnf` + `CHANGELOG.md` first.
- Don't reach for an async API. v1 is sync-only — keep it that way until there's a concrete reason.
