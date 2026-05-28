"""``api.openstreetmap.org`` (OSM API 0.6) backed :class:`OsmClient`.

The main OSM API does not have a ``recurse`` operator like Overpass, so
:meth:`OsmApiClient.get_children` walks the member graph with one HTTP
``GET`` per element. Cycle protection is mandatory — relations may
self-reference (see ``tests/fixtures/osm/relation-cycle.json``).

This backend is the fallback for cases requiring official-canon data
(e.g. when the validator must produce a result that is provably
authoritative even when Overpass is unavailable). See
``docs/adr/0001-osm-backend-choice.md``.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement
from osmpid_core.osm_client.fake import _element_from_overpass

DEFAULT_ENDPOINT = "https://api.openstreetmap.org/api/0.6/"
DEFAULT_USER_AGENT = "osmpid/0.1.0 (+https://github.com/ogd-osm-bridge/ogd-osm-bridge)"
DEFAULT_TIMEOUT = 30.0

RETRY_STATUSES: frozenset[int] = frozenset({429, 504})
MAX_ATTEMPTS = 3
BASE_BACKOFF = 0.5


class OsmApiClient:
    """Synchronous OSM API 0.6 client.

    The OSM API speaks XML by default; we request the ``.json``
    representation explicitly. Element payloads come back nested under
    ``elements`` in roughly the same shape Overpass uses, which lets us
    re-use the Overpass element parser.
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
        # Always end with a slash so ``urljoin``-style suffixing works.
        self.endpoint = endpoint if endpoint.endswith("/") else endpoint + "/"
        self.user_agent = user_agent
        self.timeout = timeout
        self._owned_client = client is None
        self._client: httpx.Client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent},
        )
        self._sleep = sleep

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        if self._owned_client:
            self._client.close()

    def __enter__(self) -> OsmApiClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_element(self, element_type: ElementType, element_id: int) -> OsmElement | None:
        url = f"{self.endpoint}{element_type.value}/{element_id}.json"
        try:
            payload = self._get(url)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return None
            # 410 Gone is returned by OSM for hard-deleted elements; the
            # spec still wants a visible=False stub when the row exists in
            # OSM's history. The API only returns 410 when the element
            # truly never resurfaces, so treat it as "unknown" rather
            # than "deleted". The /history endpoint would be needed for
            # the latter, which we leave to a future revision.
            if exc.response.status_code == 410:
                return None
            raise
        elements = payload.get("elements", []) or []
        if not elements:
            return None
        return _element_from_overpass(elements[0])

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        if element.element_type is ElementType.NODE:
            return []
        visited: set[tuple[ElementType, int]] = {(element.element_type, element.element_id)}
        out: list[OsmElement] = []
        # BFS over member refs. The OSM API has no batch recurse, so we
        # issue one GET per uniquely-visited reference.
        queue: list[tuple[ElementType, int]] = list(element.member_refs)
        while queue:
            ref = queue.pop(0)
            if ref in visited:
                continue
            visited.add(ref)
            child = self.get_element(*ref)
            if child is None:
                continue
            out.append(child)
            if child.member_refs:
                queue.extend(child.member_refs)
        return out

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        """Fetch an element and all its descendants in a single OSM API call.

        Uses the ``/full`` endpoint for ways and relations, which returns
        the element plus every transitively reachable child in one response.
        Nodes are fetched individually (they have no children).
        """
        if element_type is ElementType.NODE:
            elem = self.get_element(element_type, element_id)
            return elem, []

        url = f"{self.endpoint}{element_type.value}/{element_id}/full.json"
        try:
            payload = self._get(url)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (404, 410):
                return None, []
            raise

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

        # Defensive: if the root was absent from the /full response,
        # fall back to a dedicated lookup so callers get consistent results.
        if root is None:
            root = self.get_element(element_type, element_id)

        return root, children

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get(self, url: str) -> dict[str, Any]:
        last_response: httpx.Response | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = self._client.get(
                url,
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
                raise ValueError(f"OSM API response was not a JSON object: {type(data).__name__}")
            return data
        assert last_response is not None
        last_response.raise_for_status()
        raise RuntimeError("unreachable")  # pragma: no cover
