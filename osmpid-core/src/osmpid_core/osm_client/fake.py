"""In-memory :class:`OsmClient` for tests.

UNTESTED
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType

from osmpid_core.model import ElementType
from osmpid_core.osm_client._payload import element_from_overpass
from osmpid_core.osm_client.base import OsmElement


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
            elem = element_from_overpass(raw)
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
                elem = element_from_overpass(raw)
                key = (elem.element_type, elem.element_id)
                existing = table.get(key)
                if existing is None or len(elem.tags) > len(existing.tags):
                    table[key] = elem
        return cls(table)
