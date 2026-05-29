"""Unit tests for :mod:`osmpid_core.compare`.

All helpers in :mod:`osmpid_core.compare` are pure — they accept already-
fetched OSM state and a stored :class:`PersistentId` and return primitive
values about what differs. The tests here therefore construct
:class:`OsmElement` and :class:`PersistentId` instances directly and do
not touch the network, the fake client, or any fixture file.
"""

from __future__ import annotations

from datetime import UTC, datetime

from osmpid_core.compare import (
    is_child_changed,
    is_version_changed,
    latest_child_timestamp,
    tags_match,
)
from osmpid_core.model import ElementType, PersistentId, Tag
from osmpid_core.osm_client.base import OsmElement


def _ts(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, tzinfo=UTC)


def _node(element_id: int, version: int, ts: datetime, **kwargs: object) -> OsmElement:
    return OsmElement(
        element_type=ElementType.NODE,
        element_id=element_id,
        version=version,
        timestamp=ts,
        visible=bool(kwargs.get("visible", True)),
        tags=kwargs.get("tags", {}) or {},  # type: ignore[arg-type]
    )


def _pid(
    *,
    element_id: int = 1,
    element_version: int = 1,
    latest_child_ts: datetime | None = None,
    tags: tuple[Tag, ...] = (),
    element_type: ElementType = ElementType.NODE,
) -> PersistentId:
    return PersistentId(
        element_type=element_type,
        element_id=element_id,
        element_version=element_version,
        latest_child_timestamp=latest_child_ts,
        tags=tags,
    )


class TestIsVersionChanged:
    def test_same_version_returns_false(self) -> None:
        stored = _pid(element_version=7)
        current = _node(1, 7, _ts(2026, 1, 1))
        assert is_version_changed(stored, current) is False

    def test_higher_current_returns_true(self) -> None:
        stored = _pid(element_version=7)
        current = _node(1, 8, _ts(2026, 1, 1))
        assert is_version_changed(stored, current) is True

    def test_lower_current_also_returns_true(self) -> None:
        """OSM never rolls versions back, but the helper should still
        flag *any* mismatch as changed."""
        stored = _pid(element_version=10)
        current = _node(1, 9, _ts(2026, 1, 1))
        assert is_version_changed(stored, current) is True


class TestLatestChildTimestamp:
    def test_empty_iterable_no_root_returns_none(self) -> None:
        assert latest_child_timestamp([]) is None

    def test_empty_iterable_with_root_returns_root_timestamp(self) -> None:
        root = _node(1, 1, _ts(2026, 1, 1))
        assert latest_child_timestamp([], include_root=root) == _ts(2026, 1, 1)

    def test_picks_max_across_children(self) -> None:
        children = [
            _node(1, 1, _ts(2026, 1, 1)),
            _node(2, 1, _ts(2026, 3, 15)),
            _node(3, 1, _ts(2026, 2, 5)),
        ]
        assert latest_child_timestamp(children) == _ts(2026, 3, 15)

    def test_root_loses_to_newer_child(self) -> None:
        root = _node(1, 1, _ts(2026, 1, 1))
        children = [_node(2, 1, _ts(2026, 6, 30))]
        assert latest_child_timestamp(children, include_root=root) == _ts(2026, 6, 30)

    def test_root_wins_when_newer_than_children(self) -> None:
        root = _node(1, 1, _ts(2026, 12, 31))
        children = [
            _node(2, 1, _ts(2026, 6, 30)),
            _node(3, 1, _ts(2026, 7, 1)),
        ]
        assert latest_child_timestamp(children, include_root=root) == _ts(2026, 12, 31)


class TestIsChildChanged:
    def test_returns_false_when_stored_has_no_child_timestamp(self) -> None:
        """A stored PID for a node carries no ``latest_child_timestamp``.
        With nothing to compare against, the helper must report
        ``False`` regardless of what children look like."""
        stored = _pid(latest_child_ts=None)
        children = [_node(1, 1, _ts(2099, 1, 1))]  # absurdly future
        assert is_child_changed(stored, children) is False

    def test_returns_false_when_all_children_at_or_below_threshold(self) -> None:
        stored = _pid(latest_child_ts=_ts(2026, 3, 1))
        children = [
            _node(1, 1, _ts(2026, 2, 15)),
            _node(2, 1, _ts(2026, 3, 1)),  # exactly equal — same snapshot
        ]
        assert is_child_changed(stored, children) is False

    def test_returns_true_when_any_child_above_threshold(self) -> None:
        stored = _pid(latest_child_ts=_ts(2026, 3, 1))
        children = [
            _node(1, 1, _ts(2026, 2, 15)),
            _node(2, 1, _ts(2026, 3, 2)),  # strictly newer
        ]
        assert is_child_changed(stored, children) is True

    def test_empty_children_with_threshold_returns_false(self) -> None:
        stored = _pid(latest_child_ts=_ts(2026, 3, 1))
        assert is_child_changed(stored, []) is False


class TestTagsMatch:
    def test_empty_stored_tags_always_match(self) -> None:
        assert tags_match((), {}) is True
        assert tags_match((), {"amenity": "bar"}) is True

    def test_key_only_tag_present_matches(self) -> None:
        stored = (Tag(key="amenity"),)
        assert tags_match(stored, {"amenity": "bar"}) is True

    def test_key_only_tag_missing_fails(self) -> None:
        stored = (Tag(key="amenity"),)
        assert tags_match(stored, {"name": "Foo"}) is False

    def test_value_bound_tag_exact_match(self) -> None:
        stored = (Tag(key="amenity", value="bar"),)
        assert tags_match(stored, {"amenity": "bar"}) is True

    def test_value_bound_tag_different_value_fails(self) -> None:
        stored = (Tag(key="amenity", value="bar"),)
        assert tags_match(stored, {"amenity": "restaurant"}) is False

    def test_value_bound_tag_missing_key_fails(self) -> None:
        stored = (Tag(key="amenity", value="bar"),)
        assert tags_match(stored, {"name": "Foo"}) is False

    def test_short_circuits_on_first_failure(self) -> None:
        stored = (
            Tag(key="missing"),
            Tag(key="amenity", value="bar"),
        )
        # ``missing`` is not present, so we should return False without
        # looking past it. We can only observe behaviour, not the
        # short-circuit itself; verifying the failing key is enough.
        assert tags_match(stored, {"amenity": "bar"}) is False

    def test_mixed_keys_all_satisfied(self) -> None:
        stored = (
            Tag(key="amenity"),
            Tag(key="name", value="Foo"),
        )
        assert tags_match(stored, {"amenity": "cafe", "name": "Foo"}) is True
