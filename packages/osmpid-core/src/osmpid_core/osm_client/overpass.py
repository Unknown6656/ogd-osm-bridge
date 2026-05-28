"""Overpass-API backed :class:`OsmClient`.

Overpass is the primary OSM read backend (see
``docs/adr/0001-osm-backend-choice.md``) because it exposes the
``recurse`` (``>``, ``>>``) directives which let us fetch an element and
every transitively reachable child in a single HTTP call.

Network transport: synchronous :class:`httpx.Client`. Async support is
deferred; the surrounding service layer is sync-first in v1.

Etiquette:

* a descriptive ``User-Agent`` is sent on every request — Overpass treats
  anonymous clients as abuse;
* HTTP ``429`` (rate limited) and ``504`` (gateway timeout) responses are
  retried with exponential backoff, up to three attempts total.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement
from osmpid_core.osm_client.fake import _element_from_overpass

DEFAULT_ENDPOINT = "https://overpass-api.de/api/interpreter"
DEFAULT_USER_AGENT = "osmpid/0.1.0 (+https://github.com/ogd-osm-bridge/ogd-osm-bridge)"
DEFAULT_TIMEOUT = 30.0

#: HTTP status codes that should trigger a retry with backoff.
RETRY_STATUSES: frozenset[int] = frozenset({429, 504})

#: Maximum retry attempts (including the first try).
MAX_ATTEMPTS = 3

#: Base backoff in seconds; multiplied by ``2 ** (attempt-1)`` per retry.
BASE_BACKOFF = 0.5


def _recurse_operator(element_type: ElementType) -> str:
    """Return the Overpass ``recurse`` operator for ``element_type``.

    * ``way`` → ``>`` (recurse down to member nodes).
    * ``relation`` → ``>>`` (recurse fully through member ways/relations).
    * ``node`` → ``>`` (no-op; nodes have no children, but the query is
      still well-formed).
    """
    if element_type is ElementType.RELATION:
        return ">>"
    return ">"


class OverpassClient:
    """Overpass-backed :class:`OsmClient` implementation.

    Constructed with a configurable endpoint, ``User-Agent`` string, and
    per-request timeout. A single :class:`httpx.Client` is created
    internally and reused for the lifetime of the instance. Call
    :meth:`close` (or use as a context manager) to release the underlying
    connection pool.
    """

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
        *,
        client: httpx.Client | None = None,
        sleep: object = time.sleep,
    ) -> None:
        self.endpoint = endpoint
        self.user_agent = user_agent
        self.timeout = timeout
        self._owned_client = client is None
        self._client: httpx.Client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent},
        )
        # Allow tests to inject a no-op sleeper so backoff doesn't waste
        # wall-clock time. The signature mirrors :func:`time.sleep`.
        self._sleep = sleep

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client if we own it."""
        if self._owned_client:
            self._client.close()

    def __enter__(self) -> OverpassClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_element(self, element_type: ElementType, element_id: int) -> OsmElement | None:
        query = f"[out:json];{element_type.value}({element_id});out meta;"
        payload = self._post(query)
        elements = payload.get("elements", []) or []
        if not elements:
            return None
        return _element_from_overpass(elements[0])

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        if element.element_type is ElementType.NODE:
            return []
        recurse = _recurse_operator(element.element_type)
        query = f"[out:json];{element.element_type.value}({element.element_id});{recurse};out meta;"
        payload = self._post(query)
        raw_elements = payload.get("elements", []) or []
        # Cycle protection: track visited (type, id) pairs even though
        # Overpass de-duplicates per response — defensive in case a future
        # backend (or a malformed proxy) echoes the same element twice.
        visited: set[tuple[ElementType, int]] = {(element.element_type, element.element_id)}
        out: list[OsmElement] = []
        for raw in raw_elements:
            child = _element_from_overpass(raw)
            key = (child.element_type, child.element_id)
            if key in visited:
                continue
            visited.add(key)
            out.append(child)
        return out

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        """Fetch an element and all its descendants in a single Overpass call.

        Returns ``(None, [])`` when the element does not exist.
        Nodes are returned with an empty child list (no network round-trip
        for the recurse step).
        """
        if element_type is ElementType.NODE:
            query = f"[out:json];{element_type.value}({element_id});out meta;"
        else:
            recurse = _recurse_operator(element_type)
            query = f"[out:json];{element_type.value}({element_id});{recurse};out meta;"
        payload = self._post(query)
        raw_elements = payload.get("elements", []) or []
        if not raw_elements:
            return None, []

        root_key = (element_type, element_id)
        root: OsmElement | None = None
        visited: set[tuple[ElementType, int]] = {root_key}
        children: list[OsmElement] = []

        for raw in raw_elements:
            elem = _element_from_overpass(raw)
            key = (elem.element_type, elem.element_id)
            if key == root_key:
                root = elem
                continue
            if key in visited:
                continue
            visited.add(key)
            children.append(elem)

        # If Overpass somehow omitted the root (e.g. proxy stripped it),
        # fall back to a dedicated get_element call so callers always
        # receive a consistent result.
        if root is None:
            root = self.get_element(element_type, element_id)

        return root, children

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _post(self, query: str) -> dict[str, Any]:
        """POST ``query`` to Overpass with retry/backoff. Returns parsed JSON."""
        last_response: httpx.Response | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = self._client.post(
                self.endpoint,
                data={"data": query},
                headers={"User-Agent": self.user_agent},
            )
            last_response = response
            if response.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                backoff = BASE_BACKOFF * (2 ** (attempt - 1))
                self._sleep(backoff)  # type: ignore[operator]
                continue
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError(f"Overpass response was not a JSON object: {type(data).__name__}")
            return data
        # All retries exhausted on a retryable status.
        assert last_response is not None
        last_response.raise_for_status()
        # ``raise_for_status`` raises for non-2xx; if we got here on a 2xx
        # status we already returned above. This branch is unreachable.
        raise RuntimeError("unreachable")  # pragma: no cover
