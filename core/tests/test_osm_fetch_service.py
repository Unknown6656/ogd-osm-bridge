from datetime import datetime, timezone
from typing import Callable

import httpx
import pytest

from osmpid import Tag
from osmpid.osm_fetch_service import OsmFetchService


def make_service(handler: Callable[[httpx.Request], httpx.Response]) -> OsmFetchService:
    return OsmFetchService(
        client=httpx.Client(transport=httpx.MockTransport(handler))
    )


# --- get_element: nodes ----------------------------------------------------


def test_get_element_current_node_parses_all_fields():
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        return httpx.Response(
            200,
            json={
                "elements": [
                    {
                        "type": "node",
                        "id": 2641352539,
                        "version": 7,
                        "timestamp": "2026-01-15T10:30:00Z",
                        "tags": {"amenity": "bar", "name": "Foo"},
                    }
                ]
            },
        )

    el = make_service(handler).get_element("node", 2641352539)

    # Nodes don't trigger a /full walk.
    assert seen_urls == [
        "https://api.openstreetmap.org/api/0.6/node/2641352539.json"
    ]
    assert el is not None
    assert el.type == "node"
    assert el.id == 2641352539
    assert el.version == 7
    assert el.visible is True  # field absent in OSM JSON when visible
    assert el.latest_child_timestamp is None  # node = terminal element
    assert set(el.tags) == {Tag("amenity", "bar"), Tag("name", "Foo")}


def test_get_element_unknown_returns_none():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    assert make_service(handler).get_element("node", 9999) is None


def test_get_element_deleted_falls_back_to_history():
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/history.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "node",
                            "id": 5,
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                            "tags": {"foo": "bar"},
                        },
                        {
                            "type": "node",
                            "id": 5,
                            "version": 2,
                            "timestamp": "2026-02-01T00:00:00Z",
                            "visible": False,
                        },
                    ]
                },
            )
        return httpx.Response(410)

    el = make_service(handler).get_element("node", 5)

    assert el is not None
    assert el.version == 2
    assert el.visible is False
    # No descendant walk for a deleted element.
    assert el.latest_child_timestamp is None


def test_get_element_specific_version_does_not_follow_410_to_history():
    # 410 is only a "deleted" signal on the current endpoint; for a
    # specific version it should propagate as an HTTP error.
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(410)

    with pytest.raises(httpx.HTTPStatusError):
        make_service(handler).get_element("node", 5, version=1)


def test_get_element_server_error_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    with pytest.raises(httpx.HTTPStatusError):
        make_service(handler).get_element("node", 1)


# --- get_element: ways -----------------------------------------------------


def _way_full_response(way_id: int) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "elements": [
                {"type": "node", "id": 1, "version": 1, "timestamp": "2026-01-01T00:00:00Z"},
                {"type": "node", "id": 2, "version": 1, "timestamp": "2026-03-15T12:00:00Z"},
                {"type": "node", "id": 3, "version": 1, "timestamp": "2026-02-01T00:00:00Z"},
                # The way itself — must be excluded from the max even though
                # its timestamp is the most recent of the payload.
                {
                    "type": "way",
                    "id": way_id,
                    "version": 5,
                    "timestamp": "2030-01-01T00:00:00Z",
                },
            ]
        },
    )


def test_get_element_current_way_populates_latest_child_timestamp():
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/way/100.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "way",
                            "id": 100,
                            "version": 5,
                            "timestamp": "2026-04-01T00:00:00Z",
                            "tags": {"highway": "residential"},
                        }
                    ]
                },
            )
        if url.endswith("/way/100/full.json"):
            return _way_full_response(100)
        raise AssertionError(f"unexpected url: {url}")

    el = make_service(handler).get_element("way", 100)

    assert el is not None
    assert el.type == "way"
    assert el.id == 100
    assert el.version == 5
    # latest_child_timestamp is the max over CHILD nodes — the way itself
    # is excluded from the max even though its own ts is more recent.
    assert el.latest_child_timestamp == datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
    assert el.tags == [Tag("highway", "residential")]


