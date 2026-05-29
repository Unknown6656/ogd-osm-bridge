"""Pure comparison helpers used by the validator. No I/O."""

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
    """Return ``True`` iff the live element's version differs from stored."""
    return stored.element_version != current.version


def latest_child_timestamp(
    children: Iterable[OsmElement],
    *,
    include_root: OsmElement | None = None,
) -> datetime | None:
    """Return the max timestamp across ``children`` (and optionally the root).

    Returns ``None`` iff ``children`` is empty and ``include_root`` is ``None``.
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
    """Return ``True`` iff any child timestamp is strictly newer than stored."""
    stored_ts = stored.latest_child_timestamp
    if stored_ts is None:
        return False
    return any(child.timestamp > stored_ts for child in children)


def tags_match(
    stored_tags: tuple[Tag, ...], current_tags: dict[str, str]
) -> bool:
    """Return ``True`` iff every stored tag is still satisfied.

    Key-only tags require the key to be present; value-bound tags require an
    exact string match against ``current_tags[key]``.
    """
    for tag in stored_tags:
        if tag.key not in current_tags:
            return False
        if tag.value is not None and current_tags[tag.key] != tag.value:
            return False
    return True
