"""Strict parser and serializer for OSMPID strings.

Round-trip: ``parse(serialize(pid)) == pid``.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from urllib.parse import quote, unquote

from osmpid_core.model import ElementType, PersistentId, Tag

__all__ = ["MalformedOsmpidError", "parse", "serialize"]


class MalformedOsmpidError(ValueError):
    """Raised when an input string does not conform to the OSMPID grammar.

    ``offset`` is the zero-based byte position of the violation (or ``None``).
    """

    def __init__(self, message: str, offset: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.offset = offset

    def __str__(self) -> str:  # pragma: no cover — cosmetic
        if self.offset is None:
            return self.message
        return f"{self.message} (at offset {self.offset})"


_POSINT_RE: re.Pattern[str] = re.compile(r"[1-9][0-9]*")

_TIMESTAMP_RE: re.Pattern[str] = re.compile(
    r"[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])"
    r"T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z"
)

_TAG_KEY_RE: re.Pattern[str] = re.compile(r"(?:[A-Za-z0-9\-._~:]|%[0-9A-Fa-f]{2})+")
_TAG_VALUE_RE: re.Pattern[str] = re.compile(r"(?:[A-Za-z0-9\-._~:]|%[0-9A-Fa-f]{2})*")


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
    if not _TIMESTAMP_RE.fullmatch(token):
        raise MalformedOsmpidError(
            f"latest_child_timestamp must be ISO 8601 UTC with trailing 'Z' "
            f"at second precision, got {token!r}",
            offset,
        )
    try:
        return datetime(
            int(token[0:4]), int(token[5:7]), int(token[8:10]),
            int(token[11:13]), int(token[14:16]), int(token[17:19]),
            tzinfo=UTC,
        )
    except ValueError as exc:
        # Catches calendar-invalid dates like February 30 that the regex can't.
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
    parsed: list[Tag] = []
    seen_keys: set[str] = set()
    cursor = section_offset
    for raw in tag_section.split("&"):
        if raw == "":
            raise MalformedOsmpidError("empty tag entry between '&' separators", cursor)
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
        if decoded_key == "":  # pragma: no cover — unreachable given _TAG_KEY_RE
            raise MalformedOsmpidError("tag key must not be empty after URL-decoding", cursor)
        if decoded_key in seen_keys:
            raise MalformedOsmpidError(
                f"duplicate tag key {decoded_key!r}; each key may appear at most once",
                cursor,
            )
        seen_keys.add(decoded_key)
        decoded_value = unquote(raw_value) if raw_value is not None else None
        parsed.append(Tag(key=decoded_key, value=decoded_value))
        cursor += len(raw) + 1
    return tuple(parsed)


def parse(s: str) -> PersistentId:
    """Parse an OSMPID string into a :class:`PersistentId`.

    Raises :class:`MalformedOsmpidError` on any grammar violation.
    """
    if not isinstance(s, str):
        raise MalformedOsmpidError(f"input must be str, got {type(s).__name__}")
    if s == "":
        raise MalformedOsmpidError("OSMPID string must not be empty", 0)
    ws_match = re.search(r"\s", s)
    if ws_match is not None:
        raise MalformedOsmpidError(
            "whitespace is not permitted inside an OSMPID",
            ws_match.start(),
        )

    if "?" in s:
        head, _, tag_section = s.partition("?")
        tag_offset = len(head) + 1
    else:
        head = s
        tag_section = None
        tag_offset = -1

    if ";" in head:
        core, _, ts_section = head.partition(";")
        ts_offset = len(core) + 1
    else:
        core = head
        ts_section = None
        ts_offset = -1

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
        if element_type is ElementType.NODE:
            raise MalformedOsmpidError(
                "nodes have no children — ';<timestamp>' segment is not permitted",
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
    """Render a :class:`PersistentId` to its canonical OSMPID string."""
    if not isinstance(pid, PersistentId):
        raise TypeError(f"serialize expects PersistentId, got {type(pid).__name__}")

    parts: list[str] = [f"{pid.element_type.value}/{pid.element_id}@{pid.element_version}"]

    if pid.latest_child_timestamp is not None:
        ts = pid.latest_child_timestamp.astimezone(UTC)
        parts.append(";")
        parts.append(ts.strftime("%Y-%m-%dT%H:%M:%SZ"))

    if pid.tags:
        parts.append("?")
        # Widen ``safe`` to keep OSM keys like ``addr:city`` readable on the wire.
        encoded_tags: list[str] = []
        for tag in pid.tags:
            key = quote(tag.key, safe=":")
            if tag.value is None:
                encoded_tags.append(key)
            else:
                encoded_tags.append(f"{key}={quote(tag.value, safe=':')}")
        parts.append("&".join(encoded_tags))

    return "".join(parts)
