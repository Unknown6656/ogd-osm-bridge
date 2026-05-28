# osmpid-ui

Web UI for the OGD-OSM Bridge. A small SvelteKit + TypeScript + Tailwind app
that lets a user paste an OSMPID, see the validation result, and (separately)
build a fresh OSMPID from raw OSM coordinates.

The UI is **uv-free** — Python is never required to develop, build, or test
this package. The contract it speaks is `contracts/openapi.yaml`
(frozen at v0.1.0); during WP-D's development we run a
[Prism](https://stoplight.io/open-source/prism) mock server against that file.

## Quick start

```bash
# 1. Install (Node 20+, pnpm 9+)
pnpm install

# 2. Regenerate the typed client from the frozen OpenAPI contract
pnpm run typegen

# 3a. Run dev server against the Prism mock (default)
pnpm run mock      # terminal 1 — mock API on http://localhost:4010
pnpm run dev       # terminal 2 — Vite on   http://localhost:5173

# 3b. Run dev server against the real service (once WP-D is up)
VITE_API_BASE=http://localhost:8000 pnpm run dev
```

The Vite app reads `VITE_API_BASE` from the environment; it defaults to
`http://localhost:4010` (Prism's default port).

## Available scripts

| Script | Purpose |
|---|---|
| `pnpm dev` | Vite dev server with HMR |
| `pnpm build` | Static bundle in `build/` (adapter-static) |
| `pnpm preview` | Serve the built bundle locally |
| `pnpm check` | `svelte-check` against the TS config |
| `pnpm lint` | ESLint (TS + Svelte) |
| `pnpm test:unit` | Vitest component tests |
| `pnpm test:e2e` | Playwright E2E (mocks API via `page.route()`) |
| `pnpm mock` | Prism mock of `contracts/openapi.yaml` on :4010 |
| `pnpm typegen` | Regenerate `src/lib/api.d.ts` from the OpenAPI |

## Layout

```
src/
  app.html              # HTML shell
  app.d.ts              # ambient + env types
  app.css               # Tailwind layer entry
  lib/
    api.ts              # typed fetch client (`validate`, `generate`, `health`)
    api.d.ts            # GENERATED — do not edit (regen via `pnpm typegen`)
    components/
      ValidationResult.svelte
      StatusBadge.svelte
      CopyButton.svelte
  routes/
    +layout.svelte      # nav + footer
    +layout.ts          # static-adapter config (prerender + SPA fallback)
    +page.svelte        # /        — validate form
    generate/
      +page.svelte      # /generate — build a new OSMPID
static/
  favicon.svg
tests/
  unit/                 # Vitest + @testing-library/svelte
  e2e/                  # Playwright; uses `page.route()` to mock the API
```

## Output

`pnpm build` writes a fully static bundle to `build/`. It can be deployed to
any CDN (S3 + CloudFront, GitHub Pages, Cloudflare Pages, etc.) — no Node
runtime is required.

## Contract source of truth

All types in `src/lib/api.d.ts` are derived from `contracts/openapi.yaml`.
**Never edit `api.d.ts` by hand** — re-run `pnpm typegen` after any
contract update. Naming follows `contracts/CHANGELOG.md`:

- `persistent_id` (not `permanent_id`)
- `status` ∈ `unchanged | changed | deleted | unknown | malformed`
- `changed_reason` is an object of three booleans
  (`version_changed`, `child_changed`, `tag_changed`)
