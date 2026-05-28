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
from osmpid_core.osm_client.base import OsmElement
from osmpid_core.osm_client.fake import _element_from_overpass

DEFAULT_ENDPOINT = "https://overpass-api.de/api/interpreter"
DEFAULT_USER_AGENT = "osmpid/0.1.0 (+https://github.com/ogd-osm-bridge/ogd-osm-bridge)"
DEFAULT_TIMEOUT = 30.0

RETRY_STATUSES: frozenset[int] = frozenset({429, 504})
MAX_ATTEMPTS = 3
BASE_BACKOFF = 0.5


def _recurse_operator(element_type: ElementType) -> str:
    # ``>>`` recurses fully through relation members; ``>`` is enough for ways.
    return ">>" if element_type is ElementType.RELATION else ">"


class OverpassClient:
    """Overpass-backed :class:`OsmClient` implementation."""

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
        # Injectable so tests don't burn wall-clock time on backoff.
        self._sleep = sleep

    def close(self) -> None:
        if self._owned_client:
            self._client.close()

    def __enter__(self) -> OverpassClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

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

        if root is None:
            # Overpass omitted the root (e.g. stripped by a proxy) — fetch it.
            root = self.get_element(element_type, element_id)

        return root, children

    def _post(self, query: str) -> dict[str, Any]:
        """POST ``query`` to Overpass with retry/backoff."""
        last_response: httpx.Response | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = self._client.post(
                self.endpoint,
                data={"data": query},
                headers={"User-Agent": self.user_agent},
            )
            last_response = response
            if response.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                self._sleep(BASE_BACKOFF * (2 ** (attempt - 1)))  # type: ignore[operator]
                continue
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError(f"Overpass response was not a JSON object: {type(data).__name__}")
            return data
        assert last_response is not None
        last_response.raise_for_status()
        raise RuntimeError("unreachable")  # pragma: no cover
