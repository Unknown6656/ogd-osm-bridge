"""``api.openstreetmap.org`` (OSM API 0.6) backed :class:`OsmClient`.

Fallback for when authoritative-canon data is needed. OSM API has no
``recurse`` operator, so :meth:`get_children` walks the member graph one
GET at a time; :meth:`get_element_and_children` uses ``/full`` to fetch a
way or relation plus all descendants in one call.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from osmpid_core.model import ElementType
from osmpid_core.osm_client._http import (
    BASE_BACKOFF,
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    MAX_ATTEMPTS,
    RETRY_STATUSES,
    _HttpOsmClientBase,
)
from osmpid_core.osm_client._payload import (
    element_from_overpass,
    split_root_and_children,
)
from osmpid_core.osm_client.base import OsmElement

DEFAULT_ENDPOINT = "https://api.openstreetmap.org/api/0.6/"

# 410 (hard-deleted) is treated as Unknown; the /history endpoint would be
# required to surface it as Deleted, which is out of scope for v1.
_NOT_FOUND_STATUSES: frozenset[int] = frozenset({404, 410})

__all__ = [
    "BASE_BACKOFF",
    "DEFAULT_ENDPOINT",
    "DEFAULT_TIMEOUT",
    "DEFAULT_USER_AGENT",
    "MAX_ATTEMPTS",
    "RETRY_STATUSES",
    "OsmApiClient",
]


class OsmApiClient(_HttpOsmClientBase):
    """Synchronous OSM API 0.6 client."""

    _service_name = "OSM API"

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
        *,
        client: httpx.Client | None = None,
        sleep: object = time.sleep,
    ) -> None:
        if not endpoint.endswith("/"):
            endpoint = endpoint + "/"
        super().__init__(endpoint, user_agent, timeout, client=client, sleep=sleep)

    def _get(self, url: str) -> dict[str, Any] | None:
        """GET ``url``; return ``None`` on 404/410 instead of raising."""
        try:
            return self._request("GET", url)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in _NOT_FOUND_STATUSES:
                return None
            raise

    def get_element(self, element_type: ElementType, element_id: int) -> OsmElement | None:
        payload = self._get(f"{self.endpoint}{element_type.value}/{element_id}.json")
        if payload is None:
            return None
        elements = payload.get("elements", []) or []
        if not elements:
            return None
        return element_from_overpass(elements[0])

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        if element.element_type is ElementType.NODE:
            return []
        visited: set[tuple[ElementType, int]] = {(element.element_type, element.element_id)}
        out: list[OsmElement] = []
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
        if element_type is ElementType.NODE:
            return self.get_element(element_type, element_id), []

        payload = self._get(f"{self.endpoint}{element_type.value}/{element_id}/full.json")
        if payload is None:
            return None, []
        raw_elements = payload.get("elements", []) or []
        if not raw_elements:
            return None, []

        root, children = split_root_and_children(raw_elements, (element_type, element_id))
        if root is None:
            root = self.get_element(element_type, element_id)
        return root, children
