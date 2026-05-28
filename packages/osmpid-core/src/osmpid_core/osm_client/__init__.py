"""OSM data-query backends.

This subpackage hosts the :class:`OsmClient` Protocol plus the three
concrete implementations the rest of the system depends on:

* :class:`OverpassClient` — primary, batches recursive child lookups in a
  single HTTP request;
* :class:`OsmApiClient` — fallback against ``api.openstreetmap.org``;
* :class:`FakeOsmClient` — in-memory, dependency-free, used by every test
  suite.

See ``docs/adr/0001-osm-backend-choice.md`` for the backend choice
rationale.
"""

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
