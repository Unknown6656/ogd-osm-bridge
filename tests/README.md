# Test fixtures and shared helpers (WP-F)

This tree is the **single source of truth** for OSM payloads, OSMPID
strings and multi-element scenarios consumed by every other work package:

```
tests/
├── fixtures/
│   ├── osm/               Overpass-shaped single-element payloads
│   │   └── _manifest.json (catalog for scripts/refresh-fixtures.py)
│   ├── scenarios/         Multi-element before/after scenarios
│   └── osmpid-strings.jsonl   50+ valid + 30+ invalid labeled strings
├── shared/                stdlib-only loaders (importable from any WP)
└── integration/           E2E test skeleton (activated at M3)
```

No work package should duplicate fixture JSON into its own
`packages/<pkg>/tests/` tree. Import via the shared loaders instead.

## Quick start

```python
from tests.shared import (
    load_osm, valid_strings, invalid_strings, load_scenario,
)

payload  = load_osm("node-2641352539")
assert payload["_meta"]["expected_osmpid"] == "node/2641352539@7?amenity=bar"

for osmpid in valid_strings():
    assert parser.parse(osmpid) is not None

for osmpid, expected_error in invalid_strings():
    with pytest.raises(ParseError) as exc_info:
        parser.parse(osmpid)
    assert exc_info.value.code == expected_error
```

## Fixture conventions

Every `osm/*.json` file has a `_meta` block declaring at minimum:

| Field                       | Required | Meaning                                                                  |
| --------------------------- | -------- | ------------------------------------------------------------------------ |
| `scenario`                  | yes      | Short stable slug used to look up the fixture in test parametrisation.   |
| `description`               | yes      | One-sentence human summary.                                              |
| `expected_osmpid`           | yes      | The canonical OSMPID for this state. MUST satisfy the EBNF grammar.      |
| `expected_status`           | yes      | One of `unchanged`, `changed`, `deleted`, `unknown`, `malformed`.        |
| `expected_changed_reason`   | when     | Required when `expected_status == "changed"`. Object of three booleans.  |
| `baseline_fixture`          | when     | Cross-reference to the unchanged fixture this variant should be diffed against. |
| `handcrafted`               | yes      | `true` for synthetic / hand-edited variants; `false` for live captures.  |
| `source`                    | yes      | `overpass-api.de` or `synthetic-*`.                                      |
| `refreshed_at`              | yes      | ISO 8601 UTC timestamp last set by the refresh script (or `null`).       |

Files whose filename matches `*--<variant>.json` or `*-deleted*`,
`*-cycle*`, `*-bumped*`, `*-removed*` are **synthetic** and the refresh
script will not touch them.

## Refreshing fixtures from live OSM

```bash
uv run scripts/refresh-fixtures.py --dry-run    # preview
uv run scripts/refresh-fixtures.py              # write
```

The script reads `tests/fixtures/osm/_manifest.json` and re-pulls each
`(type, id)` from Overpass. It is **idempotent** apart from the
`_meta.refreshed_at` line, which is bumped on every run. Synthetic
variants and hand-edited scenarios are never touched.

## Adding new fixtures

1. **Real OSM capture?** Add a row to `osm/_manifest.json`, run the
   refresh script, then add a `_meta.description` + `_meta.expected_osmpid`
   + `_meta.expected_status` by hand.
2. **Hand-crafted variant?** Copy an existing baseline, rename to
   `<base>--<variant>.json`, edit the fields you need to diverge, and set
   `_meta.handcrafted = true` plus
   `_meta.source = "synthetic-edit-of-<base>"`.
3. **Multi-element scenario?** Add a new file under `scenarios/` with
   `stored_osmpid`, `current_osm`, and `expected_validation_result`
   blocks. Document it in `scenarios/README.md`.
4. **OSMPID string?** Append a JSONL line to `osmpid-strings.jsonl`.
   For invalid examples, set `valid: false` AND `expected_error: "<token>"`.

After any addition, verify::

    uv run --no-project python -m json.tool tests/fixtures/osm/*.json > /dev/null
    uv run --no-project python -c "from tests.shared.loaders import load_osmpid_strings; load_osmpid_strings()"

## See also

- `plans/WP-F-test-fixtures.md` — work-package brief.
- `contracts/osmpid-grammar.ebnf` — grammar each `expected_osmpid` must satisfy.
- `contracts/CHANGELOG.md` — naming + shape decisions.
- `SPECS.md` §3.3 — the canonical example OSMPIDs.
