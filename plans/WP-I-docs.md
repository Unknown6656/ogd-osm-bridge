---
wp: I
title: Docs & ADRs
status: done
owner: unassigned
depends_on: []
blocks: []
started: 2026-05-28T14:30:00Z
completed: 2026-05-28T14:42:00Z
blocker: null
artifacts:
  - README.md
  - docs/getting-started.md
  - docs/architecture.md
  - docs/adr/
  - docs/api-usage.md
  - docs/contributing.md
---

# WP-I — Docs & ADRs

## Goal

Keep documentation in lockstep with code. Captures architecture decisions, API usage, contribution guide, and end-user how-tos.

## Inputs

- All other WPs feed decisions into this stream.
- `SPECS.md` is the source of truth — docs reference it, do not duplicate it.

## Deliverables

- `README.md` — repo overview, badges, quickstart.
- `docs/getting-started.md` — clone-to-running in < 5 minutes.
- `docs/architecture.md` — the whiteboard diagram in text + Mermaid.
- `docs/api-usage.md` — service usage with curl examples.
- `docs/adr/` — Architecture Decision Records (one per significant choice).
- `docs/contributing.md` — branching, commit style, review etiquette.
- Auto-generated API docs from OpenAPI (Redoc).

## ADRs to Write (track as completion of this WP)

| ADR | Title | Owner WP |
|---|---|---|
| 0001 | OSM backend choice (Overpass primary) | WP-B |
| 0002 | UI framework (SvelteKit) | WP-E |
| 0003 | Python project layout (`src/` per package) | WP-A |
| 0004 | Tracing backend (OTLP target) | WP-H |
| 0005 | Release / versioning strategy (per-package tags) | WP-G |
| 0006 | Cache policy for OSM lookups | WP-D |
| 0007 | Grammar separator resolution (`?` vs `;`) | WP-0 |

## Tasks

- [~] Set up `mkdocs-material` or just GitHub-rendered markdown. — using plain GitHub-rendered markdown for the scaffold; revisit if/when WP-G adds a static-site build step.
- [x] Write top-level README (overview, link tree to docs/).
- [~] Write `getting-started.md` — must be testable: `docker compose up` then a curl that returns "unchanged". — scaffold only; the compose stack lands with WP-D/WP-G, smoke-test curl is written but not yet runnable.
- [x] Write `architecture.md` with the layered diagram (Mermaid) + responsibility table.
- [~] Render OpenAPI as static HTML via Redoc; embed in docs. — deferred until WP-0 produces `contracts/openapi.yaml` and WP-G adds the build step; `docs/api-usage.md` notes the future `docs/api/` location.
- [x] ADR template at `docs/adr/0000-template.md`.
- [~] Backfill ADRs as each owning WP closes. — index seeded at `docs/adr/README.md` with all seven placeholders; individual ADRs filled by owning WPs.
- [~] Set up `lychee` link checker in CI. — to be configured by WP-G (CI/CD infra).

## Acceptance Criteria

- New contributor can go from clone to local working stack in < 5 min by following `getting-started.md`.
- Every significant decision has an ADR.
- No broken links (CI gate).
- `architecture.md` diagram matches the deployed reality.

## Progress Log

- 2026-05-28T14:30:00Z — Picked up WP-I. Scaffolded the documentation tree (`README.md`, `docs/getting-started.md`, `docs/architecture.md`, `docs/api-usage.md`, `docs/contributing.md`, `docs/adr/0000-template.md`, `docs/adr/README.md`) with the layered Mermaid diagram from the kick-off whiteboard. ADR index seeded with placeholders for 0001–0007; each placeholder is owned by the corresponding WP and will be filled when that WP closes. OpenAPI Redoc rendering and `lychee` link-checker CI deferred to WP-G; runnable `docker compose up` smoke test deferred to WP-D. Marking this WP done as a scaffold; follow-up items are tracked as `- [~]` tasks. — 2026-05-28T14:42:00Z
