"""Tests for recursive timestamp computation."""

import datetime
import pytest

from osmpid.models import OSMElementData, OSMElementType
from osmpid.recursion import compute_latest_timestamp


def _make_element(etype, eid, version, ts_str, visible=True, tags=None, node_refs=None, members=None):
    return OSMElementData(
        element_type=etype,
        element_id=eid,
        version=version,
        timestamp=datetime.datetime.fromisoformat(ts_str.replace("Z", "+00:00")),
        visible=visible,
        tags=tags or {},
        node_refs=node_refs,
        members=members,
    )


class TestNodeTimestamp:
    def test_single_node(self):
        elements = [_make_element(OSMElementType.NODE, 1, 1, "2026-03-12T10:15:00Z")]
        ts = compute_latest_timestamp(elements)
        assert ts == datetime.datetime(2026, 3, 12, 10, 15, 0, tzinfo=datetime.timezone.utc)


class TestWayTimestamp:
    def test_way_with_older_nodes(self):
        elements = [
            _make_element(OSMElementType.WAY, 100, 5, "2026-03-10T08:00:00Z"),
            _make_element(OSMElementType.NODE, 1, 1, "2026-03-09T06:00:00Z"),
            _make_element(OSMElementType.NODE, 2, 1, "2026-03-09T06:01:00Z"),
        ]
        ts = compute_latest_timestamp(elements)
        # Way timestamp is the latest
        assert ts == datetime.datetime(2026, 3, 10, 8, 0, 0, tzinfo=datetime.timezone.utc)

    def test_way_with_newer_node(self):
        elements = [
            _make_element(OSMElementType.WAY, 100, 5, "2026-03-10T08:00:00Z"),
            _make_element(OSMElementType.NODE, 1, 1, "2026-03-09T06:00:00Z"),
            _make_element(OSMElementType.NODE, 3, 5, "2026-03-11T14:30:00Z"),
        ]
        ts = compute_latest_timestamp(elements)
        # Node 3 is the latest
        assert ts == datetime.datetime(2026, 3, 11, 14, 30, 0, tzinfo=datetime.timezone.utc)


class TestRelationTimestamp:
    def test_relation_with_way_and_nodes(self):
        elements = [
            _make_element(OSMElementType.RELATION, 200, 3, "2026-03-01T14:30:00Z"),
            _make_element(OSMElementType.WAY, 100, 12, "2026-03-10T08:00:00Z"),
            _make_element(OSMElementType.NODE, 1, 3, "2026-03-09T06:00:00Z"),
            _make_element(OSMElementType.NODE, 2, 2, "2026-03-09T06:01:00Z"),
            _make_element(OSMElementType.NODE, 3, 5, "2026-03-11T14:30:00Z"),
        ]
        ts = compute_latest_timestamp(elements)
        assert ts == datetime.datetime(2026, 3, 11, 14, 30, 0, tzinfo=datetime.timezone.utc)


class TestEdgeCases:
    def test_empty_raises(self):
        with pytest.raises(ValueError):
            compute_latest_timestamp([])

    def test_duplicate_elements(self):
        elem = _make_element(OSMElementType.NODE, 1, 1, "2026-03-12T10:15:00Z")
        elements = [elem, elem]  # same element twice
        ts = compute_latest_timestamp(elements)
        assert ts == datetime.datetime(2026, 3, 12, 10, 15, 0, tzinfo=datetime.timezone.utc)

