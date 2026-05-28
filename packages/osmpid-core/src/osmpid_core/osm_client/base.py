"""Abstract contract for OSM data retrieval.

This module defines the :class:`OsmClient` :class:`typing.Protocol` used by
the core validator/generator (WP-C) and the HTTP service (WP-D) to read
OpenStreetMap elements. Concrete backends (Overpass, the main OSM API, an
in-memory fake) live in sibling modules and satisfy the Protocol
structurally — they MUST NOT subclass it.

The Protocol is intentionally narrow:

* :meth:`OsmClient.get_element` — fetch a single element by ``(type, id)``.
* :meth:`OsmClient.get_children` — fetch every descendant of an element in a
  single batched call where the underlying backend supports it.
* :meth:`OsmClient.get_element_and_children` — fetch an element and its
  full descendant tree in a single backend round-trip; this is the
  preferred path for callers that need both.

All methods return immutable :class:`OsmElement` instances. Backends are
required to return ``None`` from :meth:`get_element` for unknown ids and to
return an :class:`OsmElement` with ``visible=False`` (and otherwise
implementation-defined emptiness) for soft-deleted elements — see SPECS §5
"Unknown" and "Deleted" cases.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from osmpid_core.model import ElementType


@dataclass(frozen=True, slots=True)
class OsmElement:
    """Immutable snapshot of an OSM element as returned by a backend.

    Fields:

    * ``element_type`` — node / way / relation.
    * ``element_id`` — strictly positive OSM source-local id.
    * ``version`` — current OSM version at retrieval, strictly positive.
    * ``timestamp`` — tz-aware UTC datetime of the element's last edit.
    * ``visible`` — ``False`` only for soft-deleted elements; otherwise
      ``True``. Per SPECS §5, deleted objects are returned with
      ``visible=False`` rather than as ``None``.
    * ``tags`` — decoded key/value dictionary; empty if the element carries
      no tags.
    * ``member_refs`` — immutable tuple of ``(type, id)`` pointers to child
      elements (nodes for ways; members for relations). Empty for nodes.

    The dataclass is frozen with slots so instances are hashable and cheap
    to share across threads. Validation in :meth:`__post_init__` enforces
    contracts that the parsing code in concrete backends relies upon.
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
    """Read-only view of OSM data, backend-agnostic.

    Implementations satisfy this Protocol structurally and SHOULD use
    ``runtime_checkable`` ``isinstance`` checks only at the I/O boundary.
    """

    def get_element(
        self, element_type: ElementType, element_id: int
    ) -> OsmElement | None:
        """Return the current state of ``(element_type, element_id)``.

        Returns ``None`` when the element does not exist (SPECS §5
        "Unknown"). Returns an :class:`OsmElement` with ``visible=False``
        for soft-deleted elements (SPECS §5 "Deleted").
        """
        ...

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        """Return every descendant of ``element`` in a single batched call.

        For nodes this returns ``[]``. For ways this returns the member
        nodes. For relations this returns every transitively reachable
        descendant (nodes, ways, sub-relations).

        Implementations MUST guard against cycles in relation graphs by
        tracking visited ``(type, id)`` pairs.
        """
        ...

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        """Fetch an element and its full descendant tree in one call.

        Returns ``(None, [])`` when the element does not exist. For
        nodes the second tuple element is always ``[]``. Backends that
        natively support a single-request recursive fetch (Overpass,
        OSM API ``/full``) MUST implement this in one round-trip;
        backends that cannot SHOULD fall back to composing
        :meth:`get_element` + :meth:`get_children`.
        """
        ...
