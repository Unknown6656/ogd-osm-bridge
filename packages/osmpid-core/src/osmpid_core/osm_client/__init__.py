"""OSM data-query backends."""

from osmpid_core.osm_client.base import OsmClient, OsmElement
from osmpid_core.osm_client.fake import FakeOsmClient
from osmpid_core.osm_client.osm_api import OsmApiClient
from osmpid_core.osm_client.overpass import OverpassClient

__all__ = [
    "FakeOsmClient",
    "OsmApiClient",
    "OsmClient",
    "OsmElement",
    "OverpassClient",
]
