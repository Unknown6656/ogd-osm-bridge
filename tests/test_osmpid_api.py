from enum import StrEnum

import pytest
import requests

BASE_URL = "http://127.0.0.1:4010"
SWITZERLAND_ONLY = True

class VALIDATION_STATUS(StrEnum):
    """Outcomes of :func:`osmpid_core.validate`."""
    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"
    MALFORMED = "malformed"

class OSM_TYPES(StrEnum):
    """OSM element kinds."""
    NODE = "node"
    WAY = "way"
    RELATION = "relation"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def generate(osm_type: OSM_TYPES, osm_id: int, tags: str | None = None) -> requests.Response:
    params: dict = {"type": osm_type, "id": osm_id}
    if tags is not None:
        params["tags"] = tags
    return requests.get(f"{BASE_URL}/generate", params=params)


def validate(osmpid: str) -> requests.Response:
    return requests.get(f"{BASE_URL}/validate", params={"id": osmpid})

# ============================================================================
# generate
# ============================================================================

def test_generate_001():
    response = generate(OSM_TYPES.RELATION, 17175264)

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "relation/17175264@2;2024-03-03T22:28:57Z"
    )


def test_generate_002():
    response = generate(OSM_TYPES.RELATION, 7175162)

    assert response.status_code == 404

if not SWITZERLAND_ONLY:
    def test_generate_003():
        response = generate(OSM_TYPES.WAY, 4649684)

        assert response.status_code == 200
        assert response.json()["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z"
        )


def test_generate_004():
    response = generate(OSM_TYPES.NODE, 1156859279)

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "node/1156859279@1"
    )


def test_generate_005():
    response = generate("lol", 0)

    assert response.status_code == 422


def test_generate_006():
    response = generate(OSM_TYPES.NODE, 999999999999)

    assert response.status_code == 404


def test_generate_007():
    response = generate(OSM_TYPES.WAY, 105031896, "name")

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name"
    )


def test_generate_008():
    response = generate(OSM_TYPES.WAY, 105031896, "name,waterway")

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name&waterway"
    )


def test_generate_009():
    response = generate(OSM_TYPES.WAY, 105031896, "waterway,name")

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?waterway&name"
    )


def test_generate_010():
    response = generate(OSM_TYPES.WAY, 105031896, "name,waterway=stream")

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name&waterway=stream"
    )


def test_generate_011():
    response = generate(OSM_TYPES.WAY, 105031896, "name=Rotbach,waterway")

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway"
    )


def test_generate_012():
    response = generate(OSM_TYPES.WAY, 105031896, "name=Rotbach,waterway=stream")

    assert response.status_code == 200
    assert response.json()["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway=stream"
    )

if not SWITZERLAND_ONLY:
    def test_generate_013():
        response = generate(OSM_TYPES.WAY, 4649684, "building")

        assert response.status_code == 422


    def test_generate_014():
        response = generate(OSM_TYPES.WAY, 4649684, "military=lol")

        assert response.status_code == 422


    def test_generate_015():
        response = generate(OSM_TYPES.RELATION, 10383346)

        assert response.status_code == 200
        assert response.json()["persistent_id"] == (
            "relation/10383346@1;2019-12-07T13:12:00Z"
        )


    def test_generate_016():
        response = generate(OSM_TYPES.WAY, 753509483)

        assert response.status_code == 200
        assert response.json()["persistent_id"] == (
            "way/753509483@1;2019-12-07T13:12:00Z"
        )


    def test_generate_017():
        response = generate(OSM_TYPES.WAY, 753509482)

        assert response.status_code == 200
        assert response.json()["persistent_id"] == (
            "way/753509482@1;2019-12-07T13:12:00Z"
        )

def test_generate_021():
    response = generate("node", 0)

    assert response.status_code == 422


# ============================================================================
# validate
# ============================================================================

def test_validate_001():
    response = validate("relation/17175264@1")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "relation/17175264@2;2024-03-03T22:28:57Z"
    )


def test_validate_002():
    response = validate("relation/7175162@2")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.DELETED
    assert payload["persistent_id"] == (
        "relation/7175162@2;2025-09-15T13:31:40Z"
    )


if not SWITZERLAND_ONLY:
    def test_validate_003():
        response = validate("way/4649684@70")

        assert response.status_code == 200
        payload = response.json()

        assert payload["status"] == VALIDATION_STATUS.CHANGED
        assert payload["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z"
        )


