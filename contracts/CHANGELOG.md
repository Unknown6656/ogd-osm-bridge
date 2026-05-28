# Contracts Changelog

All notable changes to the cross-WP contracts (OpenAPI + EBNF) are recorded here.
This project adheres to [Semantic Versioning](https://semver.org/) for contract artifacts.

## v0.1.0 — 2026-05-28 (Initial freeze)

First frozen version of the contracts that every downstream WP (A, B, C, D, E, F)
will code against. Derived from `SPECS.md` v.06-pre (OSM Persistent IDs).

### Artifacts

- `contracts/openapi.yaml` — OpenAPI 3.1 HTTP API description.
- `contracts/osmpid-grammar.ebnf` — Lark/EBNF grammar for the OSMPID string form.

### Resolved spec ambiguities

The source `SPECS.md` contained five points where the prose, the formal
grammar, and the JSON example disagreed. Each is resolved below so that all
downstream implementations agree.

#### 1. Tag separator: `?` vs `;`

**Disagreement.** SPECS §3.1 grammar uses `?` to introduce the tag list:

```
PERSISTENT_ID := ELEMENT_TYPE "/" <osm-id> "@" <version-number> ";" ISO_DATE_TIME ["?" TAG_LIST]
```

…but the SPECS §6 example string `node/2641352539@7;2026-03-12T10:15:00Z;amenity`
uses `;` (semicolon) again as the separator before the tag list.

**Decision.** Use `?`.

**Rationale.** `;` is already overloaded as the separator between
`element_version` and `latest_child_timestamp`. Reusing `;` for tags would
make parsing context-sensitive (the meaning of a `;` would depend on
whether a timestamp had been seen yet). `?` mirrors the URL query-string
convention (`?key=value&key=value`), which is exactly what the tag list is.
The §6 example is treated as an editorial slip.

#### 2. JSON field name: `permanent_id` vs `persistent_id`

**Disagreement.** SPECS §6 JSON example uses `"permanent_id"`. The spec
itself is titled "OSM **Persistent** IDs" and §3 / §4 prose uses
"persistent ID" throughout. §2 also calls them "persistent (permanent)
IDs", treating the two words as synonyms.

**Decision.** Use `persistent_id` in all JSON bodies and code identifiers.

**Rationale.** Consistency with the document title and the dominant prose
usage. Aligns the JSON wire format with the Python class name
(`PersistentId` in `osmpid_core.model`) and the OpenAPI schema name.

#### 3. `changed_reason` shape: string enum vs object of booleans

**Disagreement.** SPECS §6 prose ("The `changed_reason` field contains one
of three values: `version`, `child_timestamp`, or `tag`") describes a
single string enum. The §6 JSON example, however, uses an object:

```json
"changed_reason": {
  "version_changed": true,
  "child_changed": true,
  "tag_changed": true
}
```

**Decision.** Use the **object form** with three required boolean fields:
`version_changed`, `child_changed`, `tag_changed`.

**Rationale.** §5 explicitly lists changed reasons as a "combination" —
multiple reasons can be true at once (a tag change concurrent with a
version bump is realistic). A single enum loses that information. The
object form is the strict superset and lets clients render any UI they
like (chips, a summary string, etc.).

#### 4. `status` enum — closed set of five values

**Decision.** `ValidationStatus` is exactly: `unchanged | changed | deleted | unknown | malformed`.

**Rationale.** Maps directly to the five outcome rows in SPECS §6's
"Output" table. Closed enum prevents future drift; new outcomes require a
contract bump.

#### 5. Timestamp format — strict ISO 8601 UTC with second precision

**Decision.** All timestamps (request fields, JSON response fields, the
`latest_child_timestamp` component inside an OSMPID string) MUST conform to:

```
YYYY-MM-DDTHH:MM:SSZ
```

i.e. ISO 8601 UTC, second precision, literal trailing `Z`. No fractional
seconds. No `±HH:MM` offsets. The EBNF and the OpenAPI `pattern` fields
both enforce this regex.

**Rationale.** OSM API and Overpass already return timestamps in this
exact form. Forbidding fractional seconds and non-`Z` offsets keeps the
canonical OSMPID string bytewise stable (two clients producing an OSMPID
for the same object MUST produce identical strings).

### Endpoints frozen

- `GET /validate?id=<url-encoded-OSMPID>` → `ValidationResult`
- `GET /generate?type=&id=&tags=` → `GenerateResponse`
- `GET /healthz` → `HealthResponse` (liveness)
- `GET /readyz` → `HealthResponse` (readiness, checks upstream OSM)

### Components frozen

`PersistentId`, `Tag`, `ValidationResult`, `ValidationStatus`, `ChangedReason`,
`GenerateResponse`, `HealthResponse`, `ErrorResponse`.

### Examples

The OpenAPI spec carries response examples for all five `ValidationStatus`
values (`unchanged`, `changed`, `deleted`, `unknown`, `malformed`).

### Grammar coverage

The EBNF accepts the four SPECS §3.3 examples:

- `node/2641352539@7`
- `node/2641352539@7?amenity=bar&building&name=key%61value`
- `way/99887766@12;2026-03-10T08:00:00Z?amenity`
- `relation/445566@3;2026-03-01T14:30:00Z`

…and rejects malformed forms (missing `@`, missing element type, bad
timestamp shape, whitespace inside the string, etc.).

### Sign-offs

To be appended by reviewers from WP-A, WP-D, WP-E in follow-up commits.
