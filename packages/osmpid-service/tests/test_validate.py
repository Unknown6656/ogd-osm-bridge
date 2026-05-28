"""Tests for ``GET /validate`` — covers all five ValidationStatus branches."""

from __future__ import annotations

import urllib.parse

from fastapi.testclient import TestClient


def _encoded(s: str) -> str:
    """URL-encode the OSMPID id parameter (matches the contract example)."""
    return urllib.parse.quote(s, safe="")


def test_validate_unchanged(client: TestClient) -> None:
    """element_id ending in 0 => mock returns ``unchanged``."""
    pid = "node/2641352530@7;2026-03-12T10:15:00Z?amenity"
    r = client.get(f"/validate?id={_encoded(pid)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "unchanged"
    assert body["element_type"] == "node"
    assert body["element_id"] == 2641352530
    assert body["version"] == 7
    assert body["persistent_id"].startswith("node/2641352530@7")
    # Last-Modified header present in RFC 7231 format.
    assert "Last-Modified" in r.headers
    assert r.headers["Last-Modified"].endswith("GMT")


def test_validate_changed(client: TestClient) -> None:
    """element_id ending in 1 => mock returns ``changed`` with all reasons."""
    pid = "node/2641352531@7;2026-03-12T10:15:00Z?amenity"
    r = client.get(f"/validate?id={_encoded(pid)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "changed"
    assert body["version"] == 8  # mock bumps version by 1
    assert body["changed_reason"] == {
        "version_changed": True,
        "child_changed": True,
        "tag_changed": True,
    }
    assert body["latest_child_timestamp"].endswith("Z")
    assert "Last-Modified" in r.headers


def test_validate_deleted(client: TestClient) -> None:
    """element_id ending in 2 => ``deleted``; only element_type + id in body."""
    pid = "way/123452@4;2026-01-01T00:00:00Z"
    r = client.get(f"/validate?id={_encoded(pid)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "deleted"
    assert body["element_type"] == "way"
    assert body["element_id"] == 123452
    assert "persistent_id" not in body or body.get("persistent_id") is None


def test_validate_unknown(client: TestClient) -> None:
    """element_id ending in 3 => ``unknown``; body is just ``status``."""
    pid = "node/123453@1"
    r = client.get(f"/validate?id={_encoded(pid)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "unknown"
    # All other fields are absent or null.
    for k in ("persistent_id", "element_type", "element_id", "version"):
        assert body.get(k) is None


def test_validate_malformed_returns_422(client: TestClient) -> None:
    """Unparseable input -> 422 with ``{"status": "malformed"}``."""
    r = client.get("/validate?id=this-is-not-an-osmpid")
    assert r.status_code == 422
    assert r.json() == {"status": "malformed"}


def test_validate_missing_id_returns_422(client: TestClient) -> None:
    """Missing required ``id`` query param -> FastAPI 422."""
    r = client.get("/validate")
    assert r.status_code == 422


def test_validate_node_without_timestamp(client: TestClient) -> None:
    """A node OSMPID with no timestamp must validate cleanly (grammar allows)."""
    pid = "node/2641352530@7"
    r = client.get(f"/validate?id={_encoded(pid)}")
    assert r.status_code == 200
    assert r.json()["status"] == "unchanged"


def test_validate_with_tags(client: TestClient) -> None:
    """Tags in the OSMPID must round-trip into the serialized response."""
    pid = "node/2641352530@7?amenity=bar&building"
    r = client.get(f"/validate?id={_encoded(pid)}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "unchanged"
    # Serializer should preserve the tag list.
    assert body["persistent_id"].endswith("?amenity=bar&building")
