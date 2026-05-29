"""Unit tests for the immutable data model in ``osmpid_core.model``."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from osmpid_core.model import ElementType, PersistentId, Tag


class TestElementType:
    def test_str_enum_values(self) -> None:
        assert ElementType.NODE.value == "node"
        assert ElementType.WAY.value == "way"
        assert ElementType.RELATION.value == "relation"

    def test_str_enum_construction_from_value(self) -> None:
        assert ElementType("node") is ElementType.NODE
        assert ElementType("way") is ElementType.WAY
        assert ElementType("relation") is ElementType.RELATION

    def test_unknown_value_raises(self) -> None:
        with pytest.raises(ValueError):
            ElementType("building")


class TestTag:
    def test_minimal_construction(self) -> None:
        tag = Tag(key="amenity")
        assert tag.key == "amenity"
        assert tag.value is None

    def test_with_value(self) -> None:
        tag = Tag(key="amenity", value="bar")
        assert tag.value == "bar"

    def test_is_frozen(self) -> None:
        tag = Tag(key="amenity", value="bar")
        # dataclasses raises FrozenInstanceError (a subclass of AttributeError).
        with pytest.raises(AttributeError):
            tag.key = "other"  # type: ignore[misc]

    def test_is_hashable(self) -> None:
        tag = Tag(key="amenity", value="bar")
        assert hash(tag) == hash(Tag(key="amenity", value="bar"))

    def test_empty_key_rejected(self) -> None:
        with pytest.raises(ValueError, match="at least 1 character"):
            Tag(key="")

    def test_non_string_key_rejected(self) -> None:
        with pytest.raises(ValueError, match="valid string"):
            Tag(key=123)  # type: ignore[arg-type]

    def test_non_string_value_rejected(self) -> None:
        with pytest.raises(ValueError, match="valid string"):
            Tag(key="k", value=42)  # type: ignore[arg-type]

    def test_equality(self) -> None:
        assert Tag("a", "b") == Tag("a", "b")
        assert Tag("a") != Tag("a", "")


class TestPersistentId:
    def test_minimal_node(self) -> None:
        pid = PersistentId(
            element_type=ElementType.NODE,
            element_id=1,
            element_version=1,
        )
        assert pid.element_type is ElementType.NODE
        assert pid.element_id == 1
        assert pid.element_version == 1
        assert pid.latest_child_timestamp is None
        assert pid.tags == ()

    def test_with_timestamp_and_tags(self) -> None:
        ts = datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC)
        pid = PersistentId(
            element_type=ElementType.WAY,
            element_id=99887766,
            element_version=12,
            latest_child_timestamp=ts,
            tags=(Tag("amenity"),),
        )
        assert pid.latest_child_timestamp == ts
        assert pid.tags == (Tag("amenity"),)

    def test_is_hashable_and_equal(self) -> None:
        a = PersistentId(ElementType.NODE, 1, 1)
        b = PersistentId(ElementType.NODE, 1, 1)
        assert a == b
        assert hash(a) == hash(b)

    def test_is_frozen(self) -> None:
        pid = PersistentId(ElementType.NODE, 1, 1)
        with pytest.raises(AttributeError):
            pid.element_id = 2  # type: ignore[misc]

    def test_rejects_wrong_element_type(self) -> None:
        with pytest.raises(ValueError, match="ElementType|enum"):
            PersistentId(element_type="node", element_id=1, element_version=1)  # type: ignore[arg-type]

    def test_rejects_zero_id(self) -> None:
        with pytest.raises(ValueError, match="greater than 0"):
            PersistentId(ElementType.NODE, 0, 1)

    def test_rejects_negative_id(self) -> None:
        with pytest.raises(ValueError, match="greater than 0"):
            PersistentId(ElementType.NODE, -5, 1)

    def test_rejects_bool_as_id(self) -> None:
        with pytest.raises(ValueError, match="valid integer"):
            PersistentId(ElementType.NODE, True, 1)

    def test_rejects_non_int_id(self) -> None:
        with pytest.raises(ValueError, match="valid integer"):
            PersistentId(ElementType.NODE, "1", 1)  # type: ignore[arg-type]

    def test_rejects_zero_version(self) -> None:
        with pytest.raises(ValueError, match="greater than 0"):
            PersistentId(ElementType.NODE, 1, 0)

    def test_rejects_negative_version(self) -> None:
        with pytest.raises(ValueError, match="greater than 0"):
            PersistentId(ElementType.NODE, 1, -1)

    def test_rejects_bool_as_version(self) -> None:
        with pytest.raises(ValueError, match="valid integer"):
            PersistentId(ElementType.NODE, 1, True)

    def test_rejects_non_int_version(self) -> None:
        with pytest.raises(ValueError, match="valid integer"):
            PersistentId(ElementType.NODE, 1, "1")  # type: ignore[arg-type]

    def test_rejects_naive_timestamp(self) -> None:
        with pytest.raises(ValueError, match="tz-aware UTC"):
            PersistentId(
                ElementType.WAY,
                1,
                1,
                latest_child_timestamp=datetime(2026, 1, 1, 0, 0, 0),
            )

    def test_rejects_non_utc_timestamp(self) -> None:
        tz = timezone(timedelta(hours=1))
        with pytest.raises(ValueError, match="tz-aware UTC"):
            PersistentId(
                ElementType.WAY,
                1,
                1,
                latest_child_timestamp=datetime(2026, 1, 1, 0, 0, 0, tzinfo=tz),
            )

    def test_rejects_non_datetime_timestamp(self) -> None:
        with pytest.raises(ValueError, match="valid datetime"):
            PersistentId(
                ElementType.WAY,
                1,
                1,
                latest_child_timestamp="2026-01-01T00:00:00Z",  # type: ignore[arg-type]
            )

    def test_rejects_list_tags(self) -> None:
        with pytest.raises(ValueError, match="valid tuple"):
            PersistentId(
                ElementType.NODE,
                1,
                1,
                tags=[Tag("a")],  # type: ignore[arg-type]
            )

    def test_rejects_non_tag_in_tags(self) -> None:
        with pytest.raises(ValueError, match="Tag"):
            PersistentId(
                ElementType.NODE,
                1,
                1,
                tags=("not-a-tag",),  # type: ignore[arg-type]
            )

    def test_rejects_timestamp_on_node(self) -> None:
        ts = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)
        with pytest.raises(ValueError, match="not permitted on a node"):
            PersistentId(
                element_type=ElementType.NODE,
                element_id=1,
                element_version=1,
                latest_child_timestamp=ts,
            )
