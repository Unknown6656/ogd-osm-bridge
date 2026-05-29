# OSM Persistent IDs Specification v.06-pre

_A specification draft of OSM Persistent IDs based on the blog post "Persisting your ids…" by Simon Poole [1], compiled by Stefan Keller._

_WIP-Version from team "The OGD-OSM Bridge"_

<details>
  <summary style="font-weight: bold; color: #FF0000;"> Historical Notes by Stefan</summary>

OSMPID is the abbreviation used here: Shortlist was OSMPID, OOID, OSMPI, POID, ODMLNK, OPI, MAPID, OLID. Dismissed: OPID, OOID Clashes with OI from Esri)
</details>

## 1. Purpose

An **OSM Persistent ID** (OSMPID) provides a stable (persistent) reference to an OpenStreetMap object, even when updates are made. This includes cases where the top-level object's version does not change, but one or more of its child elements do.

The goal is to establish an object identity service that can detect changes in the semantic content of a referenced OSM object since its original recording using only current OSM data.

## 2. Source-Local, Persistent, and Global IDs

A **source-local ID** (or technical ID) is an identifier used by a specific system to identify one of its own records. In OSM, `node/2641352539` is a source-local ID: it identifies a particular OSM element of type `node` with the local numeric ID `2641352539`. Source-local IDs are implementation-specific; they are often numeric in whole or in part, but do not need to be numeric. In OSM, the local IDs of `node`, `way`, and `relation` elements are numeric.

A **global ID** is an identifier intended to work across multiple data sources, not only OSM. A global ID would be distributed and source-independent, like a Digital Object Identifier (DOI) [2], allowing the same real-world entity to be referenced across OSM and other datasets.

A **persistent (permanent) ID** is an identifier designed to permanently keep referring to the same real-world entity according to a chosen persistence model. Whether an entity is still "the same" depends on application logic and use case. For example, a restaurant review site may want one persistent (and permanent) ID to continue to refer to a restaurant despite small edits in OSM, but may decide that a sufficiently large change should result in a different persistent (and permanent) ID.

## 3. OSM Persistent ID Specification

This specification defines such a persistent ID for OSM-backed entities by combining the source-local object reference with version and timestamp semantics.

### 3.1 Data Structure

A persistent reference to an OSM object **must** store the following components, with main parts separated by a semicolon `;`:

1. `element_type` — the OSM element type `node`, `way`, or `relation` (mandatory)
1. `element_id` — the OSM object ID (mandatory).
1. `element_version` — the version of the object at the time of retrieval, prefixed with `@` and appended directly to `element_id` without a separator (mandatory).
2. `latest_child_timestamp` — the latest timestamp of all child elements. If the object has no children (e.g. a node), then this value is omitted.
3. `tags` — Optionally, one or many keys with or without value that defines the object. The key and value strings are url-encoded.

The full string format is:


GRAMMAR
```
PERSISTENT_ID := ELEMENT_TYPE "/" <osm-id> "@" <version-number> ";" ISO_DATE_TIME ["?" TAG_LIST]

ELEMENT_TYPE := "node" | "way" | "relation"

ISO_DATE_TIME := <year> "-" <month> "-" <day> "T" <hour> ":" <minute> ":" <second> "Z"

TAG_LIST := TAG_LIST "&" TAG
          | TAG

TAG := <tag-key> ["=" <tag-value>]
```


where `N` is the version integer, `latest_child_timestamp` is an ISO 8601 UTC datetime, and `element_type` is the optional key qualifier.

This tuple forms the persistent identifier data structure. It is of type string in the printable ASCII character set.

:::info
**INFO:** The type of this ID is a string. However, there are cases where a numeric form is required. There are several ways to encode the identifier into a pure (big) integer representation (see e.g., [3]).
:::

### 3.2 Semantics

A persistent ID refers not only to the top-level OSM element, but also to the state of its referenced child elements as of the recorded `latest_child_timestamp`.

The `latest_child_timestamp` should be determined by recursively iterating over the child elements and choosing the most recent value.

As example, for a **way**, child elements are its member nodes. For a **relation**, child elements are its members, which may themselves be nodes, ways, or relations. For a **node**, there are no child elements.

An object is considered **changed** if the top-level object version has changed, or if any recursively referenced child element has a timestamp more recent than the stored `latest_child_timestamp`.

OSM elements can carry attributes ("tags") for multiple real world objects as long as the "top level" keys do not conflict; the optional `element_type` allows disambiguating between these.

### 3.3 Examples

Examples of OSM persistent IDs:

* `node/2641352539@7`
* `node/2641352539@7?amenity=bar&building&name=key%61value`
* `way/99887766@12;2026-03-10T08:00:00Z?amenity`
* `relation/445566@3;2026-03-01T14:30:00Z`

## 4. OSMPID Handling

To determine whether an OSMPID still matches the current OSM object state, the current object identified by `element_type` and `element_id` must be retrieved and its current version compared with the stored `element_version`. If the current version differs, the object has changed.

