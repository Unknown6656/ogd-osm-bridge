---
wp: E
title: Web UI
status: not_started
owner: unassigned
depends_on: [WP-0]
blocks: []
started: null
completed: null
blocker: null
artifacts:
  - packages/osmpid-ui/src/
  - packages/osmpid-ui/package.json
---

# WP-E — Web UI

## Goal

Minimal web UI letting a user paste an OSMPID, see the validation result, and (if changed) generate a new one. Develops against a mock server backed by `contracts/openapi.yaml` until M4.

## Inputs

- `contracts/openapi.yaml` (frozen by WP-0)
- Wireframe (to be sketched in this WP)

## Tech Stack Decision

Default: **SvelteKit + TypeScript + Tailwind** — small bundle, no SPA-overhead, good DX. Revisit in ADR if team has stronger preference (React / HTMX).

## Deliverables

- SvelteKit app under `packages/osmpid-ui/`.
- Pages: `/` (validate form), `/generate` (build new OSMPID).
- Typed API client generated from `openapi.yaml`.
- E2E tests with Playwright.
- Static-bundle build artifact servable from any CDN.

## UI Surface

- **Validate page**:
  - Single text input for OSMPID.
  - Submit button → POSTs to `/validate`.
  - Result panel with color coding:
    - green: unchanged
    - yellow: changed (show diff: old vs new OSMPID, reason badges)
    - red: deleted / unknown
    - gray: malformed
  - "Open in OpenStreetMap" link when result is unchanged.
- **Generate page**:
  - Type selector (node/way/relation), id input, optional tags.
  - "Generate" → shows resulting OSMPID with copy-to-clipboard.

## Tasks

- [ ] Scaffold SvelteKit + TypeScript + Tailwind.
- [ ] Wire `openapi-typescript` to generate `src/lib/api.d.ts` from `contracts/openapi.yaml`.
- [ ] Set up Prism mock server (`prism mock contracts/openapi.yaml`) for dev.
- [ ] Build validate page with form + result component.
- [ ] Build generate page.
- [ ] Component tests (Vitest).
- [ ] Playwright E2E covering all five result states (using mock responses).
- [ ] Accessibility audit: `axe` clean.
- [ ] Build outputs static files to `packages/osmpid-ui/build/`.

## Acceptance Criteria

- All five SPECS §5 result states render correctly.
- Lighthouse score ≥ 90 on Performance, Accessibility.
- Bundle size < 100 KB gzipped.
- Works against both mock server and real WP-D service with no code change (only `VITE_API_BASE` env var).

## Progress Log

<!-- Append entries here -->
