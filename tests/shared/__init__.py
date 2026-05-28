"""Cross-WP shared test helpers.

Every WP (A, B, C, D, E) MUST consume fixtures via these loaders rather
than duplicating fixture data in its own ``tests/`` tree. The fixture
files themselves live in ``tests/fixtures/`` and are the single source of
truth.

This package deliberately has **no runtime dependencies** beyond the
standard library so it can be imported from any WP's test runner
(pytest, schemathesis, Playwright) without forcing a particular
dependency graph.
"""

from .loaders import (
    FIXTURE_ROOT,
    OSM_FIXTURES_DIR,
    SCENARIOS_DIR,
    expected_osmpid,
    invalid_strings,
    list_osm_fixtures,
    list_scenarios,
    load_osm,
    load_osmpid_strings,
    load_scenario,
    valid_strings,
)

__all__ = [
    "FIXTURE_ROOT",
    "OSM_FIXTURES_DIR",
    "SCENARIOS_DIR",
    "expected_osmpid",
    "invalid_strings",
    "list_osm_fixtures",
    "list_scenarios",
    "load_osm",
    "load_osmpid_strings",
    "load_scenario",
    "valid_strings",
]