def test_validate_004():
    response = validate(
        "relation/17175264@2;2024-03-03T22:28:57Z"
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.UNCHANGED
    assert payload["persistent_id"] == (
        "relation/17175264@2;2024-03-03T22:28:57Z"
    )

def test_validate_005():
    response = validate(
        "relation/7175162@1;2025-09-15T13:31:40Z"
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.DELETED

if not SWITZERLAND_ONLY:
    def test_validate_006():
        response = validate(
            "way/4649684@78;2026-04-05T21:05:48Z"
        )

        assert response.status_code == 200
        payload = response.json()

        assert payload["status"] == VALIDATION_STATUS.UNCHANGED
        assert payload["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z"
        )


    def test_validate_007():
        response = validate(
            "way/4649684@78;2026-04-05T21:05:48Z?military=range"
        )

        assert response.status_code == 200
        payload = response.json()

        assert payload["status"] == VALIDATION_STATUS.UNCHANGED
        assert payload["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z?military=range"
        )


    def test_validate_008():
        response = validate(
            "way/4649684@78;2026-04-05T21:05:48Z?military"
        )

        assert response.status_code == 200
        payload = response.json()

        assert payload["status"] == VALIDATION_STATUS.UNCHANGED
        assert payload["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z?military"
        )


    def test_validate_009():
        response = validate(
            "way/4649684@1;2007-05-25T17:40:52Z"
        )

        assert response.status_code == 200
        payload = response.json()

        assert payload["status"] == VALIDATION_STATUS.CHANGED
        assert payload["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z"
        )


    def test_validate_010():
        response = validate(
            "way/4649684@78;2026-04-05T21:05:48Z?building"
        )

        assert response.status_code == 200
        payload = response.json()

        assert payload["status"] == VALIDATION_STATUS.CHANGED
        assert payload["persistent_id"] == (
            "way/4649684@78;2026-04-05T21:05:48Z"
        )


def test_validate_011():
    response = validate("way/4649684@9999")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] in (
        VALIDATION_STATUS.CHANGED,
        VALIDATION_STATUS.UNKNOWN,
    )


def test_validate_012():
    response = validate(
        "way/4649684;2099-12-31T23:59:59Z"
    )

    assert response.status_code == 422
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.MALFORMED


def test_validate_013():
    response = validate(
        "node/1156859279@1;2011-02-16T22:08:09Z"
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.UNCHANGED
    assert payload["persistent_id"] == (
        "node/1156859279@1;2011-02-16T22:08:09Z"
    )


def test_validate_014():
    response = validate(
        "way/105031896@11;2024-10-25T09:41:02Z"
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.UNCHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z"
    )


def test_validate_015():
    response = validate(
        "node/1026123456@1;2010-12-07T09:35:17Z"
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.UNCHANGED
    assert payload["persistent_id"] == (
        "node/1026123456@1;2010-12-07T09:35:17Z"
    )


@pytest.mark.parametrize(
    "osmpid",
    [
        "lol/0",                    # validate_016
        "way/0@x",                  # validate_017
        "way/0@0;x",                # validate_018
        "way/0@0;0000-000-00-00",   # validate_019
        "way/0@0?",                 # validate_020
        "way/0@0?=",                # validate_021
        "way/0@0?&",                # validate_022
        "way/0@0?=&",               # validate_023
        "way/0@0?&=",               # validate_024
        "way/0@0?=&=",              # validate_025
        "way/0@0&=",                # validate_026
        "way/0@0&=val",             # validate_027
        "way/0@0?=val",             # validate_028
        "way/0@0?x?y",              # validate_029
    ],
)
def test_validate_malformed(osmpid):
    response = validate(osmpid)

    assert response.status_code == 422
    assert response.json()["status"] == VALIDATION_STATUS.MALFORMED


def test_validate_030():
    response = validate("way/105031896@1?name")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name"
    )


def test_validate_031():
    response = validate("way/105031896@1?name&waterway")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name&waterway"
    )


def test_validate_032():
    response = validate("way/105031896@1?waterway&name")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?waterway&name"
    )


def test_validate_033():
    response = validate("way/105031896@1?name&waterway=stream")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name&waterway=stream"
    )


def test_validate_034():
    response = validate("way/105031896@1?name=Rotbach&waterway")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway"
    )


def test_validate_035():
    response = validate(
        "way/105031896@1?name=Rotbach&waterway=stream"
    )

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == VALIDATION_STATUS.CHANGED
    assert payload["persistent_id"] == (
        "way/105031896@11;2024-10-25T09:41:02Z?name=Rotbach&waterway=stream"
    )