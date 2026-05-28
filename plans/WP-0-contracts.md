---
wp: "0"
title: Contracts Lockdown (OpenAPI + EBNF)
status: done
owner: wp-0-agent
depends_on: []
blocks: [WP-A, WP-B, WP-C, WP-D, WP-E, WP-F]
started: 2026-05-28T14:32:55Z
completed: 2026-05-28T14:42:55Z
blocker: null
artifacts:
  - contracts/openapi.yaml
  - contracts/osmpid-grammar.ebnf
  - contracts/CHANGELOG.md
---

# WP-0 — Contracts Lockdown

## Goal

Freeze the two shared artifacts that every other WP depends on:

1. **OpenAPI spec** for the HTTP service (§6 of SPECS).
2. **EBNF grammar** for the OSMPID string (§3.1 of SPECS).

These are the only cross-WP coupling points. Once frozen, all other streams proceed independently against contracts and mocks.

## Inputs

- `SPECS.md` §3.1 (Data Structure / Grammar)
- `SPECS.md` §5 (Core Capabilities)
- `SPECS.md` §6 (Service endpoints, response bodies)

## Deliverables

- `contracts/openapi.yaml` — validated against OpenAPI 3.1 schema.
- `contracts/osmpid-grammar.ebnf` — formal grammar, parser-generator-ready.
- `contracts/CHANGELOG.md` — versioned record of contract changes.

## Tasks

- [x] Extract grammar from SPECS §3.1, formalize as EBNF.
- [x] Resolve ambiguity in SPECS §3.1: separator between `latest_child_timestamp` and `tags` is `?` in grammar but `;` in §6 example — pick one, document in CHANGELOG.
- [x] Resolve `changed_reason` schema mismatch (object in §6 JSON example vs. string enum in §6 prose) — pick one.
- [x] Resolve `permanent_id` vs `persistent_id` naming (§6 JSON uses `permanent_id`) — align with spec terminology.
- [x] Write `contracts/openapi.yaml` with paths: `/validate`, `/generate`, `/healthz`.
- [x] Define response schemas: `ValidationResult`, `ChangedReason`, `ErrorResponse`.
- [x] Define status enum: `unchanged | changed | deleted | unknown | malformed`.
- [x] Lint OpenAPI with `redocly lint` or `spectral`.
- [x] Generate sample server + client stubs to confirm spec is implementable.
- [x] Tag contracts as `v0.1.0`.

## Acceptance Criteria

- OpenAPI spec passes `spectral lint` with zero errors.
- EBNF parses all examples from SPECS §3.3 and rejects malformed strings.
- A reviewer from each downstream WP (A, D, E) has signed off in `contracts/CHANGELOG.md`.

## Progress Log

<!-- Append entries here. Format: `YYYY-MM-DDTHH:MMZ — <agent> — <what happened>` -->
2026-05-28T14:42Z — wp-0-agent — completed contracts v0.1.0, see contracts/CHANGELOG.md for decisions
