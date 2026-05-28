"""Pure comparison helpers for the validator.

These functions intentionally perform **no** I/O. They take already-fetched
OSM state and a stored :class:`~osmpid_core.model.PersistentId` and return
boolean / datetime values about what differs. The validator
(:mod:`osmpid_core.validator`) is the orchestrator that calls into an
:class:`~osmpid_core.osm_client.OsmClient` and then defers all
comparison decisions to the helpers here.

Keeping these helpers pure makes each rule (version, child timestamp,
tag presence/value) trivially unit-testable without fixtures or fakes,
and lets WP-D wire alternative comparison strategies without forking the
validator.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from osmpid_core.model import PersistentId, Tag
from osmpid_core.osm_client.base import OsmElement

__all__ = [
    "is_child_changed",
    "is_version_changed",
    "latest_child_timestamp",
    "tags_match",
]


def is_version_changed(stored: PersistentId, current: OsmElement) -> bool:
    """Return ``True`` iff the live OSM element's version differs from stored.

    SPECS §4: the top-level object version comparison is the first
    signal the validator consults. Equality is exact integer match;
    OSM never reuses versions across edits to the same id.
    """
    return stored.element_version != current.version


def latest_child_timestamp(
    children: Iterable[OsmElement],
    *,
    include_root: OsmElement | None = None,
) -> datetime | None:
    """Return the max timestamp across ``children`` (and optionally the root).

    ``include_root`` lets :func:`osmpid_core.generator.generate` fold
    the root element's own timestamp into the same reduction; the
    validator passes only the children and consults the root timestamp
    separately because SPECS §4 distinguishes "object changed" (handled
    via version) from "child changed" (handled via this helper).

    Returns ``None`` iff ``children`` is empty AND ``include_root`` is
    ``None`` — matching :class:`PersistentId.latest_child_timestamp`'s
    optional semantics for leaf nodes.
    """
    latest: datetime | None = None
    if include_root is not None:
        latest = include_root.timestamp
    for child in children:
        if latest is None or child.timestamp > latest:
            latest = child.timestamp
    return latest


def is_child_changed(
    stored: PersistentId, children: Iterable[OsmElement]
) -> bool:
    """Return ``True`` iff any child carries a timestamp newer than stored.

    If the stored PID has no ``latest_child_timestamp`` (typical for a
    node embedded with no children) this returns ``False``: there is
    nothing to compare against, so by definition no child has "moved
    past" the stored threshold.

    A strictly-greater (``>``) comparison is used: equal timestamps
    mean the same child snapshot the PID was built from.
    """
    stored_ts = stored.latest_child_timestamp
    if stored_ts is None:
        return False
    return any(child.timestamp > stored_ts for child in children)


def tags_match(
    stored_tags: tuple[Tag, ...], current_tags: dict[str, str]
) -> bool:
    """Return ``True`` iff every stored tag is still satisfied by ``current_tags``.

    Rules per SPECS §4 / §5:

    * A key-only stored :class:`Tag` (``value is None``) requires the
      key to be present in ``current_tags``; the live value is
      irrelevant.
    * A value-bound stored tag requires ``current_tags[key]`` to equal
      the stored value verbatim. URL-decoding has already happened at
      the parser boundary, so this is a plain string compare.

    Returns ``False`` on the first violation; iterating to completion
    when no violation is found preserves an O(n) cost.
    """
    for tag in stored_tags:
        if tag.key not in current_tags:
            return False
        if tag.value is not None and current_tags[tag.key] != tag.value:
            return False
    return True
