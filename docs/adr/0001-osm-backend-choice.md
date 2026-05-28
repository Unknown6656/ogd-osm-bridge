# 0001 — Choose Overpass as the primary OSM read backend

## Status

Accepted — 2026-05-28

## Context

`osmpid-core` needs read access to current OSM element state in order to
implement the validator described in [SPECS §4](../../SPECS.md). Two
read APIs are publicly available for this purpose:

1. **The main OSM API 0.6** at `https://api.openstreetmap.org/api/0.6/`
   — the canonical source. Element lookups are per-`(type, id)` GETs
   that return only the immediate element. Recursive child traversal
   requires one HTTP request per visited element. Rate limits are
   relatively tight; the documentation explicitly warns that the API is
   for *editing*, not bulk reading.
2. **Overpass API** (e.g. `https://overpass-api.de/api/interpreter`) —
   a read-optimised mirror with a query language that supports the
   `>` and `>>` `recurse` operators. A single POST can return an
   element together with every transitively reachable child in one
   payload.

SPECS §4 requires recursive traversal of the full dependency tree for
ways and relations, with cycle protection. A 50-member relation would
need roughly fifty round-trips against the main OSM API, versus one
against Overpass. The cache layer planned in WP-D will help but does
not eliminate the cold-start cost. The validator is on the hot path of
the HTTP service — minimising request fan-out is a first-order concern.

The choice is not purely technical. The main OSM API is operated by
the OSM Foundation and is the source of truth; Overpass is operated by
volunteer instances and lags master by a few minutes during heavy edit
activity. Some downstream consumers may require provably-canon data
(e.g. an authoritative `unchanged` verdict at the exact moment of
query). In those cases the main API is the only correct backend.

Live HTTP I/O in the core library must remain optional. Unit tests
must run without network access, so the chosen design must accommodate
an in-memory fake satisfying the same Protocol.

## Decision

We will adopt **Overpass as the primary read backend** for the
production validator, with **the main OSM API as a configurable
fallback** for callers that require canonical-source data or operate
in environments where Overpass is unavailable. Concretely:

- `osmpid_core.osm_client.OverpassClient` is the default backend wired
  into the HTTP service (WP-D).
- `osmpid_core.osm_client.OsmApiClient` is shipped as a peer
  implementation, selectable by configuration.
- Both implementations satisfy the structural
  `osmpid_core.osm_client.OsmClient` Protocol, so call sites depend on
  the abstraction rather than either concrete class.
- An in-memory `FakeOsmClient` satisfies the same Protocol and is the
  single test double used across the codebase.

The Overpass backend MUST:

- send a descriptive `User-Agent` on every request (Overpass etiquette
  treats anonymous traffic as abuse);
- retry HTTP `429` and `504` responses with exponential backoff,
  capped at three attempts total;
- use the `>` operator for ways and `>>` for relations to batch
  recursive child lookups into a single HTTP request.

## Consequences

**Easier:**

- Recursive validation for relations of arbitrary depth costs one HTTP
  request — the dominant performance lever for the service.
- Tests can use the same `OsmClient` Protocol with `FakeOsmClient`,
  decoupling unit suites from any network egress.
- Switching backend per-deployment is a configuration change, not a
  code change.

**Harder / new obligations:**

- We inherit a runtime dependency on the availability of a third-party
  Overpass instance. WP-D's cache (see ADR-0006, planned) and the
  fallback `OsmApiClient` mitigate but do not eliminate this risk.
- Overpass etiquette must be respected — `User-Agent`, backoff, and
  avoidance of unbounded fan-out. Violations have led other projects
  to be IP-blocked from the public mirror.
- Overpass data can lag the canonical OSM database by minutes during
  heavy edit periods; for use cases requiring point-in-time
  authoritative answers, callers must explicitly select
  `OsmApiClient`.
- Adding `httpx` as a hard dependency to `osmpid-core` slightly
  enlarges the install footprint; this is judged acceptable because
  every meaningful consumer already pulls `httpx` transitively (the
  HTTP service depends on it; downstream test suites use `respx`).
