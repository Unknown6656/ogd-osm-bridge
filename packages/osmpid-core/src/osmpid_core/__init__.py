"""osmpid-core — Core library for OSM Persistent IDs (OSMPID).

Public API surface:

* :class:`ElementType` — closed enum of OSM element types.
* :class:`Tag` — a single OSM tag (decoded key + optional value).
* :class:`PersistentId` — the structured OSMPID.
* :class:`MalformedOsmpidError` — raised by :func:`parse` on grammar violations.
* :func:`parse` — string → :class:`PersistentId`.
* :func:`serialize` — :class:`PersistentId` → string (round-trips).

The package contains no I/O and pulls in no third-party dependencies at
runtime. It is safe to import from constrained environments.
"""

from osmpid_core.model import ElementType, PersistentId, Tag
from osmpid_core.parser import MalformedOsmpidError, parse, serialize

__version__ = "0.1.0"
__all__ = [
    "ElementType",
    "MalformedOsmpidError",
    "PersistentId",
    "Tag",
    "__version__",
    "parse",
    "serialize",
]
