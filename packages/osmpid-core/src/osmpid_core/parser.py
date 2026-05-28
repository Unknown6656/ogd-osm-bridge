"""Strict parser and serializer for the OSM Persistent ID (OSMPID) string form.

The grammar implemented here is ``contracts/osmpid-grammar.ebnf`` (frozen as
part of contracts v0.1.0). The parser performs *no* I/O and pulls in zero
third-party dependencies.

Round-trip property::

    parse(serialize(pid)) == pid

Key design decisions (mirroring ``contracts/CHANGELOG.md`` v0.1.0):

* The separator between ``latest_child_timestamp`` and ``tags`` is ``?``
  (the SPECS §6 ``;amenity`` example is treated as an editorial slip).
* Tag keys and values are URL-encoded on the wire (``%XX`` octets) using
  the RFC 3986 unreserved character class. On the in-memory side, the
  decoded form is exposed to callers.
* Timestamps MUST be ISO 8601 UTC with a literal trailing ``Z`` at second
  precision. Offsets like ``+00:00``, fractional seconds, and any other
  variant are rejected with :class:`MalformedOsmpidError`.
* Duplicate tag keys are rejected (the OSMPID identity comparison relies
  on tag-set semantics; duplicates would make round-tripping order-
  dependent and conflict with OSM's own per-element key uniqueness).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from urllib.parse import quote, unquote

from osmpid_core.model import ElementType, PersistentId, Tag

__all__ = ["MalformedOsmpidError", "parse", "serialize"]

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class MalformedOsmpidError(ValueError):
    """Raised when an input string does not conform to the OSMPID grammar.

    Attributes:
        message: Human-readable explanation of what failed.
        offset:  Optional zero-based byte offset inside the input string
                 at which the parser detected the violation. ``None`` if
                 the error is not tied to a specific position.
    """

    def __init__(self, message: str, offset: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.offset = offset

    def __str__(self) -> str:  # pragma: no cover — cosmetic
        if self.offset is None:
            return self.message
        return f"{self.message} (at offset {self.offset})"


# ---------------------------------------------------------------------------
# Regexes — anchored, strict, no whitespace tolerance.
# ---------------------------------------------------------------------------

# Strictly positive integer with no leading zeros.
_POSINT_RE: re.Pattern[str] = re.compile(r"[1-9][0-9]*")

# ISO 8601 UTC, second precision, literal trailing 'Z'.
_TIMESTAMP_RE: re.Pattern[str] = re.compile(
    r"[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])"
    r"T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z"
)

# URL-encoded tag key (one or more chars). Must not be empty.
_TAG_KEY_RE: re.Pattern[str] = re.compile(r"(?:[A-Za-z0-9\-._~:]|%[0-9A-Fa-f]{2})+")

# URL-encoded tag value (zero or more chars). Empty value is permitted.
_TAG_VALUE_RE: re.Pattern[str] = re.compile(r"(?:[A-Za-z0-9\-._~:]|%[0-9A-Fa-f]{2})*")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _require(condition: bool, message: str, offset: int | None) -> None:
    if not condition:
        raise MalformedOsmpidError(message, offset)


def _parse_element_type(token: str, offset: int) -> ElementType:
    try:
        return ElementType(token)
    except ValueError as exc:
        raise MalformedOsmpidError(
            f"invalid element_type {token!r}; expected one of node, way, relation",
            offset,
        ) from exc


def _parse_posint(token: str, field_name: str, offset: int) -> int:
    if not _POSINT_RE.fullmatch(token):
        raise MalformedOsmpidError(
            f"{field_name} must be a positive integer with no leading zeros, got {token!r}",
            offset,
        )
    return int(token)


def _parse_timestamp(token: str, offset: int) -> datetime:
    # Reject ANY trailing offset notation (e.g. +00:00) before regex match.
    if not _TIMESTAMP_RE.fullmatch(token):
        raise MalformedOsmpidError(
            f"latest_child_timestamp must be ISO 8601 UTC with trailing 'Z' "
            f"at second precision, got {token!r}",
            offset,
        )
    # Build a tz-aware datetime; the regex above already guarantees a sane shape.
    year = int(token[0:4])
    month = int(token[5:7])
    day = int(token[8:10])
    hour = int(token[11:13])
    minute = int(token[14:16])
    second = int(token[17:19])
    try:
        return datetime(year, month, day, hour, minute, second, tzinfo=UTC)
    except ValueError as exc:
        # Catches e.g. February 30 — calendar-level invalidity not catchable by regex.
        raise MalformedOsmpidError(
            f"latest_child_timestamp {token!r} is not a valid calendar date",
            offset,
        ) from exc


def _parse_tag_list(tag_section: str, section_offset: int) -> tuple[Tag, ...]:
    if tag_section == "":
        raise MalformedOsmpidError(
            "tag list after '?' must contain at least one tag",
            section_offset,
        )
    raw_tags = tag_section.split("&")
    parsed: list[Tag] = []
    seen_keys: set[str] = set()
    cursor = section_offset
    for raw in raw_tags:
        if raw == "":
            raise MalformedOsmpidError(
                "empty tag entry between '&' separators",
                cursor,
            )
        if "=" in raw:
            raw_key, raw_value = raw.split("=", 1)
        else:
            raw_key, raw_value = raw, None
        if not _TAG_KEY_RE.fullmatch(raw_key):
            raise MalformedOsmpidError(
                f"invalid tag key {raw_key!r}: must match URL-encoded unreserved set",
                cursor,
            )
        if raw_value is not None and not _TAG_VALUE_RE.fullmatch(raw_value):
            raise MalformedOsmpidError(
                f"invalid tag value {raw_value!r}: must match URL-encoded unreserved set",
                cursor + len(raw_key) + 1,
            )
        decoded_key = unquote(raw_key)
        # The _TAG_KEY_RE pattern requires at least one character, and the
        # unreserved character class cannot URL-decode to empty, so this
        # branch is defensive only.
        if decoded_key == "":  # pragma: no cover
            raise MalformedOsmpidError("tag key must not be empty after URL-decoding", cursor)
        if decoded_key in seen_keys:
            raise MalformedOsmpidError(
                f"duplicate tag key {decoded_key!r}; each key may appear at most once",
                cursor,
            )
        seen_keys.add(decoded_key)
        decoded_value = unquote(raw_value) if raw_value is not None else None
        parsed.append(Tag(key=decoded_key, value=decoded_value))
        cursor += len(raw) + 1  # +1 for the '&'
    return tuple(parsed)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def parse(s: str) -> PersistentId:
    """Parse an OSMPID string into a :class:`PersistentId`.

    Strict grammar adherence per ``contracts/osmpid-grammar.ebnf``. Raises
    :class:`MalformedOsmpidError` on any deviation, with an ``offset``
    pointing at (or near) the first invalid character.

    Notes:
        * Whitespace anywhere in the input is rejected.
        * Tag keys are URL-decoded; duplicates (after decoding) are an error.
        * Timestamps must use the trailing ``Z`` form; offsets like
          ``+00:00`` are rejected even though they denote UTC.
    """
    if not isinstance(s, str):
        raise MalformedOsmpidError(f"input must be str, got {type(s).__name__}")
    if s == "":
        raise MalformedOsmpidError("OSMPID string must not be empty", 0)
    # No whitespace anywhere.
    ws_match = re.search(r"\s", s)
    if ws_match is not None:
        raise MalformedOsmpidError(
            "whitespace is not permitted inside an OSMPID",
            ws_match.start(),
        )

    # Split off optional tag section first (delimited by '?').
    if "?" in s:
        head, _, tag_section = s.partition("?")
        tag_offset = len(head) + 1
    else:
        head = s
        tag_section = None
        tag_offset = -1

    # Split off optional timestamp section (delimited by ';').
    if ";" in head:
        core, _, ts_section = head.partition(";")
        ts_offset = len(core) + 1
    else:
        core = head
        ts_section = None
        ts_offset = -1

    # Core: ELEMENT_TYPE '/' ELEMENT_ID '@' VERSION
    _require("/" in core, "missing '/' between element_type and element_id", 0)
    et_token, _, rest = core.partition("/")
    _require("@" in rest, "missing '@' between element_id and element_version", len(et_token) + 1)
    id_token, _, ver_token = rest.partition("@")

    element_type = _parse_element_type(et_token, 0)
    element_id = _parse_posint(id_token, "element_id", len(et_token) + 1)
    element_version = _parse_posint(
        ver_token,
        "element_version",
        len(et_token) + 1 + len(id_token) + 1,
    )

    timestamp: datetime | None = None
    if ts_section is not None:
        if ts_section == "":
            raise MalformedOsmpidError(
                "';' must be followed by an ISO 8601 UTC timestamp",
                ts_offset,
            )
        timestamp = _parse_timestamp(ts_section, ts_offset)

    tags: tuple[Tag, ...] = ()
    if tag_section is not None:
        tags = _parse_tag_list(tag_section, tag_offset)

    return PersistentId(
        element_type=element_type,
        element_id=element_id,
        element_version=element_version,
        latest_child_timestamp=timestamp,
        tags=tags,
    )


def serialize(pid: PersistentId) -> str:
    """Render a :class:`PersistentId` back to its canonical OSMPID string.

    Guarantees ``parse(serialize(p)) == p`` for any valid ``PersistentId``.
    Tag keys and values are percent-encoded with RFC 3986 unreserved as the
    safe set; this means anything outside ``A-Z a-z 0-9 - . _ ~`` will be
    encoded. The colon ``:`` from OSM key conventions (e.g. ``addr:city``)
    is included in the grammar's unreserved set, but ``urllib`` percent-
    encodes colons by default; we therefore widen ``safe`` to include
    ``:`` to keep human-readable OSM tags readable on the wire.
    """
    if not isinstance(pid, PersistentId):
        raise TypeError(f"serialize expects PersistentId, got {type(pid).__name__}")

    parts: list[str] = [f"{pid.element_type.value}/{pid.element_id}@{pid.element_version}"]

    if pid.latest_child_timestamp is not None:
        ts = pid.latest_child_timestamp.astimezone(UTC)
        parts.append(";")
        parts.append(ts.strftime("%Y-%m-%dT%H:%M:%SZ"))

    if pid.tags:
        parts.append("?")
        encoded_tags: list[str] = []
        for tag in pid.tags:
            key = quote(tag.key, safe=":")
            if tag.value is None:
                encoded_tags.append(key)
            else:
                value = quote(tag.value, safe=":")
                encoded_tags.append(f"{key}={value}")
        parts.append("&".join(encoded_tags))

    return "".join(parts)
