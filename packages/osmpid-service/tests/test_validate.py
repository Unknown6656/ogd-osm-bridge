"""Tests for ``GET /validate`` — covers all five ValidationStatus branches.

Each test maps to a WP-F fixture scenario:

* unchanged → ``node-2641352539.json``
* changed (version_changed) → ``node-2641352539--v2-bumped.json``
* deleted → ``node-deleted-example.json``
* unknown → ``unknown-id.json``
* malformed → POST a garbage string, expect 422

The "stored" PID for each case is built by running ``osmpid_core.generate()``
against the *baseline* fixture client and then ``serialize()``-ing it — we
never hand-craft OSMPID strings.
"""

from __future__ import annotations

import urllib.parse
from pathlib import Path

from fastapi.testclient import TestClient
from osmpid_core import (
    ElementType,
    FakeOsmClient,
    generate,
    serialize,
)


def _encoded(s: str) -> str:
    """URL-encode the OSMPID id parameter (matches the contract example)."""
    return urllib.parse.quote(s, safe="")


def test_validate_unchanged_node(
    make_client: object, fixture_dir: Path
) -> None:
    """Baseline node fixture round-trips: stored v7 validates as ``unchanged``."""
    baseline = FakeOsmClient.from_fixture_file(fixture_dir / "node-2641352539.json")
    pid = generate(ElementType.NODE, 2641352539, baseline, tags=["amenity"])
    stored = serialize(pid)

    with make_client(baseline) as c:  # type: ignore[operator]
        r = c.get(f"/validate?id={_encoded(stored)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "unchanged"
    assert body["element_type"] == "node"
    assert body["element_id"] == 2641352539
    assert body["version"] == 7
    assert body["persistent_id"] == stored
    assert "Last-Modified" in r.headers
    assert r.headers["Last-Modified"].endswith("GMT")


def test_validate_changed_version_bumped(
    make_client: object, fixture_dir: Path
) -> None:
    """Stored PID built on v1, validated against v2 fixture → version_changed."""
    v1 = FakeOsmClient.from_fixture_file(fixture_dir / "node-2641352539.json")
    v2 = FakeOsmClient.from_fixture_file(
        fixture_dir / "node-2641352539--v2-bumped.json"
    )
    stored_pid = generate(ElementType.NODE, 2641352539, v1, tags=["amenity"])
    stored = serialize(stored_pid)

    with make_client(v2) as c:  # type: ignore[operator]
        r = c.get(f"/validate?id={_encoded(stored)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "changed"
    assert body["version"] == 8  # bumped
    assert body["element_id"] == 2641352539
    assert body["changed_reason"]["version_changed"] is True
    # The v2 fixture has identical tags + no children, so only version
    # is expected to differ.
    assert body["changed_reason"]["child_changed"] is False
    assert body["changed_reason"]["tag_changed"] is False
    assert "Last-Modified" in r.headers


def test_validate_deleted(
    make_client: object, fixture_dir: Path
) -> None:
    """A soft-deleted (visible=false) element validates as ``deleted``."""
    deleted = FakeOsmClient.from_fixture_file(
        fixture_dir / "node-deleted-example.json"
    )
    # Stored PID is hand-built against the deleted element's id — there's
    # no live v1 to call generate() on, so we synthesise the stored string
    # from the documented baseline version in the fixture's _meta block
    # (v3 in node-deleted-example.json; the current v4 is the deletion).
    stored = "node/1234567890@3"

    with make_client(deleted) as c:  # type: ignore[operator]
        r = c.get(f"/validate?id={_encoded(stored)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "deleted"
    assert body["element_type"] == "node"
    assert body["element_id"] == 1234567890
    assert body.get("persistent_id") is None
    assert "Last-Modified" in r.headers


def test_validate_unknown(
    make_client: object, fixture_dir: Path
) -> None:
    """An id absent from the fixture client validates as ``unknown``."""
    empty = FakeOsmClient.from_fixture_file(fixture_dir / "unknown-id.json")
    stored = "node/999999999999@1"

    with make_client(empty) as c:  # type: ignore[operator]
        r = c.get(f"/validate?id={_encoded(stored)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "unknown"
    for k in ("persistent_id", "element_type", "element_id", "version"):
        assert body.get(k) is None
    # No Last-Modified header on unknown (no timestamp available).
    assert "Last-Modified" not in r.headers


def test_validate_malformed_returns_422(client: TestClient) -> None:
    """Unparseable input -> 422 with ``{"status": "malformed"}``."""
    r = client.get("/validate?id=this-is-not-an-osmpid")
    assert r.status_code == 422
    assert r.json() == {"status": "malformed"}


def test_validate_missing_id_returns_422(client: TestClient) -> None:
    """Missing required ``id`` query param -> FastAPI 422."""
    r = client.get("/validate")
    assert r.status_code == 422


def test_validate_way_with_children_unchanged(
    make_client: object, fixture_dir: Path
) -> None:
    """A way + its children round-trips: validate-after-generate is unchanged."""
    way_client = FakeOsmClient.from_fixture_file(
        fixture_dir / "way-with-children.json"
    )
    pid = generate(ElementType.WAY, 99887766, way_client, tags=["amenity"])
    stored = serialize(pid)

    with make_client(way_client) as c:  # type: ignore[operator]
        r = c.get(f"/validate?id={_encoded(stored)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "unchanged"
    assert body["element_type"] == "way"
    assert body["element_id"] == 99887766
    assert body["version"] == 12
    assert body["latest_child_timestamp"] == "2026-03-10T08:00:00Z"
