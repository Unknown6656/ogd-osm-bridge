# API Usage

> **Authoritative source:** [`contracts/openapi.yaml`](../contracts/openapi.yaml). That file does not yet exist — it is produced by WP-0 (Contracts lockdown). When discrepancies arise between this page and the OpenAPI spec, the spec wins.

This page is a hand-written quick reference; the rendered version (Redoc) will be published at [`docs/api/`](./api/) once WP-G adds the static-site build step.

The three endpoints below correspond to [SPECS.md §6](../SPECS.md). Request/response bodies are marked **TODO** where the exact schema is still being finalised; see the OpenAPI file for the canonical wire format.

## `GET /validate`

Check whether a given OSMPID still matches the current OSM object state.

```bash
curl --get \
  --data-urlencode 'id=node/2641352539@7;2026-03-12T10:15:00Z?amenity' \
  http://localhost:8000/validate
```

Status outcomes (per SPECS §6): `unchanged`, `changed`, `deleted`, `unknown`, `malformed`. The first four return `200 OK`; `malformed` returns `422`. Every successful response carries a `Last-Modified` header reflecting the computed max-timestamp.

**Response body:** TODO — see OpenAPI / SPECS §6 JSON examples.

## `GET /generate`

Build an OSMPID from a given OSM element reference (optionally with tag filters).

```bash
# TODO: confirm query-parameter shape with WP-0 / WP-D.
curl --get \
  --data-urlencode 'element=node/2641352539' \
  --data-urlencode 'tags=amenity' \
  http://localhost:8000/generate
```

**Response body:** TODO.

## `GET /healthz`

Liveness/readiness probe; intended for container orchestrators and uptime monitors.

```bash
curl http://localhost:8000/healthz
```

**Response body:** TODO — typically `{"status": "ok"}` plus upstream-OSM reachability metadata; finalised by WP-H (Observability).

## Encoding Reminder

The OSMPID grammar uses `/`, `@`, `;`, `?`, `&`, and `=` as structural separators. When passing one in a URL query parameter, **always** URL-encode it. `curl --data-urlencode` (above) does this for you; raw `?id=...` will break on the first literal `?` or `&`.
