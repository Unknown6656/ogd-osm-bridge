"""Tests for :class:`osmpid_core.osm_client.FakeOsmClient`.

These tests drive off the shared WP-F fixtures in ``tests/fixtures/osm/``.
They never touch the network and never construct OsmElements by hand —
the goal is to exercise the same code path WP-C's validator will use
when running against the fake in CI.

Each WP-F fixture is a self-contained Overpass-shaped snapshot of one
scenario. Some fixtures embed stripped-down copies of shared element
ids (e.g. ``relation-2level.json`` includes a tag-light copy of node
``2641352539``), so per-scenario tests load a SINGLE fixture rather
than the merged directory. A separate test covers the
:meth:`FakeOsmClient.from_fixture_dir` merge helper.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from pathlib import Path

import pytest
from osmpid_core.model import ElementType
from osmpid_core.osm_client import (
    FakeOsmClient,
    OsmClient,
    OsmElement,
)

# Shared fixtures live at the repository root, three levels above this
# test file (``packages/osmpid-core/tests/test_osm_client_fake.py``).
REPO_ROOT = Path(__file__).resolve().parents[3]
OSM_FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "osm"


def _client(fixture_name: str) -> FakeOsmClient:
    """Load a single fixture into a :class:`FakeOsmClient`."""
    return FakeOsmClient.from_fixture_file(OSM_FIXTURE_DIR / fixture_name)


class TestProtocolConformance:
    def test_satisfies_runtime_checkable_protocol(self) -> None:
        client = _client("node-2641352539.json")
        # The whole point of ``runtime_checkable`` is structural isinstance.
        assert isinstance(client, OsmClient)


class TestGetElement:
    def test_unknown_id_returns_none(self) -> None:
        # The 'unknown-id' fixture is an empty Overpass response — the
        # queried id (999999999999) is therefore absent from the lookup
        # table.
        client = _client("unknown-id.json")
        assert client.get_element(ElementType.NODE, 999999999999) is None

    def test_deleted_node_returns_visible_false(self) -> None:
        client = _client("node-deleted-example.json")
        elem = client.get_element(ElementType.NODE, 1234567890)
        assert elem is not None
        assert elem.visible is False
        assert elem.version == 4
        assert elem.tags == {}

    def test_baseline_node_round_trips(self) -> None:
        client = _client("node-2641352539.json")
        elem = client.get_element(ElementType.NODE, 2641352539)
        assert elem is not None
        assert elem.element_type is ElementType.NODE
        assert elem.element_id == 2641352539
        assert elem.version == 7
        assert elem.tags == {"amenity": "bar", "name": "Example Bar"}
        assert elem.timestamp == datetime(2026, 3, 12, 10, 15, 0, tzinfo=UTC)
        assert elem.member_refs == ()

    def test_way_carries_member_node_refs(self) -> None:
        client = _client("way-with-children.json")
        way = client.get_element(ElementType.WAY, 99887766)
        assert way is not None
        assert way.member_refs == (
            (ElementType.NODE, 1111111101),
            (ElementType.NODE, 1111111102),
            (ElementType.NODE, 1111111103),
            (ElementType.NODE, 1111111104),
        )


class TestGetChildren:
    def test_node_has_no_children(self) -> None:
        client = _client("node-2641352539.json")
        node = client.get_element(ElementType.NODE, 2641352539)
        assert node is not None
        assert client.get_children(node) == []

    def test_way_with_children_returns_four_nodes(self) -> None:
        client = _client("way-with-children.json")
        way = client.get_element(ElementType.WAY, 99887766)
        assert way is not None
        children = client.get_children(way)
        assert len(children) == 4
        assert {c.element_id for c in children} == {
            1111111101,
            1111111102,
            1111111103,
            1111111104,
        }
        assert all(c.element_type is ElementType.NODE for c in children)

    def test_relation_3level_recurses_to_leaf_nodes(self) -> None:
        client = _client("relation-3level.json")
        outer = client.get_element(ElementType.RELATION, 778899)
        assert outer is not None
        children = client.get_children(outer)
        ids = {(c.element_type, c.element_id) for c in children}
        # Must contain the inner relation, the way, and every leaf node
        # the inner relation/way ultimately points at.
        assert (ElementType.RELATION, 445566) in ids
        assert (ElementType.WAY, 99887766) in ids
        assert (ElementType.NODE, 1111111101) in ids
        assert (ElementType.NODE, 1111111102) in ids
        assert (ElementType.NODE, 1111111105) in ids

    def test_relation_cycle_terminates_quickly(self) -> None:
        client = _client("relation-cycle.json")
        rel = client.get_element(ElementType.RELATION, 555001)
        assert rel is not None
        start = time.perf_counter()
        children = client.get_children(rel)
        elapsed = time.perf_counter() - start
        assert elapsed < 1.0
        # Only the partner relation should surface; the self-link must be
        # broken by visited-set tracking.
        assert [(c.element_type, c.element_id) for c in children] == [
            (ElementType.RELATION, 555002),
        ]


class TestFromFixtureDir:
    def test_loads_every_fixture(self) -> None:
        client = FakeOsmClient.from_fixture_dir(OSM_FIXTURE_DIR)
        # The merged client must at minimum expose the unique scenario
        # roots from each fixture file.
        for ref in (
            (ElementType.NODE, 2641352539),
            (ElementType.WAY, 99887766),
            (ElementType.RELATION, 445566),
            (ElementType.RELATION, 778899),
            (ElementType.RELATION, 555001),
            (ElementType.RELATION, 555002),
            (ElementType.NODE, 1234567890),  # deleted
        ):
            assert client.elements.get(ref) is not None, ref

    def test_richer_copy_wins_on_duplicate(self) -> None:
        """Node 2641352539 appears in two fixtures: a fully-tagged
        canonical copy and a stripped copy inside ``relation-2level``.
        The merge helper must keep the richer one regardless of file
        ordering."""
        client = FakeOsmClient.from_fixture_dir(OSM_FIXTURE_DIR)
        node = client.get_element(ElementType.NODE, 2641352539)
        assert node is not None
        # The canonical copy has BOTH amenity and name tags.
        assert node.tags == {"amenity": "bar", "name": "Example Bar"}

    def test_rejects_missing_path(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            FakeOsmClient.from_fixture_dir(tmp_path / "does-not-exist")

    def test_skips_manifest_files(self, tmp_path: Path) -> None:
        # Drop a single real fixture plus an ``_manifest.json``-style
        # sentinel; the loader must ignore the latter.
        node_fixture = OSM_FIXTURE_DIR / "node-2641352539.json"
        (tmp_path / "node.json").write_text(
            node_fixture.read_text(encoding="utf-8"), encoding="utf-8"
        )
        (tmp_path / "_manifest.json").write_text(
            '{"would_crash_parser": "yes"}', encoding="utf-8"
        )
        client = FakeOsmClient.from_fixture_dir(tmp_path)
        assert client.get_element(ElementType.NODE, 2641352539) is not None


class TestConstructionAndHelpers:
    def test_direct_dict_construction(self) -> None:
        elem = OsmElement(
            element_type=ElementType.NODE,
            element_id=1,
            version=1,
            timestamp=datetime(2026, 1, 1, tzinfo=UTC),
            visible=True,
        )
        client = FakeOsmClient({(elem.element_type, elem.element_id): elem})
        assert client.get_element(ElementType.NODE, 1) is elem
        assert client.get_element(ElementType.NODE, 2) is None

    def test_elements_view_is_read_only(self) -> None:
        elem = OsmElement(
            element_type=ElementType.NODE,
            element_id=1,
            version=1,
            timestamp=datetime(2026, 1, 1, tzinfo=UTC),
            visible=True,
        )
        client = FakeOsmClient({(elem.element_type, elem.element_id): elem})
        view = client.elements
        with pytest.raises(TypeError):
            # MappingProxyType rejects __setitem__ at runtime.
            view[(ElementType.NODE, 99)] = elem  # type: ignore[index]

    def test_missing_member_ref_is_silently_skipped(self) -> None:
        way = OsmElement(
            element_type=ElementType.WAY,
            element_id=1,
            version=1,
            timestamp=datetime(2026, 1, 1, tzinfo=UTC),
            visible=True,
            member_refs=((ElementType.NODE, 99),),
        )
        client = FakeOsmClient({(way.element_type, way.element_id): way})
        # Node 99 was never registered — Overpass would simply omit it,
        # and so must the fake.
        assert client.get_children(way) == []

    def test_from_overpass_payload_smoke(self) -> None:
        payload: dict[str, object] = {
            "elements": [
                {
                    "type": "node",
                    "id": 42,
                    "version": 1,
                    "timestamp": "2026-01-01T00:00:00Z",
                    "visible": True,
                    "tags": {"k": "v"},
                }
            ]
        }
        client = FakeOsmClient.from_overpass_payload(payload)
        node = client.get_element(ElementType.NODE, 42)
        assert node is not None
        assert node.tags == {"k": "v"}

    def test_from_overpass_payload_rejects_non_list_elements(self) -> None:
        with pytest.raises(ValueError, match="elements"):
            FakeOsmClient.from_overpass_payload({"elements": 42})

    def test_from_overpass_payload_rejects_non_mapping_member(self) -> None:
        with pytest.raises(ValueError, match="must be a mapping"):
            FakeOsmClient.from_overpass_payload({"elements": ["bogus"]})


class TestParserContracts:
    """Coverage for the ``_element_from_overpass`` parser branches."""

    def test_rejects_non_string_type(self) -> None:
        with pytest.raises(ValueError, match="'type' must be a string"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": 42,
                            "id": 1,
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                        }
                    ]
                }
            )

    def test_rejects_non_int_id(self) -> None:
        with pytest.raises(ValueError, match="'id' must be an int"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "node",
                            "id": "1",
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                        }
                    ]
                }
            )

    def test_rejects_non_int_version(self) -> None:
        with pytest.raises(ValueError, match="'version' must be an int"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "node",
                            "id": 1,
                            "version": "1",
                            "timestamp": "2026-01-01T00:00:00Z",
                        }
                    ]
                }
            )

    def test_rejects_non_string_timestamp(self) -> None:
        with pytest.raises(ValueError, match="'timestamp' must be a string"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "node",
                            "id": 1,
                            "version": 1,
                            "timestamp": 12345,
                        }
                    ]
                }
            )

    def test_rejects_non_mapping_tags(self) -> None:
        with pytest.raises(ValueError, match="'tags' must be a mapping"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "node",
                            "id": 1,
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                            "tags": ["amenity", "bar"],
                        }
                    ]
                }
            )

    def test_rejects_non_mapping_relation_member(self) -> None:
        with pytest.raises(ValueError, match="member must be a mapping"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "relation",
                            "id": 1,
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                            "members": ["nope"],
                        }
                    ]
                }
            )

    def test_rejects_relation_member_with_non_string_type(self) -> None:
        with pytest.raises(ValueError, match="member 'type' must be a string"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "relation",
                            "id": 1,
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                            "members": [{"type": 1, "ref": 2}],
                        }
                    ]
                }
            )

    def test_rejects_relation_member_with_non_int_ref(self) -> None:
        with pytest.raises(ValueError, match="member 'ref' must be an int"):
            FakeOsmClient.from_overpass_payload(
                {
                    "elements": [
                        {
                            "type": "relation",
                            "id": 1,
                            "version": 1,
                            "timestamp": "2026-01-01T00:00:00Z",
                            "members": [{"type": "node", "ref": "2"}],
                        }
                    ]
                }
            )

    def test_visible_defaults_to_true_when_absent(self) -> None:
        payload = {
            "elements": [
                {
                    "type": "node",
                    "id": 1,
                    "version": 1,
                    "timestamp": "2026-01-01T00:00:00Z",
                }
            ]
        }
        client = FakeOsmClient.from_overpass_payload(payload)
        node = client.get_element(ElementType.NODE, 1)
        assert node is not None
        assert node.visible is True


class TestOsmElementValidation:
    """Direct exercises of OsmElement contracts (every guard branch)."""

    def _ts(self) -> datetime:
        return datetime(2026, 1, 1, tzinfo=UTC)

    def test_rejects_non_element_type(self) -> None:
        with pytest.raises(ValueError, match="element_type"):
            OsmElement(
                element_type="node",  # type: ignore[arg-type]
                element_id=1,
                version=1,
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_non_int_id(self) -> None:
        with pytest.raises(ValueError, match="element_id must be an int"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id="1",  # type: ignore[arg-type]
                version=1,
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_bool_id(self) -> None:
        with pytest.raises(ValueError, match="element_id must be an int"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=True,  # type: ignore[arg-type]
                version=1,
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_non_positive_id(self) -> None:
        with pytest.raises(ValueError, match="element_id must be > 0"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=0,
                version=1,
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_non_int_version(self) -> None:
        with pytest.raises(ValueError, match="version must be an int"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=1,
                version="1",  # type: ignore[arg-type]
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_bool_version(self) -> None:
        with pytest.raises(ValueError, match="version must be an int"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=1,
                version=True,  # type: ignore[arg-type]
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_non_positive_version(self) -> None:
        with pytest.raises(ValueError, match="version must be > 0"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=1,
                version=0,
                timestamp=self._ts(),
                visible=True,
            )

    def test_rejects_non_datetime_timestamp(self) -> None:
        with pytest.raises(ValueError, match="timestamp must be a datetime"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=1,
                version=1,
                timestamp="2026-01-01T00:00:00Z",  # type: ignore[arg-type]
                visible=True,
            )

    def test_rejects_naive_timestamp(self) -> None:
        with pytest.raises(ValueError, match="tz-aware UTC"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=1,
                version=1,
                timestamp=datetime(2026, 1, 1),
                visible=True,
            )

    def test_rejects_non_bool_visible(self) -> None:
        with pytest.raises(ValueError, match="visible must be a bool"):
            OsmElement(
                element_type=ElementType.NODE,
                element_id=1,
                version=1,
                timestamp=self._ts(),
                visible="yes",  # type: ignore[arg-type]
            )
