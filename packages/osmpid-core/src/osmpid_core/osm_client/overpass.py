"""Overpass-API backed :class:`OsmClient`.

Uses Overpass's ``>`` / ``>>`` recurse directives so an element plus its full
descendant tree fits into a single HTTP call. Retries 429 and 504 with
exponential backoff (up to 3 attempts).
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

DEFAULT_ENDPOINT = "https://overpass-api.de/api/interpreter"

__all__ = [
    "BASE_BACKOFF",
    "DEFAULT_ENDPOINT",
    "DEFAULT_TIMEOUT",
    "DEFAULT_USER_AGENT",
    "MAX_ATTEMPTS",
    "RETRY_STATUSES",
    "OverpassClient",
]


def _query(element_type: ElementType, element_id: int, *, recurse: bool) -> str:
    if not recurse or element_type is ElementType.NODE:
        return f"[out:json];{element_type.value}({element_id});out meta;"
    # ``>>`` recurses fully through relation members; ``>`` is enough for ways.
    op = ">>" if element_type is ElementType.RELATION else ">"
    return f"[out:json];{element_type.value}({element_id});{op};out meta;"


class OverpassClient(_HttpOsmClientBase):
    """Overpass-backed :class:`OsmClient` implementation."""

    _service_name = "Overpass"

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
        *,
        client: httpx.Client | None = None,
        sleep: object = time.sleep,
    ) -> None:
        super().__init__(endpoint, user_agent, timeout, client=client, sleep=sleep)

    def _post(self, query: str) -> dict[str, Any]:
        return self._request("POST", self.endpoint, data={"data": query})

    def get_element(self, element_type: ElementType, element_id: int) -> OsmElement | None:
        payload = self._post(_query(element_type, element_id, recurse=False))
        elements = payload.get("elements", []) or []
        if not elements:
            return None
        return element_from_overpass(elements[0])

    def get_children(self, element: OsmElement) -> list[OsmElement]:
        if element.element_type is ElementType.NODE:
            return []
        payload = self._post(_query(element.element_type, element.element_id, recurse=True))
        raw_elements = payload.get("elements", []) or []
        _, children = split_root_and_children(
            raw_elements, (element.element_type, element.element_id)
        )
        return children

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        payload = self._post(_query(element_type, element_id, recurse=True))
        raw_elements = payload.get("elements", []) or []
        if not raw_elements:
            return None, []

        root, children = split_root_and_children(raw_elements, (element_type, element_id))
        if root is None:
            # Overpass omitted the root (e.g. stripped by a proxy) — fetch it.
            root = self.get_element(element_type, element_id)
        return root, children
