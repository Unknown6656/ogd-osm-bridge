"""Parse Overpass-shaped JSON payloads into :class:`OsmElement` objects.

Both Overpass and OSM API 0.6 return the same wire shape (``{"elements": [...]}``
with the same per-element fields), so a single parser feeds all three backends.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime

from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement

__all__ = ["element_from_overpass", "split_root_and_children"]


def _parse_timestamp(raw: str) -> datetime:
    # Python 3.11+ ``fromisoformat`` accepts both ``Z`` and ``+00:00``.
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    return datetime.fromisoformat(raw)


def _require_str(payload: Mapping[str, object], key: str) -> str:
    value = payload[key]
    if not isinstance(value, str):
        raise ValueError(f"element {key!r} must be a string, got {type(value).__name__}")
    return value


def _require_int(payload: Mapping[str, object], key: str) -> int:
    value = payload[key]
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"element {key!r} must be an int")
    return value


def _member_refs(
    element_type: ElementType, payload: Mapping[str, object]
) -> tuple[tuple[ElementType, int], ...]:
    if element_type is ElementType.WAY:
        raw_nodes = payload.get("nodes", []) or []
        if not isinstance(raw_nodes, Iterable):
            raise ValueError("way 'nodes' must be a list")
        return tuple((ElementType.NODE, int(nid)) for nid in raw_nodes)
    if element_type is ElementType.RELATION:
        raw_members = payload.get("members", []) or []
        if not isinstance(raw_members, Iterable):
            raise ValueError("relation 'members' must be a list")
        refs: list[tuple[ElementType, int]] = []
        for member in raw_members:
            if not isinstance(member, Mapping):
                raise ValueError("relation member must be a mapping")
            m_type = member["type"]
            m_ref = member["ref"]
            if not isinstance(m_type, str):
                raise ValueError("relation member 'type' must be a string")
            if not isinstance(m_ref, int) or isinstance(m_ref, bool):
                raise ValueError("relation member 'ref' must be an int")
            refs.append((ElementType(m_type), m_ref))
        return tuple(refs)
    return ()


def element_from_overpass(payload: Mapping[str, object]) -> OsmElement:
    """Build an :class:`OsmElement` from a single Overpass-shaped element dict."""
    element_type = ElementType(_require_str(payload, "type"))
    element_id = _require_int(payload, "id")
    version = _require_int(payload, "version")
    timestamp = _parse_timestamp(_require_str(payload, "timestamp"))
    # Overpass omits ``visible`` for live elements; only deleted ones set it.
    visible = bool(payload.get("visible", True))

    raw_tags = payload.get("tags", {}) or {}
    if not isinstance(raw_tags, Mapping):
        raise ValueError("element 'tags' must be a mapping if present")
    tags: dict[str, str] = {str(k): str(v) for k, v in raw_tags.items()}

    return OsmElement(
        element_type=element_type,
        element_id=element_id,
        version=version,
        timestamp=timestamp,
        visible=visible,
        tags=tags,
        member_refs=_member_refs(element_type, payload),
    )


def split_root_and_children(
    raw_elements: Iterable[Mapping[str, object]],
    root_key: tuple[ElementType, int],
) -> tuple[OsmElement | None, list[OsmElement]]:
    """Parse a recursive payload, splitting the requested root from descendants.

    Deduplicates on ``(element_type, element_id)``. Returns ``(None, [...])``
    if the payload omits the requested root — callers decide whether to fetch
    it separately.
    """
    root: OsmElement | None = None
    visited: set[tuple[ElementType, int]] = {root_key}
    children: list[OsmElement] = []
    for raw in raw_elements:
        elem = element_from_overpass(raw)
        key = (elem.element_type, elem.element_id)
        if key == root_key:
            root = elem
            continue
        if key in visited:
            continue
        visited.add(key)
        children.append(elem)
    return root, children
