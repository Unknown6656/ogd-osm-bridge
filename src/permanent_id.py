import datetime
import urllib.parse
import enum
import re


# OSM_permanent_ID := ELEMENT_TYPE "/" <osm-id> "@" <version-number> [";" ISO_DATE_TIME] ["?" TAG_LIST]
#
# ELEMENT_TYPE := "node" | "way" | "relation"
#
# ISO_DATE_TIME := <year> "-" <month> "-" <day> "T" <hour> ":" <minute> ":" <second> "Z"
#
# TAG_LIST := TAG_LIST "&" TAG
#           | TAG
#
# TAG := <tag-key> ["=" <tag-value>]



class OSMElementType(str, enum.Enum):
    '''Enumeration for OSM element types.'''
    NODE = "node"
    WAY = "way"
    RELATION = "relation"

class OSMPermanentID:
    '''Class representing a permanent identifier for OSM elements.'''

    def __init__(
            self: 'OSMPermanentID',
            type: OSMElementType,
            id: int,
            version: int,
            lastest_child_timestamp: datetime.datetime | None = None,
            tags: dict[str, str | None] = {}
    ) -> None:
        self.type: OSMElementType = type
        self.id: int = id
        self.version: int = version
        self.latest_child_timestamp: datetime.datetime | None = lastest_child_timestamp
        self.tags: dict[str, str | None] = tags or {}

    def __str__(self: 'OSMPermanentID') -> str:
        tag_str: str = '&'.join(urllib.parse.quote(k) + (f"={urllib.parse.quote(v)}" if v is not None else "") for k, v in self.tags.items())
        date_str: str = self.latest_child_timestamp.strftime("%Y-%m-%dT%H:%M:%SZ") if self.latest_child_timestamp else ""

        if date_str:
            date_str = ';' + date_str

        if tag_str:
            tag_str = '?' + tag_str

        return f"{self.type.value}/{self.id}@{self.version}{date_str}{tag_str}"

    def __repr__(self: 'OSMPermanentID') -> str: return self.__str__()

    @staticmethod
    def parse(permanent_id_str: str) -> 'OSMPermanentID | None':
        '''Parses a permanent ID string and returns an OSMPermanentID object if valid, otherwise returns None.'''
        match: re.Match[str] | None = re.fullmatch(r"(?P<type>node|way|relation)/(?P<osmid>\d+)@(?P<version>\d+)(;(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z))?(\?(?P<tags>.*))?", permanent_id_str, re.I)

        if not match:
            return None

        type_str: str = match.group('type')
        osm_id_str: str = match.group('osmid')
        version_str: str = match.group('version')

        timestamp: datetime.datetime | None = None
        tags: dict[str, str | None] = {}

        if timestamp_str := match.group('timestamp'):
            timestamp = datetime.datetime.strptime(timestamp_str, "%Y-%m-%dT%H:%M:%SZ")

        if tags_str := match.group('tags'):
            for tag in tags_str.split('&'):
                if '=' in tag:
                    k, v = tag.split('=', 1)
                    tags[urllib.parse.unquote(k)] = urllib.parse.unquote(v)
                else:
                    tags[urllib.parse.unquote(tag)] = None

        return OSMPermanentID(
            type=OSMElementType(type_str),
            id=int(osm_id_str),
            version=int(version_str),
            lastest_child_timestamp=timestamp,
            tags=tags
        )

