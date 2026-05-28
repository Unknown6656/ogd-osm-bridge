"""osmpid-core — Core library for OSM Persistent IDs (OSMPID).

Public API surface:

* :class:`ElementType` — closed enum of OSM element types.
* :class:`Tag` — a single OSM tag (decoded key + optional value).
* :class:`PersistentId` — the structured OSMPID.
* :class:`ValidationStatus` — closed enum of validate() outcomes.
* :class:`ChangedReason` — flag bundle explaining a ``changed`` result.
* :class:`ValidationResult` — full validate() return type.
* :class:`MalformedOsmpidError` — raised by :func:`parse` on grammar violations.
* :func:`parse` — string → :class:`PersistentId`.
* :func:`serialize` — :class:`PersistentId` → string (round-trips).
* :func:`validate` — compare a stored PID against current OSM state.
* :func:`generate` — build a PID from current OSM state.
* :func:`is_version_changed`, :func:`is_child_changed`, :func:`tags_match`,
  :func:`latest_child_timestamp` — pure compare helpers.
* :class:`OsmClient` — Protocol for OSM data-query backends.
* :class:`OsmElement` — immutable snapshot of an OSM element as fetched
  by an :class:`OsmClient`.
* :class:`FakeOsmClient` — in-memory backend for tests.
* :class:`OverpassClient` — Overpass-API backend (primary).
* :class:`OsmApiClient` — ``api.openstreetmap.org`` backend (fallback).

The parser/model layer pulls in no third-party dependencies at runtime,
so it remains safe to import from constrained environments. The
``osm_client`` subpackage depends on ``httpx`` for the live backends, but
the :class:`FakeOsmClient` itself only touches the standard library.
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
from osmpid_core.osm_client.osm_api import OsmApiClient
from osmpid_core.osm_client.overpass import OverpassClient
from osmpid_core.parser import MalformedOsmpidError, parse, serialize
from osmpid_core.validator import validate

__version__ = "0.1.0"
__all__ = [
    "ChangedReason",
    "ElementType",
    "FakeOsmClient",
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
