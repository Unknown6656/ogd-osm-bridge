"""Immutable data model for OSM Persistent IDs (OSMPID).

This module defines the in-memory representation of an OSMPID as a set of
frozen dataclasses with slot-based instances. The structural rules follow
``contracts/osmpid-grammar.ebnf`` (frozen as part of contracts v0.1.0).

Public exports:

* :class:`ElementType` — closed enum of OSM element types.
* :class:`Tag` — a single tag (key with optional value); URL-decoded form.
* :class:`PersistentId` — the full structured OSMPID.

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
