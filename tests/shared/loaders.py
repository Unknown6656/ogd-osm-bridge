"""Loaders for shared test fixtures (WP-F).

Stdlib-only. Safe to import from any WP's test suite without dragging in
heavyweight dependencies (no httpx, no pydantic, no lark).

The single source of truth for fixture data is ``tests/fixtures/``:

  - ``osm/<element-type>-<id>[--variant].json`` — Overpass-shaped payloads.
  - ``osm/_manifest.json``                       — refresh-script catalog.
  - ``scenarios/<name>.json``                    — multi-element scenarios.
  - ``osmpid-strings.jsonl``                     — labeled valid / invalid
                                                   OSMPID strings.

Every fixture carries a ``_meta`` block (top-level for ``osm/`` files,
``scenario`` for ``scenarios/`` files) with the expected outcome. Downstream
tests should read those fields rather than re-deriving them.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Directory anchors
# ---------------------------------------------------------------------------

#: Repository-relative root of all fixture data (``tests/fixtures``).
FIXTURE_ROOT: Path = Path(__file__).resolve().parents[1] / "fixtures"

#: Subdirectory containing single-element Overpass-shaped JSON payloads.
OSM_FIXTURES_DIR: Path = FIXTURE_ROOT / "osm"

#: Subdirectory containing multi-element before/after scenarios.
SCENARIOS_DIR: Path = FIXTURE_ROOT / "scenarios"

#: JSONL file with the labeled OSMPID string corpus.
OSMPID_STRINGS_FILE: Path = FIXTURE_ROOT / "osmpid-strings.jsonl"


# ---------------------------------------------------------------------------
# OSM fixtures (single-element Overpass-shaped payloads)
# ---------------------------------------------------------------------------


def load_osm(name: str) -> dict[str, Any]:
    """Load an OSM fixture by base name.

    Both ``"node-2641352539"`` and ``"node-2641352539.json"`` are accepted;
    callers can also use the variant suffix form
    ``"node-2641352539--v2-bumped"``.

    Raises ``FileNotFoundError`` if the fixture does not exist.
    """
    filename = name if name.endswith(".json") else f"{name}.json"
    path = OSM_FIXTURES_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"OSM fixture not found: {path}")
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def list_osm_fixtures() -> list[str]:
    """Return the base names (no extension) of all OSM fixture files.

    Excludes ``_manifest.json`` and any file beginning with an underscore.
    Result is sorted for deterministic ordering across test runs.
    """
    return sorted(
        p.stem
        for p in OSM_FIXTURES_DIR.glob("*.json")
        if not p.name.startswith("_")
    )


def expected_osmpid(name: str) -> str:
    """Convenience: return the ``_meta.expected_osmpid`` of a fixture.

    Raises ``KeyError`` if the fixture has no ``_meta.expected_osmpid``
    field (this is treated as a curation bug — every fixture MUST declare
    its expected OSMPID per the WP-F acceptance criteria).
    """
    fixture = load_osm(name)
    try:
        return fixture["_meta"]["expected_osmpid"]
    except KeyError as exc:
        raise KeyError(
            f"Fixture {name!r} is missing _meta.expected_osmpid"
        ) from exc


# ---------------------------------------------------------------------------
# Scenarios (multi-element before/after)
# ---------------------------------------------------------------------------


def load_scenario(name: str) -> dict[str, Any]:
    """Load a multi-element scenario by base name."""
    filename = name if name.endswith(".json") else f"{name}.json"
    path = SCENARIOS_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Scenario not found: {path}")
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def list_scenarios() -> list[str]:
    """Return the base names of every scenario file."""
    return sorted(p.stem for p in SCENARIOS_DIR.glob("*.json"))


# ---------------------------------------------------------------------------
# OSMPID string corpus (JSONL)
# ---------------------------------------------------------------------------


def load_osmpid_strings() -> list[dict[str, Any]]:
    """Parse the JSONL corpus into a list of records.

    Each record has at least::

        {"osmpid": "<string>", "valid": bool, "label": "<human-readable>"}

    Invalid records additionally carry ``"expected_error": "<token>"``.
    Blank lines are ignored.
    """
    records: list[dict[str, Any]] = []
    with OSMPID_STRINGS_FILE.open(encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"osmpid-strings.jsonl line {lineno} is not valid JSON: {exc}"
                ) from exc
    return records


def valid_strings() -> list[str]:
    """Return just the OSMPID strings flagged ``valid: true``."""
    return [rec["osmpid"] for rec in load_osmpid_strings() if rec.get("valid")]


def invalid_strings() -> list[tuple[str, str]]:
    """Return ``(osmpid, expected_error)`` pairs for every invalid entry.

    ``expected_error`` is a short token (e.g. ``"missing-at"``) that the
    parser should be able to surface so callers can assert on the precise
    diagnostic, not just on the boolean validity.
    """
    return [
        (rec["osmpid"], rec.get("expected_error", "unspecified"))
        for rec in load_osmpid_strings()
        if not rec.get("valid")
    ]
