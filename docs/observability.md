# Observability Runbook

This document defines the metrics, SLOs, alerts, and on-call response
for OSMPID services. Implementation lives in
[`packages/osmpid-observability`](../packages/osmpid-observability/).

## 1. Metrics catalogue

### `osmpid_requests_total` — Counter

* **Labels**: `route`, `status` (HTTP status code as string).
* **Meaning**: Every HTTP request the service serves is counted exactly
  once when the response is sent (or when the connection is terminated
  with an error status).
* **Use it for**: Availability ratio, error-budget burn, request rate.

### `osmpid_request_duration_seconds` — Histogram

* **Labels**: `route`.
* **Meaning**: Wall-clock latency from middleware entry to response.
* **Use it for**: p50 / p95 / p99 latency dashboards.

### `osmpid_validate_result_total` — Counter

* **Labels**: `status` — one of `unchanged`, `changed`, `deleted`,
  `unknown`, `malformed`.
* **Meaning**: Distribution of `/validate` outcomes.
* **Use it for**: Detecting upstream OSM churn or a malformed input
  spike from a misbehaving client.

### `osmpid_osm_requests_total` — Counter

* **Labels**: `backend` (`overpass`, `osm_api`, ...), `outcome`
  (`ok`, `error`, `timeout`).
* **Meaning**: Every outbound call to OSM/Overpass.
* **Use it for**: External-error-rate SLO, retry hotspots.

### `osmpid_osm_request_duration_seconds` — Histogram

* **Labels**: `backend`.
* **Meaning**: Wall-clock duration of OSM calls.
* **Use it for**: Detecting Overpass degradation independently of our
  service code.

### `osmpid_cache_hit_ratio` — Gauge

* **Meaning**: Rolling hit ratio of the OSM lookup cache, between 0
  and 1. Recomputed on each cache access by the service.
* **Use it for**: Capacity planning. A sudden drop usually signals a
  cache-key change or a deploy that flushed the cache.

## 2. SLOs

| SLO | Target | Notes |
|---|---|---|
| Availability (excl. 4xx) | 99.5% over 30 days | Numerator `sum(rate(osmpid_requests_total{status!~"4.."}[5m]))`; denominator `sum(rate(osmpid_requests_total[5m]))`. |
| p95 latency `/validate` | < 800 ms | `histogram_quantile(0.95, sum(rate(osmpid_request_duration_seconds_bucket{route="/validate"}[5m])) by (le))`. |
| OSM/Overpass error rate | < 2% over 1 h | `sum(rate(osmpid_osm_requests_total{outcome!="ok"}[1h])) / sum(rate(osmpid_osm_requests_total[1h]))`. |

Error budget: 0.5% of requests / 30 d. Burn-rate alerts at 14.4x (1h)
and 6x (6h) windows — Google SRE multi-window pattern.

## 3. Alerts

### `OSMPID_HighErrorRate`

* **Condition**: 5m availability < 99% **and** 1h availability < 99.5%.
* **Severity**: page on-call.
* **Runbook**:
  1. Inspect Grafana panel "Errors by route" — pinpoint the failing
     route.
  2. Check `osmpid_osm_requests_total{outcome!="ok"}` to rule out an
     upstream OSM outage.
  3. If upstream-only: switch the Overpass backend (Kumi → main) via
     `OSMPID_OVERPASS_URL` and redeploy.
  4. If service-only: roll back to the previous Docker tag.

### `OSMPID_HighLatency`

* **Condition**: p95 `/validate` > 800 ms for 10 m.
* **Severity**: page on-call.
* **Runbook**:
  1. Check `osmpid_osm_request_duration_seconds` first — if Overpass
     p95 is also up, this is upstream.
  2. Otherwise check pod CPU and event-loop lag.
  3. Drop cache TTL or warm via `scripts/warm_cache.py` if cache hit
     ratio recently fell.

### `OSMPID_OSMErrorBudgetBurn`

* **Condition**: `outcome!="ok"` ratio > 2% over 1 h.
* **Severity**: ticket (not page).
* **Runbook**:
  1. Inspect Overpass status page (`https://overpass-api.de`).
  2. Switch backend if a sustained outage is confirmed.
  3. Otherwise file an OSM-ops ticket with the failing query.

### `OSMPID_CacheHitRatioLow`

* **Condition**: `osmpid_cache_hit_ratio` < 0.4 for 30 m.
* **Severity**: ticket.
* **Runbook**:
  1. Check deploy history — a fresh deploy resets the cache.
  2. If sustained, investigate cache-key collisions in
     `osmpid_service.cache`.

### `OSMPID_NoTraffic`

* **Condition**: `rate(osmpid_requests_total[5m]) == 0` for 10 m during
  business hours.
* **Severity**: page on-call.
* **Runbook**: Likely a load-balancer or DNS issue, the service is up
  but unreachable. Verify ingress configuration.

## 4. Dashboards

A starter Grafana dashboard JSON lives at
[`docs/dashboards/osmpid-service.json`](dashboards/osmpid-service.json).
Import it via *Dashboards → New → Import* and select the
`Prometheus` data-source. Panels are intentionally minimal — extend
in the Grafana UI then re-export to keep the file as source-of-truth.

## 5. Tracing

OTLP/gRPC endpoint configured via the `OSMPID_OTLP_ENDPOINT` environment
variable. When unset, spans render to stdout for local development.
Each HTTP request produces a root span; outbound `httpx` calls and the
internal Overpass client appear as child spans automatically via the
`opentelemetry-instrumentation-*` packages.
