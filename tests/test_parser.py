"""Tests for OSMPID parsing and serialization."""

import datetime
import pytest

from osmpid import parse_osmpid, serialize_osmpid
from osmpid.exceptions import ParseError
from osmpid.models import OSMElementType


class TestParseNode:
    def test_node_minimal(self):
        result = parse_osmpid("node/2641352539@7")
        assert result.element_type == OSMElementType.NODE
        assert result.osm_id == 2641352539
        assert result.version_number == 7
        assert result.timestamp is None
        assert result.tags == {}

    def test_node_with_timestamp(self):
        result = parse_osmpid("node/2641352539@7;2026-03-12T10:15:00Z")
        assert result.timestamp == datetime.datetime(
            2026, 3, 12, 10, 15, 0, tzinfo=datetime.timezone.utc
        )

    def test_node_with_tags(self):
        result = parse_osmpid("node/2641352539@7?amenity=bar&building")
        assert result.tags == {"amenity": "bar", "building": None}

    def test_node_with_url_encoded_tags(self):
        result = parse_osmpid("node/2641352539@7?name=key%61value")
        assert result.tags == {"name": "keyavalue"}

    def test_node_full(self):
        result = parse_osmpid("node/2641352539@7;2026-03-12T10:15:00Z?amenity=bar&building&name=key%61value")
        assert result.element_type == OSMElementType.NODE
        assert result.osm_id == 2641352539
        assert result.version_number == 7
        assert result.timestamp == datetime.datetime(
            2026, 3, 12, 10, 15, 0, tzinfo=datetime.timezone.utc
        )
        assert result.tags == {"amenity": "bar", "building": None, "name": "keyavalue"}


class TestParseWay:
    def test_way_minimal(self):
        result = parse_osmpid("way/99887766@12")
        assert result.element_type == OSMElementType.WAY
        assert result.osm_id == 99887766
        assert result.version_number == 12

    def test_way_full(self):
        result = parse_osmpid("way/99887766@12;2026-03-10T08:00:00Z?amenity")
        assert result.element_type == OSMElementType.WAY
        assert result.timestamp == datetime.datetime(
            2026, 3, 10, 8, 0, 0, tzinfo=datetime.timezone.utc
        )
        assert result.tags == {"amenity": None}


class TestParseRelation:
    def test_relation_full(self):
        result = parse_osmpid("relation/445566@3;2026-03-01T14:30:00Z")
        assert result.element_type == OSMElementType.RELATION
        assert result.osm_id == 445566
        assert result.version_number == 3


class TestSerialize:
    def test_roundtrip_minimal(self):
        original = "node/2641352539@7"
        parsed = parse_osmpid(original)
        assert serialize_osmpid(parsed) == original

    def test_roundtrip_with_timestamp(self):
        original = "node/2641352539@7;2026-03-12T10:15:00Z"
        parsed = parse_osmpid(original)
        assert serialize_osmpid(parsed) == original

    def test_roundtrip_with_tags(self):
        original = "node/2641352539@7?amenity=bar"
        parsed = parse_osmpid(original)
        serialized = serialize_osmpid(parsed)
        assert serialized == original

    def test_roundtrip_full(self):
        original = "node/2641352539@7;2026-03-12T10:15:00Z?amenity=bar&building"
        parsed = parse_osmpid(original)
        serialized = serialize_osmpid(parsed)
        # Parse again to verify roundtrip works
        reparsed = parse_osmpid(serialized)
        assert reparsed.osm_id == parsed.osm_id
        assert reparsed.version_number == parsed.version_number
        assert reparsed.timestamp == parsed.timestamp

    def test_str_method(self):
        parsed = parse_osmpid("way/99887766@12;2026-03-10T08:00:00Z?amenity")
        assert str(parsed) == "way/99887766@12;2026-03-10T08:00:00Z?amenity"


class TestParseError:
    @pytest.mark.parametrize(
        "invalid",
        [
            "",
            "node",
            "node/123",
            "node/123@",
            "element/123@5",
            "node/abc@5",
            "node/123@abc",
            "node@5",
            "way/123@5;not-a-date",
        ],
    )
    def test_invalid_inputs_raise_parse_error(self, invalid):
        with pytest.raises(ParseError):
            parse_osmpid(invalid)

    def test_non_string_raises(self):
        with pytest.raises(ParseError):
            parse_osmpid(12345)
