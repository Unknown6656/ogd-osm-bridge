"""Tests for OSMPID validation."""

import pytest
import responses

from osmpid import OSMAPIClient, OSMElementType, validate_osmpid, ValidationStatus
from .conftest import read_fixture

BASE_URL = "https://www.openstreetmap.org/api/0.6"


@pytest.fixture
def client():
    c = OSMAPIClient(rate_per_second=1000)
    yield c
    c.close()


class TestValidationStatus:
    @responses.activate
    def test_unchanged_node(self, client):
        """Node with matching version and no tags to check is unchanged."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        result = validate_osmpid("node/2641352539@7", client=client)
        assert result.status == ValidationStatus.UNCHANGED

    @responses.activate
    def test_changed_version(self, client):
        """Node version stored as 5, but current version is 7."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),  # version=7, visible=true
            status=200,
        )
        result = validate_osmpid("node/2641352539@5", client=client)
        assert result.status == ValidationStatus.CHANGED
        assert result.current_version == 7

    @responses.activate
    def test_unknown_element(self, client):
        """Element that never existed."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/9999999999.xml",
            body=read_fixture("node_not_found.xml"),
            status=404,
        )
        result = validate_osmpid("node/9999999999@1", client=client)
        assert result.status == ValidationStatus.UNKNOWN

    @responses.activate
    def test_deleted_element(self, client):
        """Element that was deleted."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node_deleted.xml"),
            status=200,
        )
        result = validate_osmpid("node/2641352539@7", client=client)
        assert result.status == ValidationStatus.DELETED

    def test_malformed_string(self, client):
        """Invalid OSMPID format."""
        result = validate_osmpid("not-a-valid-id", client=client)
        assert result.status == ValidationStatus.MALFORMED

    @responses.activate
    def test_changed_child_timestamp(self, client):
        """Way version unchanged but a child node was updated."""
        # Fetch element — version is still 12
        responses.add(
            responses.GET,
            f"{BASE_URL}/way/99887766.xml",
            body=read_fixture("way.xml"),
            status=200,
        )
        # Fetch full — node 3 has a newer timestamp
        responses.add(
            responses.GET,
            f"{BASE_URL}/way/99887766/full.xml",
            body=read_fixture("way_changed_node.xml"),
            status=200,
        )
        # Stored timestamp is before the node 3 update
        result = validate_osmpid(
            "way/99887766@12;2026-03-10T12:00:00Z",
            client=client,
        )
        assert result.status == ValidationStatus.CHANGED
        if result.new_osmpid:
            assert result.new_osmpid.version_number == 12

    @responses.activate
    def test_unchanged_with_tags(self, client):
        """Element has matching tags."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        result = validate_osmpid(
            "node/2641352539@7?amenity=bar",
            client=client,
        )
        assert result.status == ValidationStatus.UNCHANGED

    @responses.activate
    def test_changed_tag_value(self, client):
        """Tag value does not match."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),  # has amenity=bar
            status=200,
        )
        result = validate_osmpid(
            "node/2641352539@7?amenity=restaurant",
            client=client,
        )
        assert result.status == ValidationStatus.CHANGED

    @responses.activate
    def test_changed_missing_tag(self, client):
        """Expected tag key is missing from element."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),  # has amenity=bar, name=Test Bar
            status=200,
        )
        result = validate_osmpid(
            "node/2641352539@7?phone",
            client=client,
        )
        assert result.status == ValidationStatus.CHANGED

    @responses.activate
    def test_validation_result_has_new_osmpid(self, client):
        """Changed result includes updated OSMPID."""
        responses.add(
            responses.GET,
            f"{BASE_URL}/node/2641352539.xml",
            body=read_fixture("node.xml"),
            status=200,
        )
        result = validate_osmpid("node/2641352539@5", client=client)
        assert result.status == ValidationStatus.CHANGED
        assert result.new_osmpid is not None
        assert result.new_osmpid.version_number == 7
