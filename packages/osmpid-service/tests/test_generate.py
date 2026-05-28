"""Tests for ``GET /generate``."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_generate_node(client: TestClient) -> None:
    """A node has no children -> no ``latest_child_timestamp`` in response."""
    r = client.get("/generate?type=node&id=2641352530")
    assert r.status_code == 200
    body = r.json()
    assert body["element_type"] == "node"
    assert body["element_id"] == 2641352530
    assert body["version"] == 1
    assert body["persistent_id"] == "node/2641352530@1"
    assert body.get("latest_child_timestamp") is None


def test_generate_way_has_timestamp(client: TestClient) -> None:
    """Way has children -> mock fills ``latest_child_timestamp``."""
    r = client.get("/generate?type=way&id=99887766")
    assert r.status_code == 200
    body = r.json()
    assert body["element_type"] == "way"
    assert body["latest_child_timestamp"] is not None
    assert body["latest_child_timestamp"].endswith("Z")
    assert body["persistent_id"].startswith("way/99887766@1;")


def test_generate_with_tags_keyonly(client: TestClient) -> None:
    """``tags=amenity`` -> key-only tag in the serialized OSMPID."""
    r = client.get("/generate?type=way&id=99887766&tags=amenity")
    assert r.status_code == 200
    body = r.json()
    assert body["persistent_id"].endswith("?amenity")
    assert body["tags"] == [{"key": "amenity", "value": None}]


def test_generate_with_tags_keyvalue(client: TestClient) -> None:
    """``tags=amenity=bar,building`` -> mixed tags preserved in order."""
    r = client.get("/generate?type=way&id=99887766&tags=amenity=bar,building")
    assert r.status_code == 200
    body = r.json()
    assert body["persistent_id"].endswith("?amenity=bar&building")
    assert body["tags"] == [
        {"key": "amenity", "value": "bar"},
        {"key": "building", "value": None},
    ]


def test_generate_not_found(client: TestClient) -> None:
    """element_id ending in 9 => mock raises LookupError -> 404."""
    r = client.get("/generate?type=node&id=99")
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


def test_generate_relation_with_tags(client: TestClient) -> None:
    """Relation behaves like way (has children -> has timestamp)."""
    r = client.get("/generate?type=relation&id=445566&tags=route=hiking")
    assert r.status_code == 200
    body = r.json()
    assert body["element_type"] == "relation"
    assert body["latest_child_timestamp"] is not None
