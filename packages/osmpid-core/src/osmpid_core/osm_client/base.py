"""Abstract contract for OSM data retrieval.

:class:`OsmClient` is a structural :class:`typing.Protocol`; concrete backends
satisfy it without subclassing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from osmpid_core.model import ElementType


@dataclass(frozen=True, slots=True)
class OsmElement:
    """Immutable snapshot of an OSM element as returned by a backend.

    ``visible=False`` indicates a soft-deleted element. ``member_refs`` points
    to child elements (member nodes for ways; members for relations) and is
    empty for nodes.
    """

    element_type: ElementType
    element_id: int
    version: int
    timestamp: datetime
    visible: bool
    tags: dict[str, str] = field(default_factory=dict)
    member_refs: tuple[tuple[ElementType, int], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.element_type, ElementType):
            raise ValueError(
                "element_type must be ElementType, "
                f"got {type(self.element_type).__name__}"
            )
        if not isinstance(self.element_id, int) or isinstance(self.element_id, bool):
            raise ValueError("element_id must be an int")
        if self.element_id <= 0:
            raise ValueError(f"element_id must be > 0, got {self.element_id}")
        if not isinstance(self.version, int) or isinstance(self.version, bool):
            raise ValueError("version must be an int")
        if self.version <= 0:
            raise ValueError(f"version must be > 0, got {self.version}")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("timestamp must be a datetime")
        tz = self.timestamp.tzinfo
        if tz is None or tz.utcoffset(self.timestamp) != UTC.utcoffset(self.timestamp):
            raise ValueError("timestamp must be tz-aware UTC")
        if not isinstance(self.visible, bool):
            raise ValueError("visible must be a bool")


@runtime_checkable
class OsmClient(Protocol):
    """Read-only view of OSM data, backend-agnostic."""

    def get_element(
        self, element_type: ElementType, element_id: int
    ) -> OsmElement | None:
        """Return the current element, or ``None`` if it does not exist.

        Soft-deleted elements come back with ``visible=False``.
        """
        ...

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        """Return every transitively-reachable descendant of ``element``.

        Empty for nodes. Implementations must guard against cycles in
        relation graphs.
        """
        ...

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        """Fetch the element and its full descendant tree in one round-trip.

        Returns ``(None, [])`` if the element does not exist. Backends without
        native recursive fetch should compose :meth:`get_element` and
        :meth:`get_children`.
        """
        ...
