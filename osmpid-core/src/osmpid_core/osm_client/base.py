"""Abstract contract for OSM data retrieval.

:class:`OsmClient` is a structural :class:`typing.Protocol`; concrete backends
satisfy it without subclassing.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Protocol, runtime_checkable

from pydantic import ConfigDict, Field, field_validator
from pydantic.dataclasses import dataclass

from osmpid_core.model import ElementType

_MODEL_CONFIG = ConfigDict(strict=True)
PositiveInt = Annotated[int, Field(gt=0)]


@dataclass(frozen=True, config=_MODEL_CONFIG)
class OsmElement:
    """Immutable snapshot of an OSM element as returned by a backend.

    ``visible=False`` indicates a soft-deleted element. ``member_refs`` points
    to child elements (member nodes for ways; members for relations) and is
    empty for nodes.
    """

    element_type: ElementType
    element_id: PositiveInt
    version: PositiveInt
    timestamp: datetime
    visible: bool
    tags: dict[str, str] = Field(default_factory=dict)
    member_refs: tuple[tuple[ElementType, int], ...] = ()

    @field_validator("timestamp")
    @classmethod
    def _require_utc(cls, v: datetime) -> datetime:
        tz = v.tzinfo
        if tz is None or tz.utcoffset(v) != UTC.utcoffset(v):
            raise ValueError("timestamp must be tz-aware UTC")
        return v


@runtime_checkable
class OsmClient(Protocol):
    """Read-only view of OSM data, backend-agnostic."""

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        """Fetch the element and its full descendant tree in one round-trip.

        Returns ``(None, [])`` if the element does not exist. Backends without
        native recursive fetch should compose :meth:`get_element` and
        :meth:`get_children`.
        """
        ...
