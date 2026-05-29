"""Core library for OSM Persistent IDs (OSMPID).

Parses, serializes, validates, and generates OSMPID strings against live
OSM state via a pluggable :class:`OsmClient` backend.
"""

from osmpid_core.compare import (
    is_child_changed,
    is_version_changed,
    latest_child_timestamp,
    tags_match,
)
from osmpid_core.generator import generate
from osmpid_core.model import (
    ChangedReason,
    ElementType,
    PersistentId,
    Tag,
    ValidationResult,
    ValidationStatus,
)
from osmpid_core.osm_client.base import OsmClient, OsmElement
from osmpid_core.osm_client.fake import FakeOsmClient
from osmpid_core.osm_client.geoparquet import GeoParquetClient
from osmpid_core.osm_client.osm_api import OsmApiClient
from osmpid_core.osm_client.overpass import OverpassClient
from osmpid_core.parser import MalformedOsmpidError, parse, serialize
from osmpid_core.validator import validate

__version__ = "0.1.0"
__all__ = [
    "ChangedReason",
    "ElementType",
    "FakeOsmClient",
    "GeoParquetClient",
    "MalformedOsmpidError",
    "OsmApiClient",
    "OsmClient",
    "OsmElement",
    "OverpassClient",
    "PersistentId",
    "Tag",
    "ValidationResult",
    "ValidationStatus",
    "__version__",
    "generate",
    "is_child_changed",
    "is_version_changed",
    "latest_child_timestamp",
    "parse",
    "serialize",
    "tags_match",
    "validate",
]


