"""Tests for ``GET /generate`` — exercised against WP-F fixture-backed clients."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from osmpid_core import FakeOsmClient


def test_generate_node(client: TestClient) -> None:
    """A node has no children -> no ``latest_child_timestamp`` in response."""
    r = client.get("/generate?type=node&id=2641352539")
    assert r.status_code == 200
    body = r.json()
    assert body["element_type"] == "node"
    assert body["element_id"] == 2641352539
    # The merged fixture client carries the v2-bumped state (v8) for this id.
    assert body["version"] in (7, 8)
    assert body["persistent_id"].startswith(f"node/2641352539@{body['version']}")
    assert body.get("latest_child_timestamp") is None


def test_generate_way_has_timestamp(
    make_client: object, fixture_dir: Path
) -> None:
    """Way has children -> ``latest_child_timestamp`` reflects the max."""
    way_client = FakeOsmClient.from_fixture_file(
        fixture_dir / "way-with-children.json"
    )
    with make_client(way_client) as c:  # type: ignore[operator]
        r = c.get("/generate?type=way&id=99887766")
    assert r.status_code == 200
    body = r.json()
    assert body["element_type"] == "way"
    assert body["element_id"] == 99887766
    assert body["version"] == 12
    assert body["latest_child_timestamp"] == "2026-03-10T08:00:00Z"
    assert body["persistent_id"] == "way/99887766@12;2026-03-10T08:00:00Z"


def test_generate_with_tags_keyonly(
    make_client: object, fixture_dir: Path
) -> None:
    """``tags=amenity`` -> key-only tag embedded in the serialized OSMPID."""
    way_client = FakeOsmClient.from_fixture_file(
        fixture_dir / "way-with-children.json"
    )
    with make_client(way_client) as c:  # type: ignore[operator]
        r = c.get("/generate?type=way&id=99887766&tags=amenity")
    assert r.status_code == 200
    body = r.json()
    assert body["persistent_id"].endswith("?amenity")
    # ``value`` is omitted (not null) when the Tag carries only a key —
    # the contract's Tag schema marks ``value`` optional, not nullable.
    assert body["tags"] == [{"key": "amenity"}]


def test_generate_with_tags_keyvalue(
    make_client: object, fixture_dir: Path
) -> None:
    """``tags=amenity=restaurant,building=yes`` -> mixed tags preserved in order."""
    way_client = FakeOsmClient.from_fixture_file(
        fixture_dir / "way-with-children.json"
    )
    with make_client(way_client) as c:  # type: ignore[operator]
        r = c.get(
            "/generate?type=way&id=99887766&tags=amenity=restaurant,building=yes"
        )
    assert r.status_code == 200
    body = r.json()
    assert body["persistent_id"].endswith("?amenity=restaurant&building=yes")
    # Both tags have values so both fields are present.
    assert body["tags"] == [
        {"key": "amenity", "value": "restaurant"},
        {"key": "building", "value": "yes"},
    ]


def test_generate_not_found(
    make_client: object, fixture_dir: Path
) -> None:
    """An id absent from the fixture client -> core raises ValueError -> 404."""
    empty = FakeOsmClient.from_fixture_file(fixture_dir / "unknown-id.json")
    with make_client(empty) as c:  # type: ignore[operator]
        r = c.get("/generate?type=node&id=999999999999")
    assert r.status_code == 404
    body = r.json()
    assert body["error"] == "not_found"


def test_generate_invalid_type(client: TestClient) -> None:
    """``type=banana`` -> FastAPI 422 from enum validation."""
    r = client.get("/generate?type=banana&id=1")
    assert r.status_code == 422


def test_generate_invalid_id(client: TestClient) -> None:
    """``id=0`` violates ``minimum: 1`` -> 422."""
    r = client.get("/generate?type=node&id=0")
    assert r.status_code == 422


def test_generate_missing_params(client: TestClient) -> None:
    """No ``type`` -> 422."""
    r = client.get("/generate?id=1")
    assert r.status_code == 422


def test_generate_relation_with_tags(
    make_client: object, fixture_dir: Path
) -> None:
    """Relation behaves like way (has children -> has timestamp)."""
    rel_client = FakeOsmClient.from_fixture_file(
        fixture_dir / "relation-2level.json"
    )
    with make_client(rel_client) as c:  # type: ignore[operator]
        r = c.get("/generate?type=relation&id=445566&tags=type=multipolygon")
    assert r.status_code == 200
    body = r.json()
    assert body["element_type"] == "relation"
    assert body["element_id"] == 445566
    assert body["latest_child_timestamp"] is not None
    assert body["persistent_id"].endswith("?type=multipolygon")


def test_generate_invalid_tag_returns_422(
    make_client: object, fixture_dir: Path
) -> None:
    """A tag key not present on the live element -> 422 invalid_tags."""
    way_client = FakeOsmClient.from_fixture_file(
        fixture_dir / "way-with-children.json"
    )
    with make_client(way_client) as c:  # type: ignore[operator]
        r = c.get("/generate?type=way&id=99887766&tags=nope_not_here")
    assert r.status_code == 422
    body = r.json()
    assert body["error"] == "invalid_tags"
