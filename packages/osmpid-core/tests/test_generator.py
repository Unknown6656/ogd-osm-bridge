"""Tests for :func:`osmpid_core.generator.generate`.

Driven from the WP-F fixtures under ``tests/fixtures/osm/``. The headline
property test (``validate(generate(...)) == UNCHANGED``) gives us
end-to-end coverage of the generate/validate round-trip across every
shipped fixture without re-deriving each scenario's expected values.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from osmpid_core.generator import generate
from osmpid_core.model import ElementType, Tag, ValidationStatus
from osmpid_core.osm_client import FakeOsmClient
from osmpid_core.validator import validate

REPO_ROOT = Path(__file__).resolve().parents[3]
OSM_FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "osm"


def _fake(fixture_name: str) -> FakeOsmClient:
    return FakeOsmClient.from_fixture_file(OSM_FIXTURE_DIR / fixture_name)


# Baselines + their (type, id) roots. These are the scenarios where the
# PID built from current state should immediately validate as UNCHANGED.
# Synthetic "drift" fixtures (--v2-bumped, -tag-removed, etc.) are
# omitted because they exist precisely to *break* round-tripping.
_ROUND_TRIP_FIXTURES: list[tuple[str, ElementType, int]] = [
    ("node-2641352539.json", ElementType.NODE, 2641352539),
    ("way-with-children.json", ElementType.WAY, 99887766),
    ("relation-2level.json", ElementType.RELATION, 445566),
    ("relation-3level.json", ElementType.RELATION, 778899),
    ("relation-cycle.json", ElementType.RELATION, 555001),
]


class TestGenerateValidateRoundTrip:
    """Property: ``validate(generate(t, id, c), c).status == UNCHANGED``."""

    @pytest.mark.parametrize(("fixture", "element_type", "element_id"), _ROUND_TRIP_FIXTURES)
    def test_round_trip_yields_unchanged(
        self, fixture: str, element_type: ElementType, element_id: int
    ) -> None:
        client = _fake(fixture)
        pid = generate(element_type, element_id, client)
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNCHANGED


class TestGenerateNode:
    def test_no_children_means_no_child_timestamp(self) -> None:
        client = _fake("node-2641352539.json")
        pid = generate(ElementType.NODE, 2641352539, client)
        assert pid.element_type is ElementType.NODE
        assert pid.element_id == 2641352539
        assert pid.element_version == 7
        assert pid.latest_child_timestamp is None
        assert pid.tags == ()


class TestGenerateWay:
    def test_child_timestamp_is_max_of_node_timestamps(self) -> None:
        client = _fake("way-with-children.json")
        pid = generate(ElementType.WAY, 99887766, client)
        # Per fixture _meta.expected_latest_child_timestamp:
        # node 1111111103 at 2026-03-10T08:00:00Z is the max across
        # the way's 4 child nodes (root timestamp is intentionally
        # excluded — that's covered by element_version).
        assert pid.latest_child_timestamp == datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC)
        assert pid.element_version == 12


class TestGenerateRelation3Level:
    def test_child_timestamp_is_max_over_leaves(self) -> None:
        client = _fake("relation-3level.json")
        pid = generate(ElementType.RELATION, 778899, client)
        # Per fixture _meta: node 1111111105 at 2026-03-20T16:00:00Z is
        # the latest descendant across the 3-level tree.
        assert pid.latest_child_timestamp == datetime(2026, 3, 20, 16, 0, 0, tzinfo=UTC)


class _BatchFakeOsmClient:
    """Wraps a FakeOsmClient and adds get_element_and_children for testing."""

    def __init__(self, inner: FakeOsmClient) -> None:
        self._inner = inner
        self.calls: list[str] = []

    def get_element(self, element_type: ElementType, element_id: int) -> object | None:
        return self._inner.get_element(element_type, element_id)

    def get_children(self, element: object) -> list[object]:
        return self._inner.get_children(element)  # type: ignore[arg-type]

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[object | None, list[object]]:
        self.calls.append("get_element_and_children")
        elem = self._inner.get_element(element_type, element_id)
        if elem is None:
            return None, []
        children = self._inner.get_children(elem)
        return elem, children


class TestGenerateBatchPath:
    def test_uses_get_element_and_children_when_available(self) -> None:
        """When the client exposes get_element_and_children, generate()
        should use it and skip the separate get_element + get_children calls."""
        inner = _fake("way-with-children.json")
        client = _BatchFakeOsmClient(inner)
        pid = generate(ElementType.WAY, 99887766, client)  # type: ignore[arg-type]
        assert pid.element_version == 12
        assert "get_element_and_children" in client.calls


class TestGenerateUnknown:
    def test_missing_element_raises_value_error(self) -> None:
        client = _fake("unknown-id.json")
        with pytest.raises(ValueError, match="does not exist"):
            generate(ElementType.NODE, 999999999999, client)


class TestGenerateWithTags:
    def test_key_only_str_entry_becomes_key_only_tag(self) -> None:
        client = _fake("node-2641352539.json")
        pid = generate(ElementType.NODE, 2641352539, client, tags=["amenity"])
        assert pid.tags == (Tag(key="amenity"),)

    def test_value_bound_tag_matching_current_is_embedded_verbatim(self) -> None:
        client = _fake("node-2641352539.json")
        pid = generate(
            ElementType.NODE,
            2641352539,
            client,
            tags=[Tag(key="amenity", value="bar")],
        )
        assert pid.tags == (Tag(key="amenity", value="bar"),)

    def test_value_bound_tag_mismatch_raises(self) -> None:
        client = _fake("node-2641352539.json")
        with pytest.raises(ValueError, match="does not match current value"):
            generate(
                ElementType.NODE,
                2641352539,
                client,
                tags=[Tag(key="amenity", value="restaurant")],
            )

    def test_missing_tag_key_raises(self) -> None:
        client = _fake("node-2641352539.json")
        with pytest.raises(ValueError, match="is not present on the current element"):
            generate(ElementType.NODE, 2641352539, client, tags=["building"])

    def test_duplicate_tag_keys_raise(self) -> None:
        client = _fake("node-2641352539.json")
        with pytest.raises(ValueError, match="duplicate tag key"):
            generate(
                ElementType.NODE,
                2641352539,
                client,
                tags=["amenity", Tag(key="amenity")],
            )

    def test_non_str_non_tag_entry_raises_type_error(self) -> None:
        client = _fake("node-2641352539.json")
        with pytest.raises(TypeError, match="tags entries must be str or Tag"):
            generate(
                ElementType.NODE,
                2641352539,
                client,
                tags=[123],  # type: ignore[list-item]
            )

    def test_none_tags_yields_empty_tag_tuple(self) -> None:
        client = _fake("node-2641352539.json")
        pid = generate(ElementType.NODE, 2641352539, client, tags=None)
        assert pid.tags == ()
