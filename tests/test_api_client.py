"""Tests for OSM API client."""

import pytest
import responses

from osmpid import OSMAPIClient, OSMElementType
from osmpid.exceptions import NotFoundError, DeletedError, APIError
from .conftest import read_fixture

BASE_URL = "https://www.openstreetmap.org/api/0.6"


@pytest.fixture
def client():
    c = OSMAPIClient(rate_per_second=1000)
    yield c
    c.close()


class TestFetchElement:
    @responses.activate
    def test_fetch_node(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        elem = client.fetch_element(OSMElementType.NODE, 2641352539)
        assert elem.element_type == OSMElementType.NODE
        assert elem.element_id == 2641352539
        assert elem.version == 7
        assert elem.visible is True
        assert elem.tags == {"amenity": "bar", "name": "Test Bar"}

    @responses.activate
    def test_fetch_way(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/way/99887766.xml",
            body=read_fixture("way.xml"),
            status=200,
        )
        elem = client.fetch_element(OSMElementType.WAY, 99887766)
        assert elem.element_type == OSMElementType.WAY
        assert elem.node_refs == [1000000001, 1000000002, 1000000003]
        assert elem.tags == {"amenity": "restaurant", "name": "Test Restaurant"}

    @responses.activate
    def test_fetch_relation(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/relation/445566.xml",
            body=read_fixture("relation.xml"),
            status=200,
        )
        elem = client.fetch_element(OSMElementType.RELATION, 445566)
        assert elem.element_type == OSMElementType.RELATION
        assert elem.members is not None
        assert len(elem.members) == 2
        assert elem.members[0] == (OSMElementType.WAY, "outer", 99887766)
        assert elem.members[1] == (OSMElementType.NODE, "", 1000000001)


class TestFetchFull:
    @responses.activate
    def test_fetch_node_full(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        elements = client.fetch_full(OSMElementType.NODE, 2641352539)
        assert len(elements) == 1
        assert elements[0].element_id == 2641352539

    @responses.activate
    def test_fetch_way_full(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/way/99887766/full.xml",
            body=read_fixture("way_full.xml"),
            status=200,
        )
        elements = client.fetch_full(OSMElementType.WAY, 99887766)
        assert len(elements) == 4  # way + 3 nodes
        assert elements[0].element_type == OSMElementType.WAY
        assert elements[1].element_type == OSMElementType.NODE

    @responses.activate
    def test_fetch_relation_full(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/relation/445566/full.xml",
            body=read_fixture("relation_full.xml"),
            status=200,
        )
        elements = client.fetch_full(OSMElementType.RELATION, 445566)
        assert len(elements) == 5  # relation + way + 3 nodes
        assert elements[0].element_type == OSMElementType.RELATION


class TestErrorHandling:
    @responses.activate
    def test_not_found_raises(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/9999999999.xml",
            body=read_fixture("node_not_found.xml"),
            status=404,
        )
        with pytest.raises(NotFoundError):
            client.fetch_element(OSMElementType.NODE, 9999999999)

    @responses.activate
    def test_deleted_raises(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node_deleted.xml"),
            status=200,
        )
        elem = client.fetch_element(OSMElementType.NODE, 2641352539)
        assert elem.visible is False
