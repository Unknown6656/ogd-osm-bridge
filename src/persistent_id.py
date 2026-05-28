import datetime
import urllib.parse
import enum
import re


# OSM_PERSISTENT_ID := ELEMENT_TYPE "/" <osm-id> "@" <version-number> [";" ISO_DATE_TIME] ["?" TAG_LIST]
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

class OSMPersistentID:
    '''Class representing a persistent identifier for OSM elements.'''

    def __init__(
            self: 'OSMPersistentID',
            element_type: OSMElementType,
            osm_id: int,
            version_number: int,
            timestamp: datetime.datetime | None = None,
            tags: dict[str, str | None] = {}
    ) -> None:
        self.element_type: OSMElementType = element_type
        self.osm_id: int = osm_id
        self.version_number: int = version_number
        self.timestamp: datetime.datetime | None = timestamp
        self.tags: dict[str, str | None] = tags or {}

    def __str__(self: 'OSMPersistentID') -> str:
        tag_str: str = '&'.join(urllib.parse.quote(k) + (f"={urllib.parse.quote(v)}" if v is not None else "") for k, v in self.tags.items())
        date_str: str = self.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ") if self.timestamp else ""

        if date_str:
            date_str = ';' + date_str

        if tag_str:
            tag_str = '?' + tag_str

        return f"{self.element_type.value}/{self.osm_id}@{self.version_number}{date_str}{tag_str}"

    def __repr__(self: 'OSMPersistentID') -> str: return self.__str__()

    @staticmethod
    def parse(persistent_id_str: str) -> 'OSMPersistentID | None':
        '''Parses a persistent ID string and returns an OSMPersistentID object if valid, otherwise returns None.'''
        match: re.Match[str] | None = re.fullmatch(r"(?P<type>node|way|relation)/(?P<osmid>\d+)@(?P<version>\d+)(;(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z))?(\?(?P<tags>.*))?", persistent_id_str, re.I)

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

        return OSMPersistentID(
            element_type=OSMElementType(type_str),
            osm_id=int(osm_id_str),
            version_number=int(version_str),
            timestamp=timestamp,
            tags=tags
        )


ospid: OSMPersistentID | None = OSMPersistentID.parse("node/2641352539@7?amenity=bar&building&name=key%61value")
print(ospid)
