# OGD-OSM Bridge

<!-- TODO: add badges once CI, coverage, and PyPI publishing land -->
<!-- ![CI](https://example.invalid/ci.svg) ![Coverage](https://example.invalid/cov.svg) ![PyPI](https://example.invalid/pypi.svg) -->

A persistent-identifier service and Python library for OpenStreetMap objects. It implements the [OSM Persistent ID (OSMPID)](./SPECS.md) specification: a small grammar plus validation/generation logic that lets downstream systems hold stable references to OSM elements and detect when the underlying object has semantically changed.

The repository ships three layers:

- a pure-Python core library (`osmpid-core`) that parses, generates, and validates OSMPIDs against OSM data,
- an HTTP service (`osmpid-service`) exposing `/validate`, `/generate`, and `/healthz`,
- a web UI (`osmpid-ui`) for interactive lookups.

Built during the [Govtech Hackathon 2026](https://github.com/swiss/govtech-hackathon-2026/tree/main) — [Hacking-Challenge #44](https://govtech.digisus-lab.ch/project/44).

## Repository Layout

See [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) for the authoritative layout and work-package map.

Top-level:

- `packages/` — `osmpid-core`, `osmpid-service`, `osmpid-ui` (TBD; created by WP-A/WP-D/WP-E)
- `contracts/` — `openapi.yaml`, `osmpid-grammar.ebnf` (TBD; produced by WP-0)
- `docs/` — architecture, API usage, ADRs, contributing guide
- `plans/` — one brief per work package, frontmatter-tracked status
- `SPECS.md` — source of truth for the OSMPID format and semantics

## Quickstart

See [docs/getting-started.md](./docs/getting-started.md) for the clone-to-running flow.

## Documentation

- [SPECS.md](./SPECS.md) — OSMPID grammar, semantics, and service contract
- [Work-package index](./plans/README.md) — current execution state
- [Architecture](./docs/architecture.md) — layered diagram, responsibilities, data flow
- [API usage](./docs/api-usage.md) — curl examples; authoritative contract is `contracts/openapi.yaml`
- [Architecture Decision Records](./docs/adr/README.md)
- [Contributing](./docs/contributing.md)

## Team

Timon Erhart, Lars Hermann, Kevin Löffler, Abinas Kuganathan, Jan Leutwyler, David Funke.

## License

<!-- TODO: choose and add LICENSE file (likely MIT or Apache-2.0) -->
License: TBD. See `LICENSE` once added.
