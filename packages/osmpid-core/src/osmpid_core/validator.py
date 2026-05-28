"""Compare a stored :class:`PersistentId` against live OSM state.

Implements SPECS §4 / §5: given a stored OSMPID and an
:class:`~osmpid_core.osm_client.OsmClient`, return a
:class:`ValidationResult` that says whether the PID still matches
current OSM (``unchanged``), what changed and where (``changed`` plus a
:class:`ChangedReason` and a freshly-built ``current_pid``), or that
the element has been soft-deleted (``deleted``) / never existed
(``unknown``).

The algorithm is intentionally narrow:

1. Fetch the current element → ``unknown`` on miss.
2. ``visible=False`` → ``deleted``.
3. Recursively walk children (cycle-protected via a ``visited`` set on
   ``(element_type, element_id)``) and compute the three change flags.
4. ``changed`` if any flag is true; otherwise ``unchanged``.

All comparison logic lives in :mod:`osmpid_core.compare`; the
:func:`validate` function here only orchestrates the fetch + delegate
flow. Constructing the ``current_pid`` for a changed result is
delegated to :func:`osmpid_core.generator.generate` so the two code
paths cannot drift apart.
"""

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


def _walk_children(
    root: OsmElement, client: OsmClient
) -> list[OsmElement]:
    """Resolve every transitively-reachable child of ``root``.

    Concrete :class:`OsmClient` implementations are *required* to guard
    against cycles internally (see the Protocol docstring), so a single
    call to :meth:`OsmClient.get_children` already returns a cycle-free
    list. We still maintain a defensive ``visited`` set keyed on
    ``(element_type, element_id)`` and drop accidental duplicates, so
    the validator's own behaviour cannot be foiled by a backend that
    forgets to dedupe.
    """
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
    """Return the :class:`ValidationResult` of comparing ``pid`` to OSM.

    Pure orchestration: each comparison decision is delegated to a
    helper in :mod:`osmpid_core.compare`, and the freshly-built
    ``current_pid`` (set only on ``CHANGED``) reuses
    :func:`osmpid_core.generator.generate` so the two code paths cannot
    diverge.

    Behaviour mirrors SPECS §4 step-for-step (see module docstring).
    """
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
        # Re-use ``generate`` to keep "build a PID from a live element
        # + the stored tag set" on a single code path. We re-embed the
        # stored tags so callers can compare the regenerated string
        # against the stored one, but we strip:
        #   * tags whose key has been removed from the live element
        #     (would otherwise fail generate()'s presence check), and
        #   * values from tags whose stored value no longer matches
        #     (would otherwise fail generate()'s value check).
        # Both situations are already surfaced via ``tag_changed`` in
        # the returned :class:`ChangedReason`.
        regenerated_tags: list[str | Tag] = []
        for tag in pid.tags:
            if tag.key not in current.tags:
                continue
            if tag.value is None or current.tags[tag.key] == tag.value:
                regenerated_tags.append(tag)
            else:
                # Stored value drifted; embed key-only so the
                # regenerated PID reflects *current* state.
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
