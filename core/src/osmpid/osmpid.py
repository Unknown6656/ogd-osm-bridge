from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Sequence
from urllib.parse import unquote

ElementType = Literal["node", "way", "relation"]
_VALID_TYPES: tuple[ElementType, ...] = ("node", "way", "relation")


@dataclass(frozen=True)
class Tag:
    key: str
    value: str | None = None


class OSMPID:
    """An OSM Persistent ID, parsed from its string form (SPECS §3.1).

    Grammar:
        type "/" id "@" version [";" ISO_DATE_TIME] ["?" tag_list]
    """

    type: ElementType
    id: int
    version: int
    latest_child_timestamp: datetime | None
    tags: list[Tag]

    def __init__(self, value: str) -> None:
        head, _, tag_part = value.partition("?")
        ref, _, ts_part = head.partition(";")

        try:
            type_part, rest = ref.split("/", 1)
            osm_id_str, version_str = rest.split("@", 1)
            osm_id = int(osm_id_str)
            version = int(version_str)
        except ValueError as e:
            raise ValueError(f"Malformed OSMPID: {value!r}") from e

        if type_part not in _VALID_TYPES:
            raise ValueError(f"Invalid element type: {type_part!r}")

        if ts_part:
            # ISO 8601 UTC; spec uses trailing 'Z' which fromisoformat doesn't accept pre-3.11.
            ts: datetime | None = datetime.fromisoformat(ts_part.replace("Z", "+00:00"))
        else:
            ts = None

        tags: list[Tag] = []
        if tag_part:
            for raw in tag_part.split("&"):
                if not raw:
                    continue
                k, eq, v = raw.partition("=")
                tags.append(Tag(unquote(k), unquote(v) if eq else None))

        self.type = type_part  # type: ignore[assignment]
        self.id = osm_id
        self.version = version
        self.latest_child_timestamp = ts
        self.tags = tags

    @classmethod
    def from_components(
        cls,
        type: ElementType,
        id: int,
        version: int,
        latest_child_timestamp: datetime | None = None,
        tags: Sequence[Tag] | None = None,
    ) -> "OSMPID":
        """Build an OSMPID directly from its components, bypassing string parsing."""
        obj = cls.__new__(cls)
        obj.type = type
        obj.id = id
        obj.version = version
        obj.latest_child_timestamp = latest_child_timestamp
        obj.tags = list(tags) if tags else []
        return obj
