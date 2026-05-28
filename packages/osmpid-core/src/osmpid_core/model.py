"""Immutable data model for OSM Persistent IDs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class ElementType(StrEnum):
    """OSM element kinds."""

    NODE = "node"
    WAY = "way"
    RELATION = "relation"


@dataclass(frozen=True, slots=True)
class Tag:
    """A single OSM tag. ``value=None`` means key-only (presence-only)."""

    key: str
    value: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.key, str):
            raise ValueError("Tag.key must be a string")
        if self.key == "":
            raise ValueError("Tag.key must not be empty")
        if self.value is not None and not isinstance(self.value, str):
            raise ValueError("Tag.value must be a string or None")


@dataclass(frozen=True, slots=True)
class PersistentId:
    """Structured form of an OSMPID."""

    element_type: ElementType
    element_id: int
    element_version: int
    latest_child_timestamp: datetime | None = None
    tags: tuple[Tag, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.element_type, ElementType):
            raise ValueError(
                f"element_type must be ElementType, got {type(self.element_type).__name__}"
            )
        if not isinstance(self.element_id, int) or isinstance(self.element_id, bool):
            raise ValueError("element_id must be an int")
        if self.element_id <= 0:
            raise ValueError(f"element_id must be > 0, got {self.element_id}")
        if not isinstance(self.element_version, int) or isinstance(self.element_version, bool):
            raise ValueError("element_version must be an int")
        if self.element_version <= 0:
            raise ValueError(f"element_version must be > 0, got {self.element_version}")
        if self.latest_child_timestamp is not None:
            if not isinstance(self.latest_child_timestamp, datetime):
                raise ValueError("latest_child_timestamp must be datetime or None")
            tz = self.latest_child_timestamp.tzinfo
            if tz is None or tz.utcoffset(self.latest_child_timestamp) != UTC.utcoffset(
                self.latest_child_timestamp
            ):
                raise ValueError("latest_child_timestamp must be tz-aware UTC")
        if not isinstance(self.tags, tuple):
            raise ValueError("tags must be a tuple")
        for tag in self.tags:
            if not isinstance(tag, Tag):
                raise ValueError("tags must contain only Tag instances")


class ValidationStatus(StrEnum):
    """Outcomes of :func:`osmpid_core.validate`."""

    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ChangedReason:
    """Flags explaining why a PID is ``changed``. Multiple may be true."""

    version_changed: bool = False
    child_changed: bool = False
    tag_changed: bool = False

    def any(self) -> bool:
        return self.version_changed or self.child_changed or self.tag_changed


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Result of comparing a stored :class:`PersistentId` to OSM state."""

    status: ValidationStatus
    changed_reason: ChangedReason | None = None
    current_pid: PersistentId | None = None
    latest_timestamp: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, ValidationStatus):
            raise ValueError(
                f"status must be ValidationStatus, got {type(self.status).__name__}"
            )
        if self.changed_reason is not None and not isinstance(
            self.changed_reason, ChangedReason
        ):
            raise ValueError("changed_reason must be ChangedReason or None")
        if self.current_pid is not None and not isinstance(self.current_pid, PersistentId):
            raise ValueError("current_pid must be PersistentId or None")
        if self.latest_timestamp is not None:
            if not isinstance(self.latest_timestamp, datetime):
                raise ValueError("latest_timestamp must be datetime or None")
            tz = self.latest_timestamp.tzinfo
            if tz is None or tz.utcoffset(self.latest_timestamp) != UTC.utcoffset(
                self.latest_timestamp
            ):
                raise ValueError("latest_timestamp must be tz-aware UTC")
