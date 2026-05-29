"""
Integration tests for the osmpid-service REST API.

Endpoints under test
--------------------
GET /generate?type=<type>&id=<id>[&tags=<csv>]
GET /validate?id=<osmpid>

Run against a local instance (default):
    pytest test_osmpid_api.py -v

Run against a different base URL:
    BASE_URL=http://my-server:8000 pytest test_osmpid_api.py -v
"""

import os
import re
import urllib.parse

import pytest
import requests

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# OSM elements used throughout the tests (from spec examples)
WAY_ID          = 4649684          # not deleted, version 78, timestamp 2026-04-05T21:05:48Z
RELATION_ID     = 17175264         # not deleted, version 3,  timestamp 2024-03-03T22:28:57Z
DELETED_REL_ID  = 7175162          # deleted,     version 1,  timestamp 2025-09-15T13:31:40Z

ISO8601_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
OSMPID_RE  = re.compile(r"^(node|way|relation)/\d+@\d+;\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z(\?.+)?$")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def generate(osm_type: str, osm_id: int, tags: str | None = None) -> requests.Response:
    params: dict = {"type": osm_type, "id": osm_id}
    if tags is not None:
        params["tags"] = tags
    return requests.get(f"{BASE_URL}/generate", params=params)


def validate(osmpid: str) -> requests.Response:
    return requests.get(f"{BASE_URL}/validate", params={"id": osmpid})


def assert_osmpid_format(pid: str) -> None:
    assert OSMPID_RE.match(pid), f"Persistent ID {pid!r} does not match expected format"


def assert_timestamp(ts: str) -> None:
    assert ISO8601_RE.match(ts), f"Timestamp {ts!r} is not ISO 8601 UTC"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def way_pid() -> str:
    """Return a freshly generated OSMPID for way/4649684."""
    r = generate("way", WAY_ID)
    assert r.status_code == 200, r.text
    return r.json()["persistent_id"]


@pytest.fixture(scope="session")
def relation_pid() -> str:
    """Return a freshly generated OSMPID for relation/17175264."""
    r = generate("relation", RELATION_ID)
    assert r.status_code == 200, r.text
    return r.json()["persistent_id"]


@pytest.fixture(scope="session")
def deleted_relation_pid() -> str:
    """Return a freshly generated OSMPID for the deleted relation/7175162."""
    r = generate("relation", DELETED_REL_ID)
    assert r.status_code == 200, r.text
    return r.json()["persistent_id"]


# ===========================================================================
# /generate  — happy-path
# ===========================================================================

