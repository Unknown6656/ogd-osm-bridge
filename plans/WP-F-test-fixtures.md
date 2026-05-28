---
wp: F
title: Test Fixtures & Golden Data
status: done
owner: wp-f-agent
depends_on: [WP-0]
blocks: []
started: 2026-05-28T00:00:00Z
completed: 2026-05-28T00:00:00Z
blocker: null
artifacts:
  - tests/fixtures/osm/
  - tests/fixtures/osmpid-strings.jsonl
  - tests/fixtures/scenarios/
  - tests/shared/loaders.py
  - tests/integration/test_end_to_end.py.skeleton
  - scripts/refresh-fixtures.py
---

# WP-F — Test Fixtures & Golden Data

## Goal

Curate real-world OSM data snapshots plus matched OSMPID strings so every other WP has a single source of truth for tests. Also write end-to-end tests that exercise the full stack once M3 lands.

## Inputs

- `contracts/osmpid-grammar.ebnf`
- SPECS §3.3 (example IDs)

## Deliverables

- `tests/fixtures/osm/<element-type>-<id>.json` — captured Overpass / OSM API responses.
- `tests/fixtures/osmpid-strings.jsonl` — labeled valid + invalid OSMPID strings.
- `tests/fixtures/scenarios/` — multi-element scenarios (way with N nodes, relation with cycle, deleted element, etc.).
- `scripts/refresh-fixtures.py` — regenerate fixtures from live OSM, with timestamp pinning.
- `tests/integration/test_end_to_end.py` — runs service + UI against real fixtures.

## Fixture Catalogue (minimum)

| Scenario | Notes |
|---|---|
| Stable node | Used unchanged baseline. |
| Node with version bumped | Forces `version_changed`. |
| Node deleted | `visible=false`. |
| Way + 4 child nodes, all stable | Baseline. |
| Way + child node with newer timestamp | `child_changed`. |
| Way with tag removed | `tag_changed`. |
| Relation with way + node members | 2-level recursion. |
| Relation with relation member | 3-level recursion. |
| Relation cycle (A → B → A) | Must not hang. |
| Unknown id | `unknown` status. |
| Mid-update race (fetch element vs. children at different times) | Document expected behavior. |

## Tasks

- [x] Pick 10 stable real-world OSMPIDs (small enough to test, varied geometry).
- [~] Write `scripts/refresh-fixtures.py` — pulls from Overpass, pins by version+timestamp, writes JSON. *(Script written and syntactically validated; not executed against the live Overpass endpoint from this sandbox — no network. Run manually with `uv run scripts/refresh-fixtures.py` to refresh.)*
- [x] Record fixtures for the catalogue above (synthesize the "changed" / "deleted" / "cycle" variants by hand-editing copies).
- [x] Generate `osmpid-strings.jsonl` — 50+ valid, 30+ invalid (each tagged with expected error).
- [x] Cross-WP test helpers in `tests/shared/loaders.py`.
- [~] Integration test suite spinning up `osmpid-service` + Playwright against `osmpid-ui`. *(Skeleton committed as `tests/integration/test_end_to_end.py.skeleton`; renamed and activated at M3 when `osmpid-service` + `osmpid-ui` packages exist.)*
- [x] Document in `tests/README.md` how to refresh / add fixtures.

## Acceptance Criteria

- Every fixture has both the OSM JSON and the matching OSMPID string.
- WP-A, WP-B, WP-C, WP-D all consume from this fixture set (no per-WP duplicate data).
- `refresh-fixtures.py` is idempotent and produces a clean diff when re-run.
- E2E test runs in < 60 seconds in CI.

## Progress Log

<!-- Append entries here -->

### 2026-05-28T00:00:00Z — WP-F golden fixtures landed (wp-f-agent)

Curated the cross-WP fixture tree. All downstream WPs (A, B, C, D, E) MUST
consume from `tests/fixtures/` and `tests.shared.loaders` rather than
duplicating data.

**Fixture counts**

- `tests/fixtures/osm/` — 10 single-element Overpass-shaped payloads + 1 manifest:
  - `node-2641352539.json` (stable baseline)
  - `node-2641352539--v2-bumped.json` (version bump)
  - `node-deleted-example.json` (visible=false)
  - `way-with-children.json` (way + 4 child nodes, stable)
  - `way-child-bumped.json` (child node newer timestamp)
  - `way-tag-removed.json` (amenity tag dropped + version bump)
  - `relation-2level.json` (relation -> way + node)
  - `relation-3level.json` (relation -> relation -> way + nodes)
  - `relation-cycle.json` (A -> B -> A cycle)
  - `unknown-id.json` (empty Overpass `elements: []`)
- `tests/fixtures/scenarios/` — 3 multi-element before/after scenarios
  (`unchanged-roundtrip`, `tag-vs-version-conflict`, `mid-update-race`) +
  `README.md`.
- `tests/fixtures/osmpid-strings.jsonl` — 89 records total: **51 valid**
  (>=50 required) + **38 invalid** (>=30 required), each invalid record
  carries an `expected_error` token; the `duplicate-tag-key` case is
  marked `rejected_at: post-parse` since duplicate detection lives above
  the grammar.

**Helpers**

- `tests/shared/loaders.py` — stdlib-only loaders (`load_osm`,
  `load_scenario`, `valid_strings`, `invalid_strings`,
  `load_osmpid_strings`, `list_osm_fixtures`, `list_scenarios`,
  `expected_osmpid`).
- `scripts/refresh-fixtures.py` — uv inline-metadata script with `httpx`
  dependency, reads `tests/fixtures/osm/_manifest.json`, only refreshes
  real captures (synthetic variants protected), `_meta.refreshed_at`
  pinned per run, supports `--dry-run` and `--only`.
- `tests/integration/test_end_to_end.py.skeleton` — full e2e scaffold
  (service subprocess, Playwright session) parked behind a non-`.py`
  suffix so pytest does not collect; activates at M3.

**Verification**

- All 13 fixture JSON files parse with `json.load`.
- All 89 JSONL lines parse with `json.loads`.
- Every `_meta.expected_osmpid` (10 osm/) and every scenario
  `expected_validation_result.persistent_id` (3 scenarios/) matches the
  EBNF grammar regex.
- Every JSONL `valid: true` entry matches the grammar regex; every
  syntactically-`invalid` entry (rejected_at=parse) is rejected by it.
- `tests.shared.loaders` round-trips all fixtures successfully.
