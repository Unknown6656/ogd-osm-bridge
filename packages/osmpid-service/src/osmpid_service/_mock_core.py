"""In-package mock of the future ``osmpid_core`` public API.

This module exists so that WP-D (the HTTP service) can be developed before
WP-A / WP-C land. It defines the Protocol-like surface the real package will
expose, plus simple regex-driven implementations of ``parse`` / ``serialize``
/ ``validate`` / ``generate`` keyed by element id so tests can exercise every
``ValidationStatus`` branch.

At integration milestone **M3** this file is deleted and every import is
re-pointed at the real ``osmpid_core`` distribution.

Test routing convention (used by validate-mock):

* ``element_id`` ending in ``0`` -> ``unchanged``
* ``element_id`` ending in ``1`` -> ``changed`` (all reasons true)
* ``element_id`` ending in ``2`` -> ``deleted``
* ``element_id`` ending in ``3`` -> ``unknown``
* anything else                  -> ``unchanged``
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Protocol


class ElementType(StrEnum):
    """OSM element types — node, way, relation."""

    NODE = "node"
    WAY = "way"
    RELATION = "relation"


@dataclass(frozen=True)
class Tag:
    """A single OSM tag. ``value`` is ``None`` when only key-presence matters."""

    key: str
    value: str | None = None


@dataclass(frozen=True)
class PersistentId:
    """Structured form of an OSMPID, matching ``contracts/openapi.yaml``."""

    element_type: ElementType
    element_id: int
    element_version: int
    latest_child_timestamp: datetime | None = None
    tags: tuple[Tag, ...] = field(default_factory=tuple)


class ValidationStatus(StrEnum):
    """Outcome of an OSMPID validation (closed set of 5 values)."""

    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"
    MALFORMED = "malformed"


@dataclass(frozen=True)
class ChangedReason:
    """Reasons an OSMPID is considered ``changed``. Multiple may be ``True``."""

    version_changed: bool = False
    child_changed: bool = False
    tag_changed: bool = False


@dataclass(frozen=True)
class ValidationResult:
    """Result of validating an OSMPID against current OSM state."""

    status: ValidationStatus
    changed_reason: ChangedReason | None = None
    current_pid: PersistentId | None = None
    latest_timestamp: datetime | None = None


class MalformedOsmpidError(ValueError):
    """Raised by :func:`parse` when an OSMPID string is unparseable."""


class OsmClient(Protocol):
    """Minimal Protocol the real ``osmpid_core`` will require of an OSM client.

    The service depends only on this Protocol; the concrete client is injected
    via ``deps.get_osm_client``. The mock in this file ignores the client.
    """

    def ping(self) -> bool:  # pragma: no cover - protocol declaration
        """Return ``True`` if the upstream OSM source is reachable."""
        ...


# --- Parsing ----------------------------------------------------------------

# Grammar (per contracts/osmpid-grammar.ebnf):
#   ELEMENT_TYPE "/" <id> "@" <version> [";" ISO_DATE_TIME] ["?" TAG_LIST]
_OSMPID_RE = re.compile(
    r"^(?P<type>node|way|relation)"
    r"/(?P<id>[1-9][0-9]*)"
    r"@(?P<version>[1-9][0-9]*)"
    r"(?:;(?P<ts>[0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])"
    r"T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z))?"
    r"(?:\?(?P<tags>[^?]+))?$"
)


def parse(s: str) -> PersistentId:
    """Parse an OSMPID string into a :class:`PersistentId`.

    Raises :class:`MalformedOsmpidError` if ``s`` does not match the grammar.
    """
    if not isinstance(s, str) or not s:
        raise MalformedOsmpidError("OSMPID must be a non-empty string")
    m = _OSMPID_RE.match(s)
    if m is None:
        raise MalformedOsmpidError(f"OSMPID does not match grammar: {s!r}")

    ts_raw = m.group("ts")
    ts: datetime | None = None
    if ts_raw is not None:
        # Trailing 'Z' -> +00:00 for fromisoformat (py 3.11+ accepts 'Z' on 3.12).
        ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))

    tags_raw = m.group("tags")
    tags: tuple[Tag, ...] = ()
    if tags_raw:
        parsed: list[Tag] = []
        for piece in tags_raw.split("&"):
            if not piece:
                raise MalformedOsmpidError(f"empty tag entry in {s!r}")
            if "=" in piece:
                k, v = piece.split("=", 1)
                if not k:
                    raise MalformedOsmpidError(f"empty tag key in {s!r}")
                parsed.append(Tag(key=k, value=v))
            else:
                parsed.append(Tag(key=piece, value=None))
        tags = tuple(parsed)

    return PersistentId(
        element_type=ElementType(m.group("type")),
        element_id=int(m.group("id")),
        element_version=int(m.group("version")),
        latest_child_timestamp=ts,
        tags=tags,
    )


def serialize(pid: PersistentId) -> str:
    """Render a :class:`PersistentId` back into its canonical string form."""
    out = f"{pid.element_type.value}/{pid.element_id}@{pid.element_version}"
    if pid.latest_child_timestamp is not None:
        ts = pid.latest_child_timestamp.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        out += f";{ts}"
    if pid.tags:
        parts = [f"{t.key}={t.value}" if t.value is not None else t.key for t in pid.tags]
        out += "?" + "&".join(parts)
    return out


# --- Mock validate / generate ----------------------------------------------

# A canned "current" timestamp used by the mock so tests are deterministic.
_FAKE_NOW = datetime(2026, 5, 28, 12, 0, 0, tzinfo=UTC)


def validate(pid: PersistentId, client: OsmClient | None = None) -> ValidationResult:
    """Mock validator: returns a deterministic result based on ``element_id``.

    See module docstring for the routing convention. The real
    :mod:`osmpid_core.validator` will replace this at M3.
    """
    del client  # mock ignores the client

    last_digit = pid.element_id % 10

    if last_digit == 1:
        bumped = PersistentId(
            element_type=pid.element_type,
            element_id=pid.element_id,
            element_version=pid.element_version + 1,
            latest_child_timestamp=_FAKE_NOW,
            tags=pid.tags,
        )
        return ValidationResult(
            status=ValidationStatus.CHANGED,
            changed_reason=ChangedReason(
                version_changed=True, child_changed=True, tag_changed=True
            ),
            current_pid=bumped,
            latest_timestamp=_FAKE_NOW,
        )
    if last_digit == 2:
        return ValidationResult(status=ValidationStatus.DELETED)
    if last_digit == 3:
        return ValidationResult(status=ValidationStatus.UNKNOWN)

    # Default: unchanged.
    return ValidationResult(
        status=ValidationStatus.UNCHANGED,
        current_pid=pid,
        latest_timestamp=pid.latest_child_timestamp or _FAKE_NOW,
    )


def generate(
    element_type: ElementType | str,
    element_id: int,
    client: OsmClient | None = None,
    tags: tuple[Tag, ...] | None = None,
) -> PersistentId:
    """Mock generator: returns a synthesized PersistentId.

    ``element_id`` ending in ``9`` is treated as "not found" -> raises
    :class:`LookupError` so the route can map it to a 404.
    """
    del client
    if isinstance(element_type, str):
        element_type = ElementType(element_type)

    if element_id % 10 == 9:
        raise LookupError(f"OSM object not found: {element_type.value}/{element_id}")

    # Nodes have no child elements -> no timestamp; ways/relations -> _FAKE_NOW.
    ts: datetime | None = None if element_type is ElementType.NODE else _FAKE_NOW
    return PersistentId(
        element_type=element_type,
        element_id=element_id,
        element_version=1,
        latest_child_timestamp=ts,
        tags=tuple(tags or ()),
    )
