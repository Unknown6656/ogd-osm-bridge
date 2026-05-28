"""Immutable data model for OSM Persistent IDs (OSMPID).

This module defines the in-memory representation of an OSMPID as a set of
frozen dataclasses with slot-based instances. The structural rules follow
``contracts/osmpid-grammar.ebnf`` (frozen as part of contracts v0.1.0).

Public exports:

* :class:`ElementType` — closed enum of OSM element types.
* :class:`Tag` — a single tag (key with optional value); URL-decoded form.
* :class:`PersistentId` — the full structured OSMPID.
* :class:`ValidationStatus` — closed enum of validate() outcomes (SPECS §5).
* :class:`ChangedReason` — flag bundle explaining why a PID is ``changed``.
* :class:`ValidationResult` — full result of :func:`osmpid_core.validate`.

All dataclasses are ``frozen=True, slots=True`` so instances are hashable,
cheap, and safe to share across threads. Validation occurs in
``__post_init__`` and raises ``ValueError`` on any contract violation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class ElementType(StrEnum):
    """Closed enum of OSM element types per SPECS §3.1."""

    NODE = "node"
    WAY = "way"
    RELATION = "relation"


@dataclass(frozen=True, slots=True)
class Tag:
    """A single OSM tag.

    The ``key`` is required and non-empty (per the grammar's ``tag_key``
    production). ``value`` is optional: a tag may be expressed as just a
    key (e.g. ``building``), which represents the presence of that key
    irrespective of its value. ``key`` and ``value`` carry the *decoded*
    (non-URL-encoded) string content — encoding is handled at the parser
    boundary.
    """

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
    """Structured form of an OSMPID.

    Fields:

    * ``element_type`` — OSM element kind (node / way / relation).
    * ``element_id`` — source-local OSM object id, strictly positive.
    * ``element_version`` — OSM version at retrieval, strictly positive.
    * ``latest_child_timestamp`` — optional UTC, tz-aware ``datetime``;
      ``None`` for elements with no children (e.g. nodes).
    * ``tags`` — an ordered, immutable tuple of :class:`Tag` instances;
      empty if no tags are embedded in the OSMPID.

    The dataclass is frozen, so equality is structural and instances are
    hashable.  ``__post_init__`` enforces the contracts above and raises
    ``ValueError`` on violations.
    """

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


# ---------------------------------------------------------------------------
# Validation result types (SPECS §5; mirrors contracts/openapi.yaml)
# ---------------------------------------------------------------------------


class ValidationStatus(StrEnum):
    """Closed enum of validation outcomes per SPECS §5.

    The five possible outcomes from :func:`osmpid_core.validate`. The
    OpenAPI contract also defines a sixth ``malformed`` value, but that
    case is surfaced by the parser (:class:`MalformedOsmpidError`) before
    the validator is reached, so it does not appear here.
    """

    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ChangedReason:
    """Reasons an OSMPID is considered ``changed``.

    Mirrors the ``ChangedReason`` schema in ``contracts/openapi.yaml``.
    Multiple flags may be true simultaneously: a version bump combined
    with a child timestamp bump combined with a removed tag is allowed
    and common in practice.

    Only meaningful when wrapped in a :class:`ValidationResult` with
    ``status == ValidationStatus.CHANGED``. The convenience
    :meth:`any` predicate returns ``True`` iff at least one flag is set;
    a :class:`ChangedReason` with no flags set indicates an internal
    bug (the caller should have returned ``UNCHANGED`` instead).
    """

    version_changed: bool = False
    child_changed: bool = False
    tag_changed: bool = False

    def any(self) -> bool:
        """Return ``True`` iff at least one ``*_changed`` flag is set."""
        return self.version_changed or self.child_changed or self.tag_changed


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """The result of comparing a stored :class:`PersistentId` to OSM state.

    Field presence depends on ``status`` (see SPECS §5 and the
    ``ValidationResult`` schema in ``contracts/openapi.yaml``):

    * ``unchanged`` — ``latest_timestamp`` is set; the other optional
      fields are ``None``.
    * ``changed`` — ``changed_reason`` is set with at least one flag
      true; ``current_pid`` is the freshly-built PID reflecting the
      current OSM state (preserving the stored tag set so callers can
      compare strings if they want); ``latest_timestamp`` is set.
    * ``deleted`` — ``latest_timestamp`` is set to the deletion
      timestamp; other optional fields are ``None``.
    * ``unknown`` — every optional field is ``None``.

    The dataclass is frozen with slots so instances are hashable and
    cheap to share across threads.
    """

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
