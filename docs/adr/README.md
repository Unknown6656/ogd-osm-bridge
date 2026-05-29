# Architecture Decision Records

We follow the [Michael Nygard ADR format](https://github.com/joelparkerhenderson/architecture-decision-record/blob/main/locales/en/templates/decision-record-template-by-michael-nygard/index.md). Each record captures one significant decision: context, decision, consequences. ADRs are append-only; supersede rather than rewrite.

## Workflow

1. Copy [`0000-template.md`](./0000-template.md) to `NNNN-short-title.md`, using the next free number.
2. Open with `## Status: Proposed`.
3. Reference the ADR from the relevant code or doc page.
4. Once merged and adopted, flip status to `Accepted` with the date.

## Index

| ADR | Title | Status | Owning WP |
|---|---|---|---|
| [0001](./0001-osm-backend-choice.md) | OSM backend choice (Overpass primary) | Accepted — 2026-05-28 | WP-B |
| [0002](./0000-template.md) | UI framework (SvelteKit) | to be written | WP-E |
| [0003](./0000-template.md) | Python project layout (`src/` per package) | to be written | WP-A |
| [0004](./0000-template.md) | Tracing backend (OTLP target) | to be written | WP-H |
| [0005](./0000-template.md) | Release / versioning strategy (per-package tags) | to be written | WP-G |
| [0006](./0000-template.md) | Cache policy for OSM lookups | to be written | WP-D |
| [0007](./0000-template.md) | Grammar separator resolution (`?` vs `;`) | to be written | WP-0 |

Links currently point to the template; replace with the real ADR file when written.
