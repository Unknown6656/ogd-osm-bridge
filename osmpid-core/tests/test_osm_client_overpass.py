"""Tests for :class:`osmpid_core.osm_client.OverpassClient`.

These tests stub the Overpass HTTP endpoint with :mod:`respx`. They never
touch the network; the fixture JSON is fed back as the canned response so
the client's parsing/retry behaviour can be exercised deterministically.

The companion :class:`OsmApiClient` is exercised here too — its on-the-wire
shape is the same (an ``elements`` array under a JSON root), so a single
test module avoids duplicated scaffolding.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx
from osmpid_core.model import ElementType
from osmpid_core.osm_client import (
    OsmApiClient,
    OsmClient,
    OverpassClient,
)
from osmpid_core.osm_client.overpass import (
    BASE_BACKOFF,
    DEFAULT_ENDPOINT,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
OSM_FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "osm"


def _fixture(name: str) -> dict[str, object]:
    path = OSM_FIXTURE_DIR / name
    with path.open(encoding="utf-8") as fh:
        data: dict[str, object] = json.load(fh)
    return data


@pytest.fixture
def sleep_calls() -> list[float]:
    """Spy that captures backoff durations without sleeping for real."""
    return []


@pytest.fixture
def overpass(sleep_calls: list[float]) -> OverpassClient:
    """Construct an Overpass client with a non-blocking sleep stub."""
    return OverpassClient(sleep=sleep_calls.append)


class TestProtocolConformance:
    def test_overpass_satisfies_protocol(self, overpass: OverpassClient) -> None:
        assert isinstance(overpass, OsmClient)

    def test_osm_api_satisfies_protocol(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        assert isinstance(client, OsmClient)


class TestGetElementAndChildren:
    @respx.mock
    def test_parses_baseline_node(self, overpass: OverpassClient) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("node-2641352539.json"))
        )
        root, children = overpass.get_element_and_children(ElementType.NODE, 2641352539)
        assert root is not None
        assert root.element_id == 2641352539
        assert root.version == 7
        assert root.tags == {"amenity": "bar", "name": "Example Bar"}
        assert children == []

    @respx.mock
    def test_unknown_id_returns_none(self, overpass: OverpassClient) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("unknown-id.json"))
        )
        root, children = overpass.get_element_and_children(ElementType.NODE, 999999999999)
        assert root is None
        assert children == []

    @respx.mock
    def test_deleted_node_visible_false(self, overpass: OverpassClient) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("node-deleted-example.json"))
        )
        root, _ = overpass.get_element_and_children(ElementType.NODE, 1234567890)
        assert root is not None
        assert root.visible is False

    @respx.mock
    def test_user_agent_header_is_sent(self, overpass: OverpassClient) -> None:
        route = respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("node-2641352539.json"))
        )
        overpass.get_element_and_children(ElementType.NODE, 2641352539)
        assert route.called
        sent = route.calls.last.request
        assert sent.headers["User-Agent"].startswith("osmpid/")

    @respx.mock
    def test_way_returns_root_and_children_in_single_request(
        self, overpass: OverpassClient
    ) -> None:
        route = respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("way-with-children.json"))
        )
        root, children = overpass.get_element_and_children(ElementType.WAY, 99887766)
        assert root is not None
        assert root.element_id == 99887766
        assert root.element_type is ElementType.WAY
        assert {c.element_id for c in children} == {
            1111111101,
            1111111102,
            1111111103,
            1111111104,
        }
        # Only one HTTP request should have been made.
        assert route.call_count == 1

    @respx.mock
    def test_node_returns_root_and_empty_children_in_single_request(
        self, overpass: OverpassClient
    ) -> None:
        route = respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("node-2641352539.json"))
        )
        root, children = overpass.get_element_and_children(ElementType.NODE, 2641352539)
        assert root is not None
        assert root.element_id == 2641352539
        assert root.element_type is ElementType.NODE
        assert children == []
        assert route.call_count == 1

    @respx.mock
    def test_missing_root_falls_back_to_second_query(self, overpass: OverpassClient) -> None:
        """If the recurse response omits the root, fetch it separately."""
        # First call: recurse query returns only children, no root.
        # Second call: dedicated single-element query returns the root.
        respx.post(DEFAULT_ENDPOINT).mock(
            side_effect=[
                httpx.Response(
                    200,
                    json={
                        "elements": [
                            {
                                "type": "node",
                                "id": 1111111101,
                                "version": 1,
                                "timestamp": "2026-01-01T00:00:00Z",
                                "visible": True,
                            }
                        ]
                    },
                ),
                httpx.Response(200, json=_fixture("way-with-children.json")),
            ]
        )
        root, children = overpass.get_element_and_children(ElementType.WAY, 99887766)
        assert root is not None
        assert root.element_id == 99887766
        assert len(children) == 1


class TestRetryAndBackoff:
    @respx.mock
    def test_429_then_success_uses_exponential_backoff(
        self,
        overpass: OverpassClient,
        sleep_calls: list[float],
    ) -> None:
        # respx supports a side_effect list for sequential responses.
        respx.post(DEFAULT_ENDPOINT).mock(
            side_effect=[
                httpx.Response(429, text="slow down"),
                httpx.Response(429, text="still slow"),
                httpx.Response(200, json=_fixture("node-2641352539.json")),
            ]
        )
        root, _ = overpass.get_element_and_children(ElementType.NODE, 2641352539)
        assert root is not None
        assert root.element_id == 2641352539
        # Two retries → two backoff sleeps with growing duration.
        assert sleep_calls == [BASE_BACKOFF, BASE_BACKOFF * 2]

    @respx.mock
    def test_504_retried_then_raises_after_max_attempts(
        self,
        overpass: OverpassClient,
        sleep_calls: list[float],
    ) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(return_value=httpx.Response(504, text="gateway timeout"))
        with pytest.raises(httpx.HTTPStatusError):
            overpass.get_element_and_children(ElementType.NODE, 1)
        # MAX_ATTEMPTS = 3 → 2 backoff sleeps before the final raise.
        assert sleep_calls == [BASE_BACKOFF, BASE_BACKOFF * 2]

    @respx.mock
    def test_non_retryable_4xx_raises_immediately(
        self,
        overpass: OverpassClient,
        sleep_calls: list[float],
    ) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(return_value=httpx.Response(400, text="bad request"))
        with pytest.raises(httpx.HTTPStatusError):
            overpass.get_element_and_children(ElementType.NODE, 1)
        assert sleep_calls == []

    @respx.mock
    def test_non_object_response_rejected(self, overpass: OverpassClient) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(return_value=httpx.Response(200, json=[]))
        with pytest.raises(ValueError, match="JSON object"):
            overpass.get_element_and_children(ElementType.NODE, 1)


class TestLifecycle:
    @respx.mock
    def test_context_manager_closes_owned_client(self) -> None:
        respx.post(DEFAULT_ENDPOINT).mock(
            return_value=httpx.Response(200, json=_fixture("node-2641352539.json"))
        )
        with OverpassClient(sleep=lambda _: None) as client:
            root, _ = client.get_element_and_children(ElementType.NODE, 2641352539)
            assert root is not None
        # Second call after exit raises because the httpx client is closed.
        with pytest.raises(RuntimeError):
            client.get_element_and_children(ElementType.NODE, 2641352539)

    def test_borrowed_client_not_closed(self) -> None:
        borrowed = httpx.Client()
        try:
            wrapper = OverpassClient(client=borrowed, sleep=lambda _: None)
            wrapper.close()
            # Borrowed client must still be usable after wrapper.close().
            assert not borrowed.is_closed
        finally:
            borrowed.close()


# ---------------------------------------------------------------------------
# OsmApiClient — same contract, different transport.
# ---------------------------------------------------------------------------


OSM_API_ENDPOINT = "https://api.openstreetmap.org/api/0.6/"


class TestOsmApiClient:
    @respx.mock
    def test_node_uses_typed_single_url(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        route = respx.get(f"{OSM_API_ENDPOINT}node/2641352539.json").mock(
            return_value=httpx.Response(200, json=_fixture("node-2641352539.json"))
        )
        root, children = client.get_element_and_children(ElementType.NODE, 2641352539)
        assert root is not None
        assert children == []
        assert route.called
        sent = route.calls.last.request
        assert sent.headers["User-Agent"].startswith("osmpid/")

    @respx.mock
    def test_404_returns_none(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        respx.get(f"{OSM_API_ENDPOINT}node/999999999999.json").mock(
            return_value=httpx.Response(404, text="not found")
        )
        root, children = client.get_element_and_children(ElementType.NODE, 999999999999)
        assert root is None
        assert children == []

    @respx.mock
    def test_410_returns_none(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        respx.get(f"{OSM_API_ENDPOINT}node/42.json").mock(
            return_value=httpx.Response(410, text="gone")
        )
        root, _ = client.get_element_and_children(ElementType.NODE, 42)
        assert root is None

    @respx.mock
    def test_other_4xx_raises(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        respx.get(f"{OSM_API_ENDPOINT}node/42.json").mock(
            return_value=httpx.Response(403, text="forbidden")
        )
        with pytest.raises(httpx.HTTPStatusError):
            client.get_element_and_children(ElementType.NODE, 42)

    @respx.mock
    def test_way_full_single_request(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        route = respx.get(f"{OSM_API_ENDPOINT}way/99887766/full.json").mock(
            return_value=httpx.Response(200, json=_fixture("way-with-children.json"))
        )
        root, children = client.get_element_and_children(ElementType.WAY, 99887766)
        assert root is not None
        assert root.element_id == 99887766
        assert root.element_type is ElementType.WAY
        assert {c.element_id for c in children} == {
            1111111101,
            1111111102,
            1111111103,
            1111111104,
        }
        assert route.call_count == 1

    @respx.mock
    def test_node_single_request(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        route = respx.get(f"{OSM_API_ENDPOINT}node/2641352539.json").mock(
            return_value=httpx.Response(200, json=_fixture("node-2641352539.json"))
        )
        root, children = client.get_element_and_children(ElementType.NODE, 2641352539)
        assert root is not None
        assert root.element_id == 2641352539
        assert children == []
        assert route.call_count == 1

    @respx.mock
    def test_way_full_404_returns_none(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        respx.get(f"{OSM_API_ENDPOINT}way/999999999999/full.json").mock(
            return_value=httpx.Response(404, text="not found")
        )
        root, children = client.get_element_and_children(ElementType.WAY, 999999999999)
        assert root is None
        assert children == []

    @respx.mock
    def test_429_then_success_with_backoff(self) -> None:
        sleep_calls: list[float] = []
        client = OsmApiClient(sleep=sleep_calls.append)
        respx.get(f"{OSM_API_ENDPOINT}node/2641352539.json").mock(
            side_effect=[
                httpx.Response(429, text="slow"),
                httpx.Response(200, json=_fixture("node-2641352539.json")),
            ]
        )
        root, _ = client.get_element_and_children(ElementType.NODE, 2641352539)
        assert root is not None
        assert sleep_calls == [BASE_BACKOFF]

    @respx.mock
    def test_non_object_payload_rejected(self) -> None:
        client = OsmApiClient(sleep=lambda _: None)
        respx.get(f"{OSM_API_ENDPOINT}node/1.json").mock(return_value=httpx.Response(200, json=[]))
        with pytest.raises(ValueError, match="JSON object"):
            client.get_element_and_children(ElementType.NODE, 1)

    def test_endpoint_normalised_with_trailing_slash(self) -> None:
        client = OsmApiClient(
            endpoint="https://example.com/api/0.6",
            sleep=lambda _: None,
        )
        assert client.endpoint.endswith("/")
        client.close()

    def test_context_manager_closes(self) -> None:
        with OsmApiClient(sleep=lambda _: None) as client:
            pass
        with pytest.raises(RuntimeError):
            client.get_element_and_children(ElementType.NODE, 1)
