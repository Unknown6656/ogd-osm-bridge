"""Compare a stored :class:`PersistentId` against live OSM state."""

from __future__ import annotations

from osmpid_core.compare import (
    is_child_changed,
    is_version_changed,
    latest_child_timestamp,
    tags_match,
)
from osmpid_core.generator import generate
from osmpid_core.model import (
    ChangedReason,
    ElementType,
    PersistentId,
    Tag,
    ValidationResult,
    ValidationStatus,
)
from osmpid_core.osm_client.base import OsmClient, OsmElement

__all__ = ["validate"]


def _walk_children(root: OsmElement, client: OsmClient) -> list[OsmElement]:
    """Return the root's descendants, deduped on ``(type, id)``."""
    if not root.member_refs:
        return []
    visited: set[tuple[ElementType, int]] = {(root.element_type, root.element_id)}
    out: list[OsmElement] = []
    for child in client.get_children(root):
        key = (child.element_type, child.element_id)
        if key in visited:
            continue
        visited.add(key)
        out.append(child)
    return out


def validate(pid: PersistentId, client: OsmClient) -> ValidationResult:
    """Return the :class:`ValidationResult` of comparing ``pid`` to OSM."""
    current = client.get_element(pid.element_type, pid.element_id)
    if current is None:
        return ValidationResult(status=ValidationStatus.UNKNOWN)
    if not current.visible:
        return ValidationResult(
            status=ValidationStatus.DELETED,
            latest_timestamp=current.timestamp,
        )

    children = _walk_children(current, client)

    version_changed = is_version_changed(pid, current)
    child_changed = is_child_changed(pid, children)
    tag_changed = not tags_match(pid.tags, current.tags)

    max_ts = latest_child_timestamp(children, include_root=current)

    if version_changed or child_changed or tag_changed:
        # Re-embed stored tags into the regenerated PID so callers can string-
        # compare against the stored one. Skip keys that no longer exist on the
        # live element, and demote value-mismatched tags to key-only — both
        # cases would otherwise trip generate()'s presence/value checks. The
        # mismatches are already surfaced via ``tag_changed``.
        regenerated_tags: list[str | Tag] = []
        for tag in pid.tags:
            if tag.key not in current.tags:
                continue
            if tag.value is None or current.tags[tag.key] == tag.value:
                regenerated_tags.append(tag)
            else:
                regenerated_tags.append(tag.key)
        current_pid = generate(
            current.element_type,
            current.element_id,
            client,
            tags=regenerated_tags or None,
        )
        return ValidationResult(
            status=ValidationStatus.CHANGED,
            changed_reason=ChangedReason(
                version_changed=version_changed,
                child_changed=child_changed,
                tag_changed=tag_changed,
            ),
            current_pid=current_pid,
            latest_timestamp=max_ts,
        )

    return ValidationResult(
        status=ValidationStatus.UNCHANGED,
        latest_timestamp=max_ts,
    )
