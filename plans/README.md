# Implementation Plans — Index

This directory holds one plan per parallelizable work package. Each plan is a self-contained brief an AI agent (or human) can pick up, execute, and update state on.

## How an AI Agent Uses These Files

1. **Pick a WP** whose `status: not_started` and whose `depends_on` are all `done`.
2. Read the WP file end-to-end before acting.
3. Set the frontmatter `status: in_progress`, fill in `started`, and append a "Progress Log" entry.
4. Work through the **Tasks** checklist; tick boxes (`- [x]`) as each completes.
5. On a blocker, set `status: blocked`, add a `blocker:` field, log the reason.
6. When all tasks pass **Acceptance Criteria**, set `status: review`. After verification → `status: done`, fill `completed`.
7. **Never edit another WP's frontmatter**, except to update `blocks` reverse links when needed.

## State Schema (frontmatter)

```yaml
wp: A                            # work package id
title: Parser & Model
status: not_started              # not_started | in_progress | blocked | review | done
owner: unassigned                # agent or human handle
depends_on: [WP-0]               # WP ids that must be `done` first
blocks: [WP-C]                   # WPs that wait on this
started: null                    # ISO 8601 UTC when picked up
completed: null                  # ISO 8601 UTC when done
blocker: null                    # short reason if status=blocked
artifacts: []                    # paths produced by this WP
```

## Status Overview

| WP | Title | Status | Depends on | Blocks |
|---|---|---|---|---|
| [WP-0](./WP-0-contracts.md) | Contracts lockdown (OpenAPI + EBNF) | done | — | A,B,C,D,E,F |
| [WP-A](./WP-A-parser-model.md) | Parser & Model | done | WP-0 | WP-C |
| [WP-B](./WP-B-osm-client.md) | OSM Client (Data Query Services) | done | WP-0 | WP-C |
| [WP-C](./WP-C-validator-generator.md) | Core Validator / Generator | done | WP-A, WP-B | WP-D |
| [WP-D](./WP-D-http-service.md) | HTTP Service | done | WP-0, WP-C (M3) | WP-E |
| [WP-E](./WP-E-ui.md) | Web UI | paused | WP-D | — |
| [WP-F](./WP-F-test-fixtures.md) | Test fixtures & golden data | done | WP-0 | — |
| [WP-G](./WP-G-cicd-infra.md) | CI/CD, Docker, packaging | done | — | — |
| [WP-H](./WP-H-observability.md) | Observability | done | — | WP-D (M3) |
| [WP-I](./WP-I-docs.md) | Docs & ADRs | done | — | — |

> **M3 (2026-05-28)** — WP-D swapped the in-package mock for `osmpid_core`
> and wired `osmpid_observability.instrument(app, …)`. All WPs except WP-E
> (paused) are `done`.

## Parallel-Execution Map

```
                ┌──────────────────────────────┐
                │  WP-0 Contracts (DAY 1)       │
                └──────────────────────────────┘
                          │
       ┌──────────┬───────┴────────┬───────────┬─────────┐
       ▼          ▼                ▼           ▼         ▼
     WP-A       WP-B             WP-D        WP-E      WP-F
   Parser    OSM Client         Service       UI     Fixtures
     │         │                  │
     └────┬────┘                  │
          ▼                       │
        WP-C  ─────────────► (replaces mock)
     Validator
       /Generator

WP-G (CI/CD), WP-H (Observability), WP-I (Docs) run independently throughout.
```

## Integration Milestones (sequential)

1. **M1**: WP-0 done → all parallel streams unblocked.
2. **M2**: WP-A + WP-B done → WP-C swaps stubs for real implementations.
3. **M3**: WP-C done → WP-D swaps mock core for real core.
4. **M4**: WP-D done → WP-E swaps mock server for real service.
5. **M5**: WP-F end-to-end tests pass against real OSM data.
