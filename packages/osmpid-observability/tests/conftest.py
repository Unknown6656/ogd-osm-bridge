"""Shared fixtures.

Prometheus' default registry is module-global. To keep test isolation
the autouse fixture below clears counter/histogram state before every
test by re-creating the metric children — cheap and avoids tearing down
the singleton registry.
"""

from __future__ import annotations

import pytest
from osmpid_observability import metrics


@pytest.fixture(autouse=True)
def _reset_metric_values() -> None:
    """Reset metric internal state between tests for deterministic counts."""
    for metric in (
        metrics.requests_total,
        metrics.request_duration,
        metrics.validate_result,
        metrics.osm_requests,
        metrics.osm_duration,
    ):
        metric._metrics.clear()  # type: ignore[attr-defined]
    metrics.cache_hit_ratio.set(0.0)
