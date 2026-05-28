# Architecture

High-level view of the OGD-OSM Bridge. The diagram mirrors the whiteboard sketch from the kick-off session.

## Layered Diagram

```mermaid
flowchart LR
    User(["User"]) -.-> UI
    Dev(["Dev"]) -.-> API
    Dev -.-> Core

    UI["UI"] <--> API["API Service"]
    API <--> Core["Core Logic"]
    Core <--> DQS["Data Query Services"]
    DQS <--> OSM[("OSM")]

    subgraph CoreLibrary["Core Library"]
        Core
        DQS
    end

    classDef external fill:#f4f4f4,stroke:#999,stroke-dasharray:4 3;
    classDef actor fill:#fff,stroke:#666,stroke-dasharray:2 2;
    class OSM external;
    class User,Dev actor;
```

Solid arrows are runtime data paths. Dashed arrows are human interactions: end users reach the system through the UI; developers can target the API Service directly (curl, scripts) or embed the Core Library in their own Python code.

## Responsibilities

| Layer | Responsibility | Tech | Owned by |
|---|---|---|---|
| UI | Interactive validate/generate forms, displays change reasons, shareable links | SvelteKit (TBD, see [ADR-0002](./adr/README.md)) | WP-E |
| API Service | HTTP surface defined by `contracts/openapi.yaml`, request validation, response shaping, caching, observability | FastAPI + Pydantic | WP-D |
| Core Logic | Parse/serialize OSMPIDs, version+child+tag comparison, validation orchestration, generation from raw OSM elements | Pure Python (no network) | WP-A, WP-C |
| Data Query Services | Fetch OSM elements (top-level + recursive children); pluggable backends behind a Protocol | Overpass primary, OSM API fallback (see [ADR-0001](./adr/README.md)) | WP-B |
| OSM | Upstream data source | openstreetmap.org / Overpass mirrors | external |

## Data Flow: `/validate`

Following the processing rules in [SPECS.md §6](../SPECS.md):

1. **UI** (or any HTTP client) issues `GET /validate?id=<url-encoded OSMPID>`.
2. **API Service** parses the query string, hands the raw OSMPID to the core parser.
3. **Core (parser)** decodes it into `(element_type, element_id, element_version, latest_child_timestamp, tags)`. On grammar failure the service returns `422 Malformed`.
4. **Core (validator)** asks the **Data Query Service** for the current top-level element.
   - If missing: `status: unknown`.
   - If `visible=false`: `status: deleted`.
5. **Core (validator)** compares the stored `element_version` to the current version.
6. If the version matches, the **Data Query Service** is asked to walk children recursively (ways → nodes, relations → members; cycle-guarded). The newest child timestamp is computed.
7. **Core (validator)** compares that timestamp against the stored `latest_child_timestamp` and checks each requested tag is still present.
8. **Core** returns a `ValidationResult` with `status` ∈ {`unchanged`, `changed`, `deleted`, `unknown`} plus a structured `changed_reason` (version / child / tag).
9. **API Service** maps the result to the JSON schema from SPECS §6, sets the `Last-Modified` header to the computed max-timestamp, and responds `200 OK` (or `422` for malformed input).

## Related ADRs

The decisions behind these layer choices live in [`docs/adr/`](./adr/README.md). Of particular relevance:

- ADR-0001 — OSM backend choice (Overpass primary)
- ADR-0002 — UI framework (SvelteKit)
- ADR-0003 — Python project layout (`src/` per package)
- ADR-0006 — Cache policy for OSM lookups
- ADR-0007 — Grammar separator resolution (`?` vs `;`)
