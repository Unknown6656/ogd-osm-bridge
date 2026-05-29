"""Build a :class:`PersistentId` from current OSM state.

The validator delegates to :func:`generate` to construct the ``current_pid``
field of a ``CHANGED`` result, so the two paths share one implementation.
"""

from __future__ import annotations

from collections.abc import Sequence

from osmpid_core.compare import latest_child_timestamp
from osmpid_core.model import ElementType, PersistentId, Tag
from osmpid_core.osm_client.base import OsmClient, OsmElement

__all__ = ["generate"]


def _normalise_tags(
    tags: Sequence[str | Tag] | None,
    current_tags: dict[str, str],
) -> tuple[Tag, ...]:
    """Coerce caller-supplied tags into a validated tag tuple.

    ``str`` entries become key-only ``Tag`` instances. Every key must be
    present on the live element, and value-bound tags must match the live
    value exactly — otherwise the resulting PID would not round-trip through
    :func:`validate`. Duplicate keys are rejected.
    """
    if tags is None:
        return ()

    out: list[Tag] = []
    seen: set[str] = set()
    for entry in tags:
        if isinstance(entry, str):
            tag = Tag(key=entry)
        elif isinstance(entry, Tag):
            tag = entry
        else:
            raise TypeError(f"tags entries must be str or Tag, got {type(entry).__name__}")
        if tag.key in seen:
            raise ValueError(f"duplicate tag key {tag.key!r}; each key may appear at most once")
        seen.add(tag.key)
        if tag.key not in current_tags:
            raise ValueError(f"tag key {tag.key!r} is not present on the current element")
        if tag.value is not None and current_tags[tag.key] != tag.value:
            raise ValueError(
                f"tag {tag.key}={tag.value!r} does not match current value "
                f"{current_tags[tag.key]!r} on the element"
            )
        out.append(tag)
    return tuple(out)


def _build_pid_from_state(
    current: OsmElement,
    children: list[OsmElement],
    tags: Sequence[str | Tag] | None,
) -> PersistentId:
    """Assemble a :class:`PersistentId` from already-fetched OSM state.

    Used by :func:`generate` and by :func:`osmpid_core.validate` to avoid a
    second round-trip when both functions need the same ``(current, children)``
    pair.
    """
    child_ts = latest_child_timestamp(children) if children else None
    embedded_tags = _normalise_tags(tags, current.tags)
    return PersistentId(
        element_type=current.element_type,
        element_id=current.element_id,
        element_version=current.version,
        latest_child_timestamp=child_ts,
        tags=embedded_tags,
    )


def generate(
    element_type: ElementType,
    element_id: int,
    client: OsmClient,
    tags: Sequence[str | Tag] | None = None,
) -> PersistentId:
    """Build a :class:`PersistentId` reflecting the current OSM state.

    The root element's own timestamp is not folded into
    ``latest_child_timestamp`` — a top-level change is already captured by
    the version field.

    Raises ``ValueError`` if the element does not exist or any supplied tag
    does not match the live element.
    """
    current, children = client.get_element_and_children(element_type, element_id)
    if current is None:
        raise ValueError(f"element {element_type.value}/{element_id} does not exist")
    return _build_pid_from_state(current, children, tags)
