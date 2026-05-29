# AGENTS.md — Repo Root

Brief for AI agents and contributors landing in this repository.

## What This Is

An OSM Persistent ID (OSMPID) service + library. Given an `OSMPID` string referencing an OSM element + version + (optional) child timestamp + (optional) tags, decide whether it still matches current OSM state. Spec: [`docs/OSMPID_SPECIFICATION`](./docs/OSMPID_SPECIFICATION). Overview: [`docs/README.md`](./docs/README.md).

## Layout

```
contracts/                  Frozen OpenAPI + EBNF grammar — single source of truth.
osmpid-core/                Pure Python library (parser, model, osm_client, validator, generator).
osmpid-service/             FastAPI HTTP wrapper.
osmpid-observability/       structlog + prometheus + OTel + instrument(app, ...).
osmpid-ui/                  SvelteKit + TypeScript web UI.
plans/                      Work-package plans with frontmatter state tracking. Start here for tasks.
docs/                       README-adjacent docs, ADRs, runbook, dashboards.
tests/                      Cross-package golden fixtures + integration skeleton.
scripts/                    One-off scripts (e.g., refresh-fixtures.py).
```

Each package has its own `AGENTS.md` with package-specific conventions. Read it before editing that package.

## Tooling

- **Python:** uv workspace. All commands run from the repo root via `uv run --package <name> ...`.
- **Node/UI:** pnpm. Currently paused (`osmpid-ui/` is untracked scaffolding).
- **Lint:** ruff (line-length 100, target py311). **Types:** mypy --strict.
- **Tests:** pytest. Coverage gates enforced per package.
- **Pre-commit:** `.pre-commit-config.yaml` covers ruff + prettier + basics.

## Conventions

- **Contract-first.** `contracts/openapi.yaml` and `contracts/osmpid-grammar.ebnf` are frozen. Changing them needs a CHANGELOG entry and sign-off from each downstream package's reviewer (see [`contracts/CHANGELOG.md`](./contracts/CHANGELOG.md)).
- **Hexagonal core.** `osmpid-core` has zero I/O at module boundaries; the `OsmClient` Protocol is the only seam. Service-side code injects concrete clients via DI.
- **One repo, three release cadences.** Each package is independently versioned and tagged (`core-vX.Y.Z`, `service-vX.Y.Z`, `observability-vX.Y.Z` — see `.github/workflows/release.yml`).
- **Test fixtures live in `tests/fixtures/`**, not per-package. Drive cross-WP tests through `tests/shared/loaders.py`.
- **Commits:** conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`, `merge:`). Co-author tag is added by the local Claude Code config.
- **Branches:** feature branches off `main`, named `wp-<id>-<short>` or `feat/<scope>`. Don't commit to `main` directly.

## How to Verify Everything

```bash
uv sync
uv run --package osmpid-core ruff check osmpid-core osmpid-service osmpid-observability
uv run --package osmpid-core mypy --strict osmpid-core/src osmpid-service/src osmpid-observability/src
uv run --package osmpid-core pytest osmpid-core --cov=osmpid_core --cov-fail-under=92
uv run --package osmpid-service pytest osmpid-service --cov=osmpid_service --cov-fail-under=80
uv run --package osmpid-observability pytest osmpid-observability --cov=osmpid_observability --cov-fail-under=85
```

All five must pass before any PR is mergeable.

## Picking Up Work

Tasks are tracked as work packages in [`plans/`](./plans/README.md). Each `WP-*.md` has frontmatter (`status`, `depends_on`, `blocks`) and a checklist. Pick a WP whose `status: not_started` and whose `depends_on` are all `done`. Flip frontmatter as you go.

## Don't

- Don't edit `main` directly. Don't push without explicit ask.
- Don't add backwards-compatibility shims, feature flags, or scaffolding for hypothetical futures.
- Don't introduce a new dependency without checking it's not already in the workspace.
- Don't duplicate test fixtures — extend `tests/fixtures/` and load via `tests/shared/loaders.py`.
- Don't bypass the `OsmClient` Protocol in core code by importing `OverpassClient` directly outside of `deps.py`.
- Don't change frozen contracts without a CHANGELOG entry and downstream sign-off.
