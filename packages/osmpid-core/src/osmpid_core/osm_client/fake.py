"""In-memory :class:`OsmClient` for tests."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from datetime import datetime
from pathlib import Path
from types import MappingProxyType

from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement


def _parse_timestamp(raw: str) -> datetime:
    # Python 3.11+ ``fromisoformat`` accepts both ``Z`` and ``+00:00``.
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    return datetime.fromisoformat(raw)


def _element_from_overpass(payload: Mapping[str, object]) -> OsmElement:
    """Build an :class:`OsmElement` from a single Overpass element dict."""
    raw_type = payload["type"]
    if not isinstance(raw_type, str):
        raise ValueError(f"element 'type' must be a string, got {type(raw_type).__name__}")
    element_type = ElementType(raw_type)

    raw_id = payload["id"]
    if not isinstance(raw_id, int) or isinstance(raw_id, bool):
        raise ValueError("element 'id' must be an int")

    raw_version = payload["version"]
    if not isinstance(raw_version, int) or isinstance(raw_version, bool):
        raise ValueError("element 'version' must be an int")

    raw_ts = payload["timestamp"]
    if not isinstance(raw_ts, str):
        raise ValueError("element 'timestamp' must be a string")
    timestamp = _parse_timestamp(raw_ts)

    # Overpass omits ``visible`` for live elements; only deleted ones set it.
    visible = bool(payload.get("visible", True))

    raw_tags = payload.get("tags", {}) or {}
    if not isinstance(raw_tags, Mapping):
        raise ValueError("element 'tags' must be a mapping if present")
    tags: dict[str, str] = {str(k): str(v) for k, v in raw_tags.items()}

    member_refs: tuple[tuple[ElementType, int], ...]
    if element_type is ElementType.WAY:
        raw_nodes = payload.get("nodes", []) or []
        if not isinstance(raw_nodes, Iterable):
            raise ValueError("way 'nodes' must be a list")
        member_refs = tuple((ElementType.NODE, int(nid)) for nid in raw_nodes)
    elif element_type is ElementType.RELATION:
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
        member_refs = tuple(refs)
    else:
        member_refs = ()

    return OsmElement(
        element_type=element_type,
        element_id=raw_id,
        version=raw_version,
        timestamp=timestamp,
        visible=visible,
        tags=tags,
        member_refs=member_refs,
    )


class FakeOsmClient:
    """A pure in-memory :class:`OsmClient` for unit tests."""

    __slots__ = ("_elements",)

    def __init__(
        self, elements: Mapping[tuple[ElementType, int], OsmElement]
    ) -> None:
        self._elements: dict[tuple[ElementType, int], OsmElement] = dict(elements)

    @property
    def elements(self) -> Mapping[tuple[ElementType, int], OsmElement]:
        return MappingProxyType(self._elements)

    def get_element(
        self, element_type: ElementType, element_id: int
    ) -> OsmElement | None:
        return self._elements.get((element_type, element_id))

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        if not element.member_refs:
            return []
        visited: set[tuple[ElementType, int]] = {
            (element.element_type, element.element_id)
        }
        out: list[OsmElement] = []
        stack: list[tuple[ElementType, int]] = list(element.member_refs)
        while stack:
            ref = stack.pop(0)
            if ref in visited:
                continue
            visited.add(ref)
            child = self._elements.get(ref)
            if child is None:
                # Mirror Overpass: silently drop unresolved refs.
                continue
            out.append(child)
            if child.member_refs:
                stack.extend(child.member_refs)
        return out

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        elem = self.get_element(element_type, element_id)
        if elem is None:
            return None, []
        return elem, self.get_children(elem)

    @classmethod
    def from_overpass_payload(
        cls, payload: Mapping[str, object]
    ) -> FakeOsmClient:
        """Build a client from a single Overpass JSON payload."""
        raw_elements = payload.get("elements", [])
        if not isinstance(raw_elements, Iterable):
            raise ValueError("Overpass payload 'elements' must be a list")
        table: dict[tuple[ElementType, int], OsmElement] = {}
        for raw in raw_elements:
            if not isinstance(raw, Mapping):
                raise ValueError("Overpass element must be a mapping")
            elem = _element_from_overpass(raw)
            table[(elem.element_type, elem.element_id)] = elem
        return cls(table)

    @classmethod
    def from_fixture_file(cls, path: Path) -> FakeOsmClient:
        """Build a client from a single Overpass-shaped JSON fixture."""
        with path.open(encoding="utf-8") as fh:
            payload = json.load(fh)
        return cls.from_overpass_payload(payload)

    @classmethod
    def from_fixture_dir(cls, path: Path) -> FakeOsmClient:
        """Load every ``*.json`` fixture under ``path`` into one client.

        Files beginning with ``_`` are skipped. On duplicate ``(type, id)``
        keys the richer entry (more tags) wins; ties broken by file order.
        """
        if not path.is_dir():
            raise FileNotFoundError(f"fixture directory not found: {path}")
        table: dict[tuple[ElementType, int], OsmElement] = {}
        for fixture_path in sorted(path.glob("*.json")):
            if fixture_path.name.startswith("_"):
                continue
            with fixture_path.open(encoding="utf-8") as fh:
                payload = json.load(fh)
            raw_elements = payload.get("elements", [])
            for raw in raw_elements:
                elem = _element_from_overpass(raw)
                key = (elem.element_type, elem.element_id)
                existing = table.get(key)
                if existing is None or len(elem.tags) > len(existing.tags):
                    table[key] = elem
        return cls(table)