If the current version is unchanged, the object's child elements must be inspected recursively. For each child element, its current timestamp must be compared with the stored `latest_child_timestamp`. If any child element has a timestamp later than the stored `latest_child_timestamp`, the object has changed. If no child element is newer, the object is considered unchanged.

The recursive check must traverse the full dependency tree of the object. A node is a terminal element and has no recursion. A way requires recursion into its member nodes. A relation requires recursion into all members, and if a member is a way or relation, recursion must continue further. Implementations should protect against cycles in relations by tracking visited elements.

This mechanism relies only on current OSM data. It does not require historical snapshots, diff history, attic data, or any other non-standard or exotic storage.

## 5. OSMPID Core Capabilities

A tool or service (API oder package) should at least implement the following capabilities.

- Generate: Generate the OSMPID for a given element (with or without tags)
- Validate: Validate if a given OSMPID has changed or not. This can be distinguished in the following cases:
  - Changed. With the following combination of reasons:
      1. Object version changed
      2. Specified tag/value changed
      3. At least one child has changed (`latest_child_timestamp` changed)
  - Object is deleted (`visible=False`)
  - Object unknown (`element_type` + `element_id` combination unknown)
    - TBD: or specified version is higher than current version
    - TBD: or specified `latest_child_timestamp` is newer than current
    - TBD: other wrong child timestamps (but older) or 
  - Invalid OSMPID format

Additional possibilites:
- Matching to the new object if changed or deleted
- Change notification service
- Show on openstreetmap (if not changed)

## 6. OSMPID API Service

Description: A lightweight HTTP endpoint that implements at least the core capabilities.

Example of the "validate" endpoint:

```
GET validate?id=way%2F2641352539%407%3B2026-03-12T10%3A15%3A00Z%3Famenity
```

Decoded: `way/2641352539@7;2026-03-12T10:15:00Z?amenity`

The handler parses this into:

| Component | Example Value | Usage |
|---|---|---|
| `element_type` | `way` | Determines recursion depth |
| `element_id` | `2641352539` | Lookup in OSM DB |
| `element_version` | `7` | Compared with current version |
| `latest_child_timestamp` | `2026-03-12T10:15:00Z` | Threshold for child element check |
| `tags` | `amenity=restaurant` | Tag presence check |

**Processing:**
1. Fetches the current object using `element_type` + `element_id`
  - If not found, return "Unknown"
2. Checks if the object is deleted (`visible=true/false`)
3. Checks whether `element_version` still matches
4. Recursively checks whether any child element has a timestamp newer than `latest_child_timestamp`
5. Checks whether the object still carries the expected tag key or value (e.g. `amenity`) — if absent, the object is considered semantically changed

**Output:**

| Result | HTTP Status | Reason |
|---|---|---|
| Unchanged | `200 OK` | Version, child elements, and tag all unchanged |
| Changed | `200 OK` | Version, child element or tag has changed; new OSMPID in response body |
| Deleted | `200 OK` | Object no longer exists |
| Unknown | `200 OK` | Object with this `entity_type` and `element_id` did never exists.  |
| Malformed ID | `422 Unprocessable Entity` | OSMPID string could not be parsed |

The response always includes a `Last-Modified` header with the computed latest timestamp over the object and all its child elements — which serves as the new `latest_child_timestamp` for an updated OSMPID.

**Response Bodies (JSON):**

```json
// Unchanged
{
  "status": "unchanged",
}
```

```json
// Changed
{
  "status": "changed",
<<<<<<< HEAD:SPECS.md
  "permanent_id": "way/2641352539@8;2026-03-28T14:22:00Z?amenity",
  "element_type": "way",
=======
  "permanent_id": "node/2641352539@8;2026-03-28T14:22:00Z?amenity",
  "element_type": "node",
>>>>>>> feat/implementation:docs/SPECS.md
  "element_id": 2641352539,
  "version": 8,
  "latest_child_timestamp": "2026-03-28T14:22:00Z",
  "changed_reason": {
      "version_changed": true,
      "child_changed": true,
      "tag_changed": true
  }
}
```

The `changed_reason` field contains three boolean entries: `version_changed` is `true` if the top-level version number changed, `child_changed` is `true` if a child element was updated while the top-level version remained the same, and `tag_changed` is `true` if the expected tag key or value is no longer present.

```json
// Deleted
{
  "status": "deleted",
  "changeset": "2641352539",
  "deleted_date": "2026-03-28T14:22:00Z"
}
```

```json
// Unknown
{
  "status": "unknown"
}
```

```json
// Malformed
{
  "status": "malformed"
}
```



## APPENDIX: Bibliography

[1]: https://www.openstreetmap.org/user/SimonPoole/diary/408332 "Persisting your ids…" by Simon Poole on 8 March 2026 (OSM Diary).
[2]: https://doi.org/10.1000/182 DOI Foundation. (2025). DOI Handbook. 
[3]: https://www.giswiki.ch/Permanent_ID_for_OSM "Permanent ID for OSM – Geometa Lab OST"