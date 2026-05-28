from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable

from .osmpid import ElementType, Tag


@dataclass(frozen=True)
class Element:
    """Snapshot of an OSM element as currently stored upstream."""

    type: ElementType
    id: int
    version: int
    latest_child_timestamp: datetime | None
    visible: bool
    tags: list[Tag] = field(default_factory=list)


@runtime_checkable
class DataServiceBase(Protocol):
    """Abstract data source needed to validate an OSMPID against live OSM state."""

    def get_element(self, type: ElementType, id: int) -> Element | None:
        """Return an element snapshot, or `None` if no such id ever existed."""
        ...


@runtime_checkable
class DataServiceHistory(Protocol):
    """A data source that support historic data"""

    def get_element(self, type: ElementType, id: int, version: int | None = None) -> Element | None:
        ...

type DataService = DataServiceBase | DataServiceHistory