class TestGenerate:

    # --- spec examples ---

    def test_way_returns_200(self):
        r = generate("way", WAY_ID)
        assert r.status_code == 200

    def test_way_version(self):
        r = generate("way", WAY_ID)
        assert r.json()["version"] == 78

    def test_way_timestamp(self):
        r = generate("way", WAY_ID)
        assert r.json()["latest_child_timestamp"] == "2026-04-05T21:05:48Z"

    def test_way_persistent_id(self):
        r = generate("way", WAY_ID)
        assert r.json()["persistent_id"] == f"way/{WAY_ID}@78;2026-04-05T21:05:48Z"

    def test_relation_returns_200(self):
        r = generate("relation", RELATION_ID)
        assert r.status_code == 200

    def test_relation_version(self):
        r = generate("relation", RELATION_ID)
        assert r.json()["version"] == 3

    def test_relation_timestamp(self):
        r = generate("relation", RELATION_ID)
        assert r.json()["latest_child_timestamp"] == "2024-03-03T22:28:57Z"

    def test_relation_persistent_id(self):
        r = generate("relation", RELATION_ID)
        assert r.json()["persistent_id"] == f"relation/{RELATION_ID}@3;2024-03-03T22:28:57Z"

    def test_deleted_relation_returns_200(self):
        """Deleted elements should still be generatable (they existed)."""
        r = generate("relation", DELETED_REL_ID)
        assert r.status_code == 200

    def test_deleted_relation_version(self):
        r = generate("relation", DELETED_REL_ID)
        assert r.json()["version"] == 1

    def test_deleted_relation_timestamp(self):
        r = generate("relation", DELETED_REL_ID)
        assert r.json()["latest_child_timestamp"] == "2025-09-15T13:31:40Z"

    def test_deleted_relation_persistent_id(self):
        r = generate("relation", DELETED_REL_ID)
        assert r.json()["persistent_id"] == f"relation/{DELETED_REL_ID}@1;2025-09-15T13:31:40Z"

    # --- response-body contract ---

    def test_response_contains_persistent_id_key(self):
        r = generate("way", WAY_ID)
        assert "persistent_id" in r.json()

    def test_response_contains_element_type(self):
        r = generate("way", WAY_ID)
        assert r.json()["element_type"] == "way"

    def test_response_contains_element_id(self):
        r = generate("way", WAY_ID)
        assert r.json()["element_id"] == WAY_ID

    def test_response_contains_version(self):
        r = generate("way", WAY_ID)
        assert "version" in r.json()

    def test_response_contains_latest_child_timestamp(self):
        r = generate("way", WAY_ID)
        assert "latest_child_timestamp" in r.json()

    def test_response_contains_tags_list(self):
        r = generate("way", WAY_ID)
        assert isinstance(r.json()["tags"], list)

    def test_content_type_is_json(self):
        r = generate("way", WAY_ID)
        assert "application/json" in r.headers["content-type"]

    # --- persistent-ID string format ---

    def test_persistent_id_format(self):
        r = generate("way", WAY_ID)
        assert_osmpid_format(r.json()["persistent_id"])

    def test_persistent_id_starts_with_type(self):
        r = generate("way", WAY_ID)
        assert r.json()["persistent_id"].startswith("way/")

    def test_persistent_id_contains_numeric_id(self):
        r = generate("way", WAY_ID)
        assert f"/{WAY_ID}@" in r.json()["persistent_id"]

    def test_timestamp_is_iso8601(self):
        r = generate("way", WAY_ID)
        assert_timestamp(r.json()["latest_child_timestamp"])

    # --- element types ---

    def test_node_type_accepted(self):
        """node is a valid OSM type; any existing node should return 200."""
        r = generate("node", 1)
        assert r.status_code in (200, 404)   # 404 if node 1 was deleted

    def test_relation_element_type_field(self):
        r = generate("relation", RELATION_ID)
        assert r.json()["element_type"] == "relation"

    # --- optional tags parameter ---

    def test_generate_with_valid_tag_key(self):
        """military tag is present on way/4649684 per spec examples."""
        r = generate("way", WAY_ID, tags="military")
        assert r.status_code == 200

    def test_generate_with_valid_tag_key_value(self):
        r = generate("way", WAY_ID, tags="military=range")
        assert r.status_code == 200

    def test_generate_tag_appears_in_tags_list(self):
        r = generate("way", WAY_ID, tags="military")
        keys = [t["key"] for t in r.json()["tags"]]
        assert "military" in keys

    def test_generate_tag_key_value_in_pid(self):
        r = generate("way", WAY_ID, tags="military=range")
        assert "?military=range" in r.json()["persistent_id"]

    def test_generate_tag_key_only_in_pid(self):
        r = generate("way", WAY_ID, tags="military")
        assert "?military" in r.json()["persistent_id"]

    def test_generate_pid_with_tag_still_matches_format(self):
        r = generate("way", WAY_ID, tags="military=range")
        assert_osmpid_format(r.json()["persistent_id"])

    def test_generate_absent_tag_returns_422(self):
        """Spec: tag key 'amenity' is not present → 422 invalid_tags."""
        r = generate("way", WAY_ID, tags="amenity")
        assert r.status_code == 422

    def test_generate_absent_tag_error_field(self):
        r = generate("way", WAY_ID, tags="amenity")
        assert r.json().get("error") == "invalid_tags"

    def test_generate_absent_tag_detail_mentions_key(self):
        r = generate("way", WAY_ID, tags="amenity")
        assert "amenity" in r.json().get("detail", "")

    def test_generate_absent_tag_key_value_returns_422(self):
        """building tag doesn't exist on this way."""
        r = generate("way", WAY_ID, tags="building=yes")
        assert r.status_code == 422

    # --- error cases ---

    def test_nonexistent_id_returns_404(self):
        r = generate("way", 999_999_999_999)
        assert r.status_code == 404

    def test_nonexistent_relation_returns_404(self):
        r = generate("relation", 999_999_999_999)
        assert r.status_code == 404

    def test_invalid_type_returns_422(self):
        r = generate("street", WAY_ID)
        assert r.status_code == 422

    def test_zero_id_returns_422(self):
        r = generate("way", 0)
        assert r.status_code == 422

    def test_negative_id_returns_422(self):
        r = generate("way", -1)
        assert r.status_code == 422

    def test_missing_type_param_returns_422(self):
        r = requests.get(f"{BASE_URL}/generate", params={"id": WAY_ID})
        assert r.status_code == 422

    def test_missing_id_param_returns_422(self):
        r = requests.get(f"{BASE_URL}/generate", params={"type": "way"})
        assert r.status_code == 422

    def test_missing_both_params_returns_422(self):
        r = requests.get(f"{BASE_URL}/generate")
        assert r.status_code == 422


