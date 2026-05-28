"""Core data types for OSM Persistent IDs."""

import datetime
import enum
import urllib.parse
from dataclasses import dataclass, field


class OSMElementType(str, enum.Enum):
    """Enumeration for OSM element types."""

    NODE = "node"
    WAY = "way"
    RELATION = "relation"


@dataclass(frozen=True)
class OSMElementData:
    """Parsed data from an OSM API element response."""

    element_type: OSMElementType
    element_id: int
    version: int
    timestamp: datetime.datetime
    visible: bool
    tags: dict[str, str] = field(default_factory=dict)
    # For ways: list of node refs
    node_refs: list[int] | None = None
    # For relations: list of (type, role, ref) tuples
    members: list[tuple[OSMElementType, str, int]] | None = None


@dataclass(frozen=True)
class OSMPermanentID:
    """Persistent identifier for an OSM element.

    Format: ELEMENT_TYPE/osm_id@version[;ISO_8601_TIMESTAMP][?TAG_LIST]
    """

    element_type: OSMElementType
    osm_id: int
    version_number: int
    timestamp: datetime.datetime | None = None
    tags: dict[str, str | None] | None = None

    def __post_init__(self):
        if self.tags is None:
            object.__setattr__(self, "tags", {})

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, OSMPermanentID):
            return False
        return (
            self.element_type == other.element_type
            and self.osm_id == other.osm_id
            and self.version_number == other.version_number
            and self.timestamp == other.timestamp
            and self.tags == other.tags
        )

    def __hash__(self) -> int:
        tags_hash = hash(tuple(sorted(self.tags.items())))
        return hash((self.element_type, self.osm_id, self.version_number, self.timestamp, tags_hash))

    def __str__(self) -> str:
        parts: list[str] = [f"{self.element_type.value}/{self.osm_id}@{self.version_number}"]
        if self.timestamp is not None:
            parts.append(f";{self.timestamp.strftime('%Y-%m-%dT%H:%M:%SZ')}")
        if self.tags:
            tag_parts = []
            for k, v in self.tags.items():
                encoded_k = urllib.parse.quote(k, safe="")
                if v is not None:
                    tag_parts.append(f"{encoded_k}={urllib.parse.quote(v, safe='')}")
                else:
                    tag_parts.append(encoded_k)
            parts.append(f"?{'&'.join(tag_parts)}")
        return "".join(parts)
