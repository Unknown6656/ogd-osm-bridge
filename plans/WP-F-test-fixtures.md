---
wp: F
title: Test Fixtures & Golden Data
status: not_started
owner: unassigned
depends_on: [WP-0]
blocks: []
started: null
completed: null
blocker: null
artifacts:
  - tests/fixtures/osm/
  - tests/fixtures/osmpid-strings.jsonl
  - tests/integration/test_end_to_end.py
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

- [ ] Pick 10 stable real-world OSMPIDs (small enough to test, varied geometry).
- [ ] Write `scripts/refresh-fixtures.py` — pulls from Overpass, pins by version+timestamp, writes JSON.
- [ ] Record fixtures for the catalogue above (synthesize the "changed" / "deleted" / "cycle" variants by hand-editing copies).
- [ ] Generate `osmpid-strings.jsonl` — 50+ valid, 30+ invalid (each tagged with expected error).
- [ ] Cross-WP test helpers in `tests/shared/loaders.py`.
- [ ] Integration test suite spinning up `osmpid-service` + Playwright against `osmpid-ui`.
- [ ] Document in `tests/README.md` how to refresh / add fixtures.

## Acceptance Criteria

- Every fixture has both the OSM JSON and the matching OSMPID string.
- WP-A, WP-B, WP-C, WP-D all consume from this fixture set (no per-WP duplicate data).
- `refresh-fixtures.py` is idempotent and produces a clean diff when re-run.
- E2E test runs in < 60 seconds in CI.

## Progress Log

<!-- Append entries here -->
