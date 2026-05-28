"""Integration tests hitting the public OSM API."""

from datetime import datetime, timezone

import pytest

from osmpid.osm_fetch_service import OsmFetchService

pytestmark = [pytest.mark.integration]


DELETED_WAY_ID = 1108072996  # see README: "2-times changed and then deleted way"
LIVE_WAY_ID = 484607102


@pytest.fixture(scope="module")
def service():
    with OsmFetchService(
        user_agent="osm-bridge-osmpid-tests/0.1 (integration; https://github.com/OST/osm-bridge)"
    ) as s:
        yield s


def test_get_element_deleted_way_falls_back_to_history(service):
    el = service.get_element("way", DELETED_WAY_ID)
    assert el is not None, "deleted element should be recoverable via history endpoint"
    assert el.type == "way"
    assert el.id == DELETED_WAY_ID
    assert el.visible is False
    assert el.version == 3


def test_get_element_live_way_returns_current_version(service):
    el = service.get_element("way", LIVE_WAY_ID)
    assert el is not None
    assert el.type == "way"
    assert el.id == LIVE_WAY_ID
    assert el.visible is True
    assert el.version >= 1
    # A live way always has child nodes, so latest_child_timestamp is set.
    assert isinstance(el.latest_child_timestamp, datetime)
    assert el.latest_child_timestamp.tzinfo is not None, "timestamp must be timezone-aware"
    # Sanity bounds: after OSM existed, not in the future.
    assert (
        datetime(2005, 1, 1, tzinfo=timezone.utc)
        < el.latest_child_timestamp
        <= datetime.now(timezone.utc)
    )


def test_get_element_unknown_id_returns_none(service):
    # ID well beyond plausible current OSM space; should never have existed.
    assert service.get_element("node", 999_999_999_999) is None