# ===========================================================================
# /validate  — happy-path
# ===========================================================================

class TestValidate:

    VALID_STATUSES = {"unchanged", "changed", "deleted", "not_found", "tag_not_found"}

    # --- spec examples: plain OSM refs (no version/timestamp) treated as stale ---

    def test_plain_relation_status_changed(self):
        r = validate(f"relation/{RELATION_ID}")
        assert r.status_code == 200
        assert r.json()["status"] in ("changed", "unchanged")  # must be resolved

    def test_plain_way_has_persistent_id(self):
        r = validate(f"way/{WAY_ID}")
        assert r.status_code == 200
        assert r.json()["persistent_id"] == f"way/{WAY_ID}@78;2026-04-05T21:05:48Z"

    # --- current / exact persistent IDs ---

    def test_current_way_pid_unchanged(self, way_pid):
        r = validate(way_pid)
        assert r.status_code == 200
        assert r.json()["status"] == "unchanged"

    def test_current_relation_pid_unchanged(self, relation_pid):
        r = validate(relation_pid)
        assert r.status_code == 200
        assert r.json()["status"] == "unchanged"

    def test_deleted_relation_pid_deleted(self, deleted_relation_pid):
        r = validate(deleted_relation_pid)
        assert r.status_code == 200
        assert r.json()["status"] == "deleted"

    # --- tag-query variants ---

    def test_valid_tag_key_value_unchanged(self):
        pid = f"way/{WAY_ID}@78;2026-04-05T21:05:48Z?military=range"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "unchanged"

    def test_valid_tag_key_only_unchanged(self):
        pid = f"way/{WAY_ID}@78;2026-04-05T21:05:48Z?military"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "unchanged"

    def test_absent_tag_not_found(self):
        pid = f"way/{WAY_ID}@78;2026-04-05T21:05:48Z?building"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "tag_not_found"

    def test_absent_tag_key_value_not_found(self):
        pid = f"way/{WAY_ID}@78;2026-04-05T21:05:48Z?military=base"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "tag_not_found"

    # --- stale version or timestamp ---

    def test_old_version_returns_changed(self):
        pid = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "changed"

    def test_old_version_persistent_id_updated(self):
        pid = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        r = validate(pid)
        assert r.json()["persistent_id"] == f"way/{WAY_ID}@78;2026-04-05T21:05:48Z"

    def test_unknown_version_returns_changed(self):
        """version 9999 does not exist → changed."""
        pid = f"way/{WAY_ID}@9999;2026-04-05T21:05:48Z"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "changed"

    def test_unknown_version_revised_pid(self):
        pid = f"way/{WAY_ID}@9999;2026-04-05T21:05:48Z"
        r = validate(pid)
        assert r.json()["persistent_id"] == f"way/{WAY_ID}@78;2026-04-05T21:05:48Z"

    # --- response-body contract ---

    def test_response_contains_status(self, way_pid):
        r = validate(way_pid)
        assert "status" in r.json()

    def test_response_contains_persistent_id(self, way_pid):
        r = validate(way_pid)
        assert "persistent_id" in r.json()

    def test_response_contains_element_type(self, way_pid):
        r = validate(way_pid)
        assert r.json()["element_type"] == "way"

    def test_response_contains_element_id(self, way_pid):
        r = validate(way_pid)
        assert r.json()["element_id"] == WAY_ID

    def test_response_contains_version(self, way_pid):
        r = validate(way_pid)
        assert "version" in r.json()

    def test_response_contains_latest_child_timestamp(self, way_pid):
        r = validate(way_pid)
        assert "latest_child_timestamp" in r.json()

    def test_status_is_known_value(self, way_pid):
        r = validate(way_pid)
        assert r.json()["status"] in self.VALID_STATUSES

    def test_content_type_is_json(self, way_pid):
        r = validate(way_pid)
        assert "application/json" in r.headers["content-type"]

    def test_persistent_id_format_on_unchanged(self, way_pid):
        r = validate(way_pid)
        assert_osmpid_format(r.json()["persistent_id"])

    def test_timestamp_is_iso8601(self, way_pid):
        r = validate(way_pid)
        assert_timestamp(r.json()["latest_child_timestamp"])

    # --- changed_reason field ---

    def test_changed_reason_present_when_changed(self):
        pid = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        r = validate(pid)
        body = r.json()
        if body["status"] == "changed":
            assert "changed_reason" in body

    def test_changed_reason_has_version_changed_field(self):
        pid = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        r = validate(pid)
        body = r.json()
        if body["status"] == "changed" and "changed_reason" in body:
            assert "version_changed" in body["changed_reason"]

    def test_version_changed_true_for_old_version(self):
        pid = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        r = validate(pid)
        body = r.json()
        if body["status"] == "changed" and "changed_reason" in body:
            assert body["changed_reason"]["version_changed"] is True

    def test_changed_reason_absent_or_null_when_unchanged(self, way_pid):
        r = validate(way_pid)
        body = r.json()
        if body["status"] == "unchanged":
            cr = body.get("changed_reason")
            if cr is not None:
                assert cr.get("version_changed") is False
                assert cr.get("tag_changed") is False

    # --- error cases ---

    def test_malformed_pid_returns_422(self):
        r = validate("not-a-valid-pid")
        assert r.status_code == 422

    def test_too_short_pid_returns_422(self):
        """minLength: 5 per spec."""
        r = validate("a")
        assert r.status_code == 422

    def test_empty_id_returns_422(self):
        r = requests.get(f"{BASE_URL}/validate", params={"id": ""})
        assert r.status_code == 422

    def test_missing_id_param_returns_422(self):
        r = requests.get(f"{BASE_URL}/validate")
        assert r.status_code == 422

    def test_plain_ref_without_version_returns_200(self):
        """Plain 'way/4649684' (no @version;timestamp) must be accepted."""
        r = validate(f"way/{WAY_ID}")
        assert r.status_code == 200

    def test_nonexistent_element_returns_200_not_found(self):
        """A well-formed PID for a non-existent element → not_found, not 500."""
        pid = f"way/999999999999@1;2000-01-01T00:00:00Z"
        r = validate(pid)
        assert r.status_code == 200
        assert r.json()["status"] == "not_found"

    # --- idempotency ---

    def test_validate_unchanged_is_idempotent(self, way_pid):
        assert validate(way_pid).json()["status"] == "unchanged"
        assert validate(way_pid).json()["status"] == "unchanged"

    def test_validate_changed_is_idempotent(self):
        pid = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        assert validate(pid).json()["status"] == "changed"
        assert validate(pid).json()["status"] == "changed"


