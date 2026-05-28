"""Parse and serialize OSMPID strings."""

import datetime
import re
import urllib.parse

from .exceptions import ParseError
from .models import OSMElementType, OSMPermanentID

# Pattern: element_type/osm_id@version[;ISO8601][?tags]
_OSPID_RE = re.compile(
    r"^(?P<type>node|way|relation)/(?P<id>\d+)@(?P<version>\d+)"
    r"(;(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z))?"
    r"(\?(?P<tags>.*))?$",
    re.IGNORECASE,
)


def parse_osmpid(raw: str) -> OSMPermanentID:
    """Parse an OSMPID string into an OSMPermanentID object.

    Args:
        raw: OSMPID string, e.g. "node/2641352539@7;2026-03-12T10:15:00Z?amenity=bar"

    Returns:
        OSMPermanentID instance.

    Raises:
        ParseError: If the string is not a valid OSMPID.
    """
    if not isinstance(raw, str):
        raise ParseError(f"Expected string, got {type(raw).__name__}")

    match = _OSPID_RE.match(raw)
    if not match:
        raise ParseError(f"Invalid OSMPID format: {raw!r}")

    element_type = OSMElementType(match.group("type").lower())
    osm_id = int(match.group("id"))
    version_number = int(match.group("version"))

    timestamp = None
    if match.group("timestamp"):
        timestamp = datetime.datetime.strptime(
            match.group("timestamp"), "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=datetime.timezone.utc)

    tags: dict[str, str | None] = {}
    if match.group("tags"):
        for tag in match.group("tags").split("&"):
            if "=" in tag:
                k, v = tag.split("=", 1)
                tags[urllib.parse.unquote(k)] = urllib.parse.unquote(v)
            else:
                tags[urllib.parse.unquote(tag)] = None

    return OSMPermanentID(
        element_type=element_type,
        osm_id=osm_id,
        version_number=version_number,
        timestamp=timestamp,
        tags=tags,
    )


def serialize_osmpid(ospid: OSMPermanentID) -> str:
    """Serialize an OSMPermanentID to its string representation.

    Args:
        ospid: The OSMPermanentID to serialize.

    Returns:
        OSMPID string.
    """
    return str(ospid)
