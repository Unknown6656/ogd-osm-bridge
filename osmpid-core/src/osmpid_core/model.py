"""Immutable data model for OSM Persistent IDs."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import ConfigDict, Field, field_validator, model_validator
from pydantic.dataclasses import dataclass

_MODEL_CONFIG = ConfigDict(strict=True)
PositiveInt = Annotated[int, Field(gt=0)]
NonEmptyStr = Annotated[str, Field(min_length=1)]


def _require_utc(v: datetime | None) -> datetime | None:
    if v is None:
        return v
    tz = v.tzinfo
    if tz is None or tz.utcoffset(v) != UTC.utcoffset(v):
        raise ValueError("must be tz-aware UTC")
    return v


class ElementType(StrEnum):
    """OSM element kinds."""

    NODE = "node"
    WAY = "way"
    RELATION = "relation"


@dataclass(frozen=True, config=_MODEL_CONFIG)
class Tag:
    """A single OSM tag. ``value=None`` means key-only (presence-only)."""

    key: NonEmptyStr
    value: str | None = None


@dataclass(frozen=True, config=_MODEL_CONFIG)
class PersistentId:
    """Structured form of an OSMPID."""

    element_type: ElementType
    element_id: PositiveInt
    element_version: PositiveInt
    latest_child_timestamp: datetime | None = None
    tags: tuple[Tag, ...] = ()

    @field_validator("latest_child_timestamp")
    @classmethod
    def _check_utc(cls, v: datetime | None) -> datetime | None:
        return _require_utc(v)

    @model_validator(mode="after")
    def _reject_timestamp_on_node(self) -> PersistentId:
        # Nodes have no children, so a child-timestamp is structurally
        # meaningless; carrying one would let validator.is_child_changed
        # silently ignore it and mask real change-detection bugs.
        if (
            self.element_type is ElementType.NODE
            and self.latest_child_timestamp is not None
        ):
            raise ValueError(
                "latest_child_timestamp is not permitted on a node — nodes have no children"
            )
        return self


class ValidationStatus(StrEnum):
    """Outcomes of :func:`osmpid_core.validate`."""

    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"


@dataclass(frozen=True, config=_MODEL_CONFIG)
class ChangedReason:
    """Flags explaining why a PID is ``changed``. Multiple may be true."""

    version_changed: bool = False
    child_changed: bool = False
    tag_changed: bool = False

    def any(self) -> bool:
        return self.version_changed or self.child_changed or self.tag_changed


@dataclass(frozen=True, config=_MODEL_CONFIG)
class ValidationResult:
    """Result of comparing a stored :class:`PersistentId` to OSM state."""

    status: ValidationStatus
    changed_reason: ChangedReason | None = None
    current_pid: PersistentId | None = None
    latest_timestamp: datetime | None = None

    @field_validator("latest_timestamp")
    @classmethod
    def _check_utc(cls, v: datetime | None) -> datetime | None:
        return _require_utc(v)
