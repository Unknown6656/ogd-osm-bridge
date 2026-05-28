#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "httpx>=0.27",
# ]
# ///
"""Regenerate the *real* OSM fixtures listed in
``tests/fixtures/osm/_manifest.json`` from Overpass.

Synthetic / hand-crafted variants (filenames containing ``--v2-bumped``,
``-deleted``, ``-child-bumped``, ``-tag-removed``, ``-cycle``, etc.) are
NEVER overwritten — Overpass only knows the current state of OSM, so those
historic / pathological states would be destroyed if we re-pulled them.

This script is **idempotent**: when OSM has not changed since the previous
refresh, re-running it produces a byte-identical file (modulo the
``_meta.refreshed_at`` timestamp, which is intentionally bumped on every
run). To detect "real" diffs in code review, ignore that one line.

Usage::

    uv run scripts/refresh-fixtures.py
    uv run scripts/refresh-fixtures.py --dry-run        # show what would change
    uv run scripts/refresh-fixtures.py --only node/2641352539

The script does NOT run automatically in CI — refreshing requires network
access to Overpass. Run it locally when SPECS / fixture catalogue evolve,
review the diff carefully, commit.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

import httpx

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "osm"
MANIFEST_PATH = FIXTURE_DIR / "_manifest.json"

DEFAULT_OVERPASS = "https://overpass-api.de/api/interpreter"
TIMEOUT_S = 60.0
USER_AGENT = "ogd-osm-bridge fixture refresher (https://gitlab.ost.ch/geometalab/ogd-osm-bridge)"

# Recursion query: get the element plus the full child tree in one call.
QUERY_TEMPLATE = "[out:json][timeout:60];\n{kind}({osm_id});\n(._;>;);\nout body;"


def _now_iso_utc() -> str:
    """ISO 8601 UTC second-precision timestamp with trailing 'Z'."""
    return (
        dt.datetime.now(tz=dt.timezone.utc)
        .replace(microsecond=0)
        .strftime("%Y-%m-%dT%H:%M:%SZ")
    )


# ---------------------------------------------------------------------------
# Overpass interaction
# ---------------------------------------------------------------------------


def fetch_overpass(
    client: httpx.Client, endpoint: str, element_type: str, element_id: int
) -> dict[str, Any]:
    """Fetch a single element and its child tree from Overpass."""
    query = QUERY_TEMPLATE.format(kind=element_type, osm_id=element_id)
    resp = client.post(endpoint, data={"data": query}, timeout=TIMEOUT_S)
    resp.raise_for_status()
    return resp.json()


def _existing_meta(path: Path) -> dict[str, Any]:
    """Pull the existing ``_meta`` block from an on-disk fixture, if any.

    Returns an empty dict if the file does not exist yet — first refresh.
    """
    if not path.is_file():
        return {}
    try:
        with path.open(encoding="utf-8") as fh:
            return dict(json.load(fh).get("_meta", {}))
    except (OSError, json.JSONDecodeError):
        return {}


def _merge_meta(existing: dict[str, Any], entry: dict[str, Any]) -> dict[str, Any]:
    """Build the new ``_meta`` block preserving editor-added fields."""
    meta = dict(existing)
    meta["scenario"] = existing.get("scenario") or entry.get("filename", "").replace(
        ".json", ""
    )
    meta["source"] = "overpass-api.de"
    meta["handcrafted"] = False
    meta["refreshed_at"] = _now_iso_utc()
    # Preserve editorially-authored fields (description, expected_osmpid,
    # expected_status). The refresh script must NOT clobber human curation.
    return meta


# ---------------------------------------------------------------------------
# Refresh loop
# ---------------------------------------------------------------------------


def refresh_one(
    client: httpx.Client,
    endpoint: str,
    entry: dict[str, Any],
    dry_run: bool,
) -> tuple[str, str]:
    """Refresh a single manifest entry.

    Returns ``(filename, status)`` where status is ``"ok"`` or
    ``"skipped"`` or ``"would-change"`` (under ``--dry-run``).
    """
    filename = entry["filename"]
    element_type = entry["type"]
    element_id = entry["id"]
    target = FIXTURE_DIR / filename

    overpass_payload = fetch_overpass(client, endpoint, element_type, element_id)

    existing_meta = _existing_meta(target)
    new_meta = _merge_meta(existing_meta, entry)

    body = dict(overpass_payload)
    body["_meta"] = new_meta

    serialized = json.dumps(body, indent=2, sort_keys=False, ensure_ascii=False) + "\n"

    if dry_run:
        old = target.read_text(encoding="utf-8") if target.is_file() else ""
        status = "no-op" if old == serialized else "would-change"
        return (filename, status)

    target.write_text(serialized, encoding="utf-8")
    return (filename, "ok")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--endpoint",
        default=DEFAULT_OVERPASS,
        help=f"Overpass API endpoint (default: {DEFAULT_OVERPASS}).",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="TYPE/ID",
        help="Only refresh entries matching the given type/id (repeatable).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the diff plan without modifying any files.",
    )
    args = parser.parse_args(argv)

    if not MANIFEST_PATH.is_file():
        print(f"ERROR: manifest not found at {MANIFEST_PATH}", file=sys.stderr)
        return 2

    with MANIFEST_PATH.open(encoding="utf-8") as fh:
        manifest = json.load(fh)

    entries: list[dict[str, Any]] = list(manifest.get("elements", []))
    if not entries:
        print("Manifest contains no elements; nothing to refresh.")
        return 0

    if args.only:
        wanted = {tok.strip() for tok in args.only}
        entries = [e for e in entries if f"{e['type']}/{e['id']}" in wanted]
        if not entries:
            print(f"No manifest entries matched --only {sorted(wanted)!r}")
            return 1

    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(headers=headers) as client:
        for entry in entries:
            filename, status = refresh_one(client, args.endpoint, entry, args.dry_run)
            print(f"  {status:14}  {filename}")

    if args.dry_run:
        print("\n(dry-run: no files were modified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
