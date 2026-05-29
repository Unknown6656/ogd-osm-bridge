from datetime import datetime, timezone

from osmpid import OSMPID, Tag
from osmpid.core import ChangedReason, Core
from osmpid.data_service import Element
from osmpid.osmpid import ElementType


class FakeDataService:
    """In-memory DataService for tests. Indexed by (type, id)."""

    def __init__(self, elements: dict[tuple[str, int], Element]):
        self._elements = elements

    def get_element(
        self, type: ElementType, id: int, version: int | None = None
    ) -> Element | None:
        return self._elements.get((type, id))


def make_element(
    type: ElementType = "way",
    id: int = 100,
    version: int = 5,
    latest_child_timestamp: datetime | None = None,
    visible: bool = True,
    tags: list[Tag] | None = None,
) -> Element:
    return Element(
        type=type,
        id=id,
        version=version,
        latest_child_timestamp=latest_child_timestamp,
        visible=visible,
        tags=tags or [],
    )


def make_pid(
    type: ElementType = "way",
    id: int = 100,
    version: int = 5,
    latest_child_timestamp: datetime | None = None,
    tags: list[Tag] | None = None,
) -> OSMPID:
    return OSMPID.from_components(
        type=type,
        id=id,
        version=version,
        latest_child_timestamp=latest_child_timestamp,
        tags=tags or [],
    )


TS_OLD = datetime(2026, 1, 1, tzinfo=timezone.utc)
TS_NEW = datetime(2026, 5, 1, tzinfo=timezone.utc)


# --- generate -------------------------------------------------------------


def test_generate_returns_none_when_element_unknown():
    assert Core(FakeDataService({})).generate("way", 1) is None


def test_generate_returns_none_when_element_deleted():
    el = make_element(visible=False)
    svc = FakeDataService({("way", 100): el})
    assert Core(svc).generate("way", 100) is None


def test_generate_builds_osmpid_from_current_element():
    el = make_element(version=7, latest_child_timestamp=TS_NEW)
    pid = Core(FakeDataService({("way", 100): el})).generate("way", 100)

    assert pid is not None
    assert pid.type == "way"
    assert pid.osm_id == 100
    assert pid.version == 7
    assert pid.latest_child_timestamp == TS_NEW
    assert pid.tags == []


def test_generate_uses_caller_tags_not_element_tags():
    # Element has multiple tags; caller asks only about `amenity`.
    el = make_element(tags=[Tag("amenity", "bar"), Tag("name", "Foo")])
    pid = Core(FakeDataService({("way", 100): el})).generate(
        "way", 100, tags=[Tag("amenity")]
    )

    assert pid is not None
    assert pid.tags == [Tag("amenity")]


def test_generate_node_has_no_latest_child_timestamp():
    el = make_element(type="node", latest_child_timestamp=None)
    pid = Core(FakeDataService({("node", 1): el})).generate("node", 1)

    assert pid is not None
    assert pid.latest_child_timestamp is None


# --- validate: terminal statuses -----------------------------------------


def test_validate_unknown_when_element_not_found():
    result = Core(FakeDataService({})).validate(make_pid())
    assert result.status == "unknown"
    assert result.osmpid is None
    assert result.changed_reason is None


def test_validate_deleted_when_element_not_visible():
    el = make_element(visible=False)
    result = Core(FakeDataService({("way", 100): el})).validate(make_pid())
    assert result.status == "deleted"
    assert result.osmpid is None
    assert result.changed_reason is None


# --- validate: unchanged --------------------------------------------------


def test_validate_unchanged_when_everything_matches():
    el = make_element(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "bar")])
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "bar")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.status == "unchanged"
    assert result.osmpid is None
    assert result.changed_reason is None


def test_validate_unchanged_for_node_with_no_child_timestamps():
    el = make_element(type="node", id=1, version=5, latest_child_timestamp=None)
    pid = make_pid(type="node", id=1, version=5, latest_child_timestamp=None)

    result = Core(FakeDataService({("node", 1): el})).validate(pid)
    assert result.status == "unchanged"


def test_validate_unchanged_when_caller_only_asks_for_tag_key_presence():
    # Caller's Tag("amenity") requires only key presence — value mismatch is OK.
    el = make_element(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "restaurant")])
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.status == "unchanged"


# --- validate: changed (refreshed osmpid returned) ------------------------


def test_validate_version_changed_returns_refreshed_osmpid():
    el = make_element(version=10, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "bar")])
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "bar")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)

    assert result.status == "changed"
    assert result.changed_reason == ChangedReason(
        version_changed=True, child_changed=False, tag_changed=False
    )
    assert result.osmpid is not None
    assert result.osmpid.version == 10
    assert result.osmpid.latest_child_timestamp == TS_NEW
    assert result.osmpid.tags == [Tag("amenity", "bar")]


def test_validate_child_changed_only():
    el = make_element(version=5, latest_child_timestamp=TS_NEW)
    pid = make_pid(version=5, latest_child_timestamp=TS_OLD)

    result = Core(FakeDataService({("way", 100): el})).validate(pid)

    assert result.status == "changed"
    assert result.changed_reason == ChangedReason(
        version_changed=False, child_changed=True, tag_changed=False
    )
    assert result.osmpid is not None
    assert result.osmpid.latest_child_timestamp == TS_NEW


def test_validate_version_and_child_changed_together():
    el = make_element(version=10, latest_child_timestamp=TS_NEW)
    pid = make_pid(version=5, latest_child_timestamp=TS_OLD)

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.changed_reason == ChangedReason(
        version_changed=True, child_changed=True, tag_changed=False
    )
    assert result.osmpid is not None


def test_refreshed_osmpid_uses_current_tag_value_for_key_only_caller_tag():
    # Caller asked for Tag("amenity") (key only). Tag is still present, so
    # tag_changed is False; the refreshed id should keep the caller's "key only" form.
    el = make_element(version=10, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "bar")])
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.status == "changed"
    assert result.osmpid is not None
    assert result.osmpid.tags == [Tag("amenity")]  # mirrors caller's form, not current value


# --- validate: changed but tag_changed → no refreshed osmpid --------------


def test_validate_tag_value_changed_returns_no_refreshed_osmpid():
    el = make_element(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "restaurant")])
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity", "bar")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.status == "changed"
    assert result.changed_reason == ChangedReason(
        version_changed=False, child_changed=False, tag_changed=True
    )
    assert result.osmpid is None  # tag changed → identity broken


def test_validate_tag_key_missing_returns_no_refreshed_osmpid():
    el = make_element(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("shop", "bakery")])
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.status == "changed"
    assert result.changed_reason.tag_changed is True
    assert result.osmpid is None


def test_validate_no_refresh_when_version_changed_and_tag_changed():
    # Both flags true; tag_changed dominates → no refreshed osmpid.
    el = make_element(version=10, latest_child_timestamp=TS_NEW, tags=[])  # tag removed
    pid = make_pid(version=5, latest_child_timestamp=TS_NEW, tags=[Tag("amenity")])

    result = Core(FakeDataService({("way", 100): el})).validate(pid)
    assert result.status == "changed"
    assert result.changed_reason == ChangedReason(
        version_changed=True, child_changed=False, tag_changed=True
    )
    assert result.osmpid is None