def test_get_element_specific_version_uses_versioned_url():
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        seen_urls.append(url)
        if url.endswith("/way/99887766/12.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "way",
                            "id": 99887766,
                            "version": 12,
                            "timestamp": "2026-03-10T08:00:00Z",
                        }
                    ]
                },
            )
        if url.endswith("/way/99887766/full.json"):
            return _way_full_response(99887766)
        raise AssertionError(f"unexpected url: {url}")

    el = make_service(handler).get_element("way", 99887766, version=12)

    assert "https://api.openstreetmap.org/api/0.6/way/99887766/12.json" in seen_urls
    assert el is not None
    assert el.version == 12  # from the versioned endpoint, not current
    assert el.tags == []
    # latest_child_timestamp comes from CURRENT children regardless of the
    # historic version requested.
    assert el.latest_child_timestamp == datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)


# --- get_element: relations ------------------------------------------------


def test_get_element_relation_walks_sub_relations_for_latest_child_ts():
    # Relation 10 contains node 1 + sub-relation 20.
    # Sub-relation 20 contains node 2 (latest timestamp anywhere in the tree).
    # /full does not inline sub-relations, so the fetcher must call
    # /relation/20/full separately.
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/relation/10.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "relation",
                            "id": 10,
                            "version": 1,
                            "timestamp": "2026-02-01T00:00:00Z",
                            "tags": {"type": "multipolygon"},
                        }
                    ]
                },
            )
        if url.endswith("/relation/10/full.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {"type": "node", "id": 1, "version": 1, "timestamp": "2026-01-01T00:00:00Z"},
                        {
                            "type": "relation",
                            "id": 10,
                            "version": 1,
                            "timestamp": "2026-02-01T00:00:00Z",
                            "members": [
                                {"type": "node", "ref": 1, "role": ""},
                                {"type": "relation", "ref": 20, "role": ""},
                            ],
                        },
                    ]
                },
            )
        if url.endswith("/relation/20/full.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {"type": "node", "id": 2, "version": 1, "timestamp": "2026-05-01T00:00:00Z"},
                        {
                            "type": "relation",
                            "id": 20,
                            "version": 1,
                            "timestamp": "2026-03-01T00:00:00Z",
                            "members": [{"type": "node", "ref": 2, "role": ""}],
                        },
                    ]
                },
            )
        raise AssertionError(f"unexpected url: {url}")

    el = make_service(handler).get_element("relation", 10)
    assert el is not None
    assert el.latest_child_timestamp == datetime(2026, 5, 1, tzinfo=timezone.utc)


def test_get_element_relation_excludes_root_self_from_latest_child_ts():
    # Lone relation with no members — root's own timestamp must not leak through.
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/relation/42.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "relation",
                            "id": 42,
                            "version": 1,
                            "timestamp": "2030-01-01T00:00:00Z",
                        }
                    ]
                },
            )
        if url.endswith("/relation/42/full.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "relation",
                            "id": 42,
                            "version": 1,
                            "timestamp": "2030-01-01T00:00:00Z",
                            "members": [],
                        }
                    ]
                },
            )
        raise AssertionError(f"unexpected url: {url}")

    el = make_service(handler).get_element("relation", 42)
    assert el is not None
    assert el.latest_child_timestamp is None


def test_get_element_relation_breaks_cycles():
    # 10 → 20 → 10. Each relation's /full must be fetched at most once.
    full_visit_count: dict[str, int] = {"10": 0, "20": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/relation/10.json"):
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "relation",
                            "id": 10,
                            "version": 1,
                            "timestamp": "2026-02-01T00:00:00Z",
                        }
                    ]
                },
            )
        if url.endswith("/relation/10/full.json"):
            full_visit_count["10"] += 1
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "relation",
                            "id": 10,
                            "version": 1,
                            "timestamp": "2026-02-01T00:00:00Z",
                            "members": [{"type": "relation", "ref": 20, "role": ""}],
                        }
                    ]
                },
            )
        if url.endswith("/relation/20/full.json"):
            full_visit_count["20"] += 1
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "type": "relation",
                            "id": 20,
                            "version": 1,
                            "timestamp": "2026-03-01T00:00:00Z",
                            "members": [{"type": "relation", "ref": 10, "role": ""}],
                        }
                    ]
                },
            )
        raise AssertionError(f"unexpected url: {url}")

    el = make_service(handler).get_element("relation", 10)
    assert el is not None
    # Latest is relation 20's own timestamp (root 10 is excluded as self).
    assert el.latest_child_timestamp == datetime(2026, 3, 1, tzinfo=timezone.utc)
    # Each relation's /full fetched exactly once despite the cycle.
    assert full_visit_count == {"10": 1, "20": 1}
