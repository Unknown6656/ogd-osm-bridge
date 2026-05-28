"""Tests for OSMPID generation."""

import pytest
import responses

from osmpid import OSMAPIClient, OSMElementType, generate_osmpid
from osmpid.exceptions import DeletedError, NotFoundError
from .conftest import read_fixture

BASE_URL = "https://www.openstreetmap.org/api/0.6"


@pytest.fixture
def client():
    c = OSMAPIClient(rate_per_second=1000)
    yield c
    c.close()


class TestGenerateNode:
    @responses.activate
    def test_generate_node(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        ospid = generate_osmpid(OSMElementType.NODE, 2641352539, client=client)
        assert ospid.element_type == OSMElementType.NODE
        assert ospid.osm_id == 2641352539
        assert ospid.version_number == 7
        assert ospid.tags == {"amenity": "bar", "name": "Test Bar"}

    @responses.activate
    def test_generate_with_custom_tags(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        ospid = generate_osmpid(
            OSMElementType.NODE, 2641352539, client=client, tags={"amenity": None}
        )
        assert ospid.tags == {"amenity": None}


class TestGenerateWay:
    @responses.activate
    def test_generate_way(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/way/99887766/full.xml",
            body=read_fixture("way_full.xml"),
            status=200,
        )
        ospid = generate_osmpid(OSMElementType.WAY, 99887766, client=client)
        assert ospid.element_type == OSMElementType.WAY
        assert ospid.osm_id == 99887766
        assert ospid.version_number == 12
        # Latest timestamp should be from node 3 (newest child)
        import datetime
        assert ospid.timestamp == datetime.datetime(
            2026, 3, 11, 14, 30, 0, tzinfo=datetime.timezone.utc
        )


class TestGenerateErrors:
    @responses.activate
    def test_not_found_raises(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/9999999999.xml",
            body=read_fixture("node_not_found.xml"),
            status=404,
        )
        with pytest.raises(NotFoundError):
            generate_osmpid(OSMElementType.NODE, 9999999999, client=client)

    @responses.activate
    def test_deleted_raises(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node_deleted.xml"),
            status=200,
        )
        with pytest.raises(DeletedError):
            generate_osmpid(OSMElementType.NODE, 2641352539, client=client)