# ===========================================================================
# Cross-endpoint consistency
# ===========================================================================

class TestCrossEndpoint:

    def test_generate_then_validate_is_unchanged(self, way_pid):
        r = validate(way_pid)
        assert r.json()["status"] == "unchanged"

    def test_generate_then_validate_deleted_is_deleted(self, deleted_relation_pid):
        r = validate(deleted_relation_pid)
        assert r.json()["status"] == "deleted"

    def test_generate_pid_matches_validate_pid_on_stale(self, way_pid):
        """validate on a stale PID must return the same PID as generate."""
        stale = f"way/{WAY_ID}@1;2007-05-25T17:40:52Z"
        r = validate(stale)
        assert r.json()["persistent_id"] == way_pid

    def test_generate_element_type_matches_validate(self, way_pid):
        gr = generate("way", WAY_ID).json()
        vr = validate(way_pid).json()
        assert gr["element_type"] == vr["element_type"]

    def test_generate_element_id_matches_validate(self, way_pid):
        gr = generate("way", WAY_ID).json()
        vr = validate(way_pid).json()
        assert gr["element_id"] == vr["element_id"]

    def test_generate_version_matches_validate(self, way_pid):
        gr = generate("way", WAY_ID).json()
        vr = validate(way_pid).json()
        assert gr["version"] == vr["version"]

    def test_generate_timestamp_matches_validate(self, way_pid):
        gr = generate("way", WAY_ID).json()
        vr = validate(way_pid).json()
        assert gr["latest_child_timestamp"] == vr["latest_child_timestamp"]

    def test_generate_with_tag_pid_validates_unchanged(self):
        gr = generate("way", WAY_ID, tags="military=range")
        assert gr.status_code == 200
        vr = validate(gr.json()["persistent_id"])
        assert vr.json()["status"] == "unchanged"

    def test_generate_absent_tag_422_not_reflected_in_validate(self):
        """
        A tag that doesn't exist can't be generated,
        but a manually crafted PID with it should validate as tag_not_found.
        """
        gr = generate("way", WAY_ID, tags="building")
        assert gr.status_code == 422
        pid = f"way/{WAY_ID}@78;2026-04-05T21:05:48Z?building"
        vr = validate(pid)
        assert vr.json()["status"] == "tag_not_found"
