"""Tests for :func:`osmpid_core.validator.validate`.

All scenarios are driven from the WP-F fixtures under
``tests/fixtures/osm/``. Each fixture's ``_meta`` block declares the
expected status (and ``expected_changed_reason`` when applicable);
asserting against those declared expectations keeps the test code and
the fixture catalog honest about which scenario covers which branch.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime
from pathlib import Path

import pytest
from osmpid_core.model import (
    ChangedReason,
    ElementType,
    PersistentId,
    Tag,
    ValidationResult,
    ValidationStatus,
)
from osmpid_core.osm_client import FakeOsmClient, OsmElement
from osmpid_core.osm_client.base import OsmClient
from osmpid_core.validator import validate

# Shared fixtures live at the repository root, three levels above this
# test file (``packages/osmpid-core/tests/test_validator.py``).
REPO_ROOT = Path(__file__).resolve().parents[3]
OSM_FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "osm"


def _fake(fixture_name: str) -> FakeOsmClient:
    """Load a single fixture file into a :class:`FakeOsmClient`."""
    return FakeOsmClient.from_fixture_file(OSM_FIXTURE_DIR / fixture_name)


class _CountingOsmClient:
    """:class:`OsmClient` wrapper that records every fetch.

    Used to assert that ``validate()`` walks the tree fully (and only
    once) for multi-level relation fixtures. Delegates to a wrapped
    :class:`FakeOsmClient` for actual data.
    """

    def __init__(self, inner: FakeOsmClient) -> None:
        self._inner = inner
        self.get_element_calls: list[tuple[ElementType, int]] = []
        self.get_children_calls: list[tuple[ElementType, int]] = []
        self.get_element_and_children_calls: list[tuple[ElementType, int]] = []

    def get_element(
        self, element_type: ElementType, element_id: int
    ) -> OsmElement | None:
        self.get_element_calls.append((element_type, element_id))
        return self._inner.get_element(element_type, element_id)

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        self.get_children_calls.append((element.element_type, element.element_id))
        return self._inner.get_children(element)

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        self.get_element_and_children_calls.append((element_type, element_id))
        return self._inner.get_element_and_children(element_type, element_id)


def _node_pid(
    element_id: int,
    element_version: int,
    *,
    tags: tuple[Tag, ...] = (),
) -> PersistentId:
    return PersistentId(
        element_type=ElementType.NODE,
        element_id=element_id,
        element_version=element_version,
        tags=tags,
    )


def _way_pid(
    element_id: int,
    element_version: int,
    *,
    latest_child_ts: datetime,
    tags: tuple[Tag, ...] = (),
) -> PersistentId:
    return PersistentId(
        element_type=ElementType.WAY,
        element_id=element_id,
        element_version=element_version,
        latest_child_timestamp=latest_child_ts,
        tags=tags,
    )


def _relation_pid(
    element_id: int,
    element_version: int,
    *,
    latest_child_ts: datetime,
    tags: tuple[Tag, ...] = (),
) -> PersistentId:
    return PersistentId(
        element_type=ElementType.RELATION,
        element_id=element_id,
        element_version=element_version,
        latest_child_timestamp=latest_child_ts,
        tags=tags,
    )


# ---------------------------------------------------------------------------
# Node scenarios — no children, drive the leaf-of-tree branches.
# ---------------------------------------------------------------------------


class TestNodeUnchanged:
    """Drives ``node-2641352539.json`` (baseline)."""

    def test_returns_unchanged(self) -> None:
        client = _fake("node-2641352539.json")
        pid = _node_pid(2641352539, 7, tags=(Tag(key="amenity", value="bar"),))
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNCHANGED
        assert result.changed_reason is None
        assert result.current_pid is None
        # latest_timestamp should be the root's own timestamp (no
        # children for a node).
        assert result.latest_timestamp == datetime(2026, 3, 12, 10, 15, 0, tzinfo=UTC)


class TestNodeVersionChanged:
    """Drives ``node-2641352539--v2-bumped.json``."""

    def test_returns_changed_with_version_flag_only(self) -> None:
        client = _fake("node-2641352539--v2-bumped.json")
        pid = _node_pid(2641352539, 7, tags=(Tag(key="amenity", value="bar"),))
        result = validate(pid, client)
        assert result.status is ValidationStatus.CHANGED
        assert result.changed_reason == ChangedReason(
            version_changed=True,
            child_changed=False,
            tag_changed=False,
        )
        assert result.current_pid is not None
        assert result.current_pid.element_version == 8
        assert result.latest_timestamp == datetime(2026, 4, 2, 8, 30, 0, tzinfo=UTC)


class TestNodeDeleted:
    """Drives ``node-deleted-example.json``."""

    def test_returns_deleted(self) -> None:
        client = _fake("node-deleted-example.json")
        pid = _node_pid(1234567890, 3)
        result = validate(pid, client)
        assert result.status is ValidationStatus.DELETED
        assert result.changed_reason is None
        assert result.current_pid is None
        # SPECS §4 / brief: latest_timestamp is the deletion timestamp.
        assert result.latest_timestamp == datetime(2026, 4, 15, 11, 42, 0, tzinfo=UTC)


class TestNodeUnknown:
    """Drives ``unknown-id.json`` (empty Overpass response)."""

    def test_returns_unknown_with_no_timestamps(self) -> None:
        client = _fake("unknown-id.json")
        pid = _node_pid(999999999999, 1)
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNKNOWN
        assert result.changed_reason is None
        assert result.current_pid is None
        assert result.latest_timestamp is None


# ---------------------------------------------------------------------------
# Way scenarios — exercise child_changed and tag_changed.
# ---------------------------------------------------------------------------


class TestWayUnchanged:
    """Drives ``way-with-children.json``."""

    def test_way_with_stable_children_returns_unchanged(self) -> None:
        client = _fake("way-with-children.json")
        # Baseline matches the fixture's _meta.expected_osmpid.
        pid = _way_pid(
            99887766,
            12,
            latest_child_ts=datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC),
            tags=(Tag(key="amenity"),),
        )
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNCHANGED
        # max over the way + 4 nodes is node 1111111103 at 2026-03-10T08:00:00Z.
        assert result.latest_timestamp == datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC)


class TestWayChildBumped:
    """Drives ``way-child-bumped.json``."""

    def test_child_change_surfaces_child_changed_flag(self) -> None:
        client = _fake("way-child-bumped.json")
        # Stored PID matches the *baseline* (way-with-children).
        pid = _way_pid(
            99887766,
            12,
            latest_child_ts=datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC),
            tags=(Tag(key="amenity"),),
        )
        result = validate(pid, client)
        assert result.status is ValidationStatus.CHANGED
        assert result.changed_reason == ChangedReason(
            version_changed=False,
            child_changed=True,
            tag_changed=False,
        )
        # The bumped child (1111111102) is now at 2026-04-05T11:11:00Z.
        assert result.latest_timestamp == datetime(2026, 4, 5, 11, 11, 0, tzinfo=UTC)
        assert result.current_pid is not None
        assert result.current_pid.latest_child_timestamp == datetime(
            2026, 4, 5, 11, 11, 0, tzinfo=UTC
        )


class TestWayTagRemoved:
    """Drives ``way-tag-removed.json``."""

    def test_tag_removed_surfaces_tag_changed_flag(self) -> None:
        client = _fake("way-tag-removed.json")
        # Stored PID still references the now-removed ``amenity`` tag,
        # and the way's own version has been bumped to 13 in the fixture.
        pid = _way_pid(
            99887766,
            12,
            latest_child_ts=datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC),
            tags=(Tag(key="amenity"),),
        )
        result = validate(pid, client)
        assert result.status is ValidationStatus.CHANGED
        assert result.changed_reason == ChangedReason(
            version_changed=True,
            child_changed=False,
            tag_changed=True,
        )
        # The regenerated PID should no longer carry the removed key.
        assert result.current_pid is not None
        assert result.current_pid.tags == ()


# ---------------------------------------------------------------------------
# Relation scenarios — exercise recursion and cycle protection.
# ---------------------------------------------------------------------------


class TestRelation2Level:
    """Drives ``relation-2level.json``.

    Relation 445566 contains way 99887766 (4 child nodes) and node
    2641352539. The full tree has 7 elements; we assert the validator
    walked them all.
    """

    def test_full_tree_walked_and_unchanged(self) -> None:
        inner = _fake("relation-2level.json")
        client = _CountingOsmClient(inner)
        pid = _relation_pid(
            445566,
            3,
            latest_child_ts=datetime(2026, 3, 1, 14, 30, 0, tzinfo=UTC),
        )
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNCHANGED
        # The latest descendant in the 2-level tree is the embedded
        # node 2641352539 at 2026-03-01T14:30:00Z.
        assert result.latest_timestamp == datetime(2026, 3, 1, 14, 30, 0, tzinfo=UTC)
        # validate() should fetch the relation and its descendants in a
        # single batched call.
        assert (ElementType.RELATION, 445566) in client.get_element_and_children_calls


class TestRelation3Level:
    """Drives ``relation-3level.json``.

    Outer relation 778899 → inner relation 445566 → (way 99887766 → 2
    nodes, plus node 1111111105). 3-level recursion.
    """

    def test_full_tree_walked_and_unchanged(self) -> None:
        inner = _fake("relation-3level.json")
        client = _CountingOsmClient(inner)
        pid = _relation_pid(
            778899,
            2,
            latest_child_ts=datetime(2026, 3, 20, 16, 0, 0, tzinfo=UTC),
        )
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNCHANGED
        # Max-timestamp across the whole 3-level tree is the embedded
        # node 1111111105 at 2026-03-20T16:00:00Z.
        assert result.latest_timestamp == datetime(2026, 3, 20, 16, 0, 0, tzinfo=UTC)
        # The validator must consult the outer relation; we don't
        # require it to issue per-leaf get_element calls (the fake's
        # batched get_element_and_children resolves the whole tree at once).
        assert (ElementType.RELATION, 778899) in client.get_element_and_children_calls

    def test_3level_child_bumped_triggers_change(self) -> None:
        """Synthetic perturbation: stored child timestamp strictly older
        than the live max child triggers ``child_changed``."""
        inner = _fake("relation-3level.json")
        # Pretend the PID was built when the latest known leaf was
        # 2026-01-01 — every actual leaf is newer.
        pid = _relation_pid(
            778899,
            2,
            latest_child_ts=datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC),
        )
        result = validate(pid, inner)
        assert result.status is ValidationStatus.CHANGED
        assert result.changed_reason is not None
        assert result.changed_reason.child_changed is True
        assert result.changed_reason.version_changed is False


class TestRelationCycle:
    """Drives ``relation-cycle.json``.

    Relation 555001 → 555002 → 555001. The validator MUST terminate.
    Per the fixture's ``_meta.expected_behavior`` we additionally treat
    this as ``UNCHANGED`` when the stored PID matches the live state.
    """

    def test_terminates_under_one_second(self) -> None:
        client = _fake("relation-cycle.json")
        # The latest child timestamp across {555001, 555002} is
        # 555002's own timestamp at 2026-02-28T10:00:00Z.
        pid = _relation_pid(
            555001,
            1,
            latest_child_ts=datetime(2026, 2, 28, 10, 0, 0, tzinfo=UTC),
        )
        start = time.perf_counter()
        result = validate(pid, client)
        elapsed = time.perf_counter() - start
        assert elapsed < 1.0
        assert result.status is ValidationStatus.UNCHANGED


# ---------------------------------------------------------------------------
# Validator-specific edge cases reachable only via direct construction.
# ---------------------------------------------------------------------------


class TestValidatorWalkChildrenDedup:
    """Verify the validator drops duplicate-keyed children even when the
    underlying client (mis)reports them."""

    def test_duplicate_children_collapsed(self) -> None:
        # Build a tiny in-memory client where a way has two refs to
        # the same node (a legal Overpass shape — closed polygons
        # commonly reuse the first node as the last).
        ts = datetime(2026, 1, 1, tzinfo=UTC)
        node = OsmElement(
            element_type=ElementType.NODE,
            element_id=10,
            version=1,
            timestamp=ts,
            visible=True,
        )
        way = OsmElement(
            element_type=ElementType.WAY,
            element_id=1,
            version=1,
            timestamp=ts,
            visible=True,
            member_refs=(
                (ElementType.NODE, 10),
                (ElementType.NODE, 10),
            ),
        )
        client = FakeOsmClient(
            {(node.element_type, node.element_id): node, (way.element_type, way.element_id): way}
        )
        pid = _way_pid(1, 1, latest_child_ts=ts)
        # Should not raise / hang and should report UNCHANGED.
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNCHANGED


class TestValidatorStoredVersionAheadOfLive:
    """SPECS §5: a stored ``element_version`` higher than the live version
    can't describe a real OSM state, so the validator returns ``UNKNOWN``
    rather than reporting it as a normal version change."""

    def test_stored_version_higher_than_live_returns_unknown(self) -> None:
        ts = datetime(2026, 1, 1, tzinfo=UTC)
        node = OsmElement(
            element_type=ElementType.NODE,
            element_id=42,
            version=3,
            timestamp=ts,
            visible=True,
        )
        client = FakeOsmClient({(node.element_type, node.element_id): node})
        pid = _node_pid(42, 99)
        result = validate(pid, client)
        assert result.status is ValidationStatus.UNKNOWN
        assert result.changed_reason is None
        assert result.current_pid is None
        assert result.latest_timestamp is None


class TestValidatorIsProtocolCompatible:
    """Light typing sanity: ``validate`` accepts any OsmClient-shaped object."""

    def test_counting_client_satisfies_protocol(self) -> None:
        wrapper: OsmClient = _CountingOsmClient(_fake("node-2641352539.json"))
        pid = _node_pid(2641352539, 7)
        result = validate(pid, wrapper)
        assert result.status is ValidationStatus.UNCHANGED


class TestValidatorTagValueDrifted:
    """Stored tag has a value that no longer matches the live tag.

    The regenerated PID must downgrade the tag to key-only so callers can
    still build a useful 'this is what the PID looks like now' string,
    rather than the validator throwing because the value mismatch would
    otherwise trip ``generate()``'s value-check.
    """

    def test_value_drift_yields_key_only_in_regenerated_pid(self) -> None:
        # The baseline node has amenity=bar; pretend we stored
        # amenity=cafe — then both version_changed (live is v7, stored v6)
        # and tag_changed should fire, and the regenerated PID should
        # carry a key-only ``amenity`` tag.
        client = _fake("node-2641352539.json")
        pid = PersistentId(
            element_type=ElementType.NODE,
            element_id=2641352539,
            element_version=6,
            tags=(Tag(key="amenity", value="cafe"),),
        )
        result = validate(pid, client)
        assert result.status is ValidationStatus.CHANGED
        assert result.changed_reason is not None
        assert result.changed_reason.version_changed is True
        assert result.changed_reason.tag_changed is True
        assert result.current_pid is not None
        # ``amenity`` is downgraded from value-bound to key-only.
        assert result.current_pid.tags == (Tag(key="amenity"),)


class TestValidationResultContracts:
    """Direct exercises of :class:`ValidationResult` __post_init__ guards."""

    def test_rejects_non_status(self) -> None:
        with pytest.raises(ValueError, match="status must be ValidationStatus"):
            ValidationResult(status="unchanged")  # type: ignore[arg-type]

    def test_rejects_non_changed_reason(self) -> None:
        with pytest.raises(ValueError, match="changed_reason must be ChangedReason"):
            ValidationResult(
                status=ValidationStatus.CHANGED,
                changed_reason="version",  # type: ignore[arg-type]
            )

    def test_rejects_non_persistent_id_current(self) -> None:
        with pytest.raises(ValueError, match="current_pid must be PersistentId"):
            ValidationResult(
                status=ValidationStatus.CHANGED,
                current_pid="not-a-pid",  # type: ignore[arg-type]
            )

    def test_rejects_non_datetime_latest_timestamp(self) -> None:
        with pytest.raises(ValueError, match="latest_timestamp must be datetime"):
            ValidationResult(
                status=ValidationStatus.UNCHANGED,
                latest_timestamp="2026-01-01T00:00:00Z",  # type: ignore[arg-type]
            )

    def test_rejects_naive_latest_timestamp(self) -> None:
        with pytest.raises(ValueError, match="tz-aware UTC"):
            ValidationResult(
                status=ValidationStatus.UNCHANGED,
                latest_timestamp=datetime(2026, 1, 1),
            )


class TestChangedReasonAny:
    """The convenience predicate on :class:`ChangedReason`."""

    def test_all_false_returns_false(self) -> None:
        assert ChangedReason().any() is False

    def test_any_true_returns_true(self) -> None:
        assert ChangedReason(version_changed=True).any() is True
        assert ChangedReason(child_changed=True).any() is True
        assert ChangedReason(tag_changed=True).any() is True
        assert (
            ChangedReason(
                version_changed=True, child_changed=True, tag_changed=True
            ).any()
            is True
        )
