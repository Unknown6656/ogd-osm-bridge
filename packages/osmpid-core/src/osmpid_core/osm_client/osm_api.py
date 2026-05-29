"""``api.openstreetmap.org`` (OSM API 0.6) backed :class:`OsmClient`.

Fallback for when authoritative-canon data is needed. Ways and relations are
fetched in one call via ``/full``; nodes use the typed single-element URL
because OSM API has no ``/full`` for nodes.
"""

from __future__ import annotations

import time
from typing import Any

import httpx

from osmpid_core.model import ElementType
from osmpid_core.osm_client._payload import (
    element_from_overpass,
    split_root_and_children,
)
from osmpid_core.osm_client.base import OsmElement

DEFAULT_ENDPOINT = "https://api.openstreetmap.org/api/0.6/"
DEFAULT_USER_AGENT = "osmpid/0.1.0 (+https://github.com/ogd-osm-bridge/ogd-osm-bridge)"
DEFAULT_TIMEOUT = 30.0

RETRY_STATUSES: frozenset[int] = frozenset({429, 504})
MAX_ATTEMPTS = 3
BASE_BACKOFF = 0.5


class OsmApiClient:
    """Synchronous OSM API 0.6 client."""

    def __init__(
        self,
        endpoint: str = DEFAULT_ENDPOINT,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
        *,
        client: httpx.Client | None = None,
        sleep: object = time.sleep,
    ) -> None:
        self.endpoint = endpoint if endpoint.endswith("/") else endpoint + "/"
        self.user_agent = user_agent
        self.timeout = timeout
        self._owned_client = client is None
        self._client: httpx.Client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent},
        )
        self._sleep = sleep

    def close(self) -> None:
        if self._owned_client:
            self._client.close()

    def __enter__(self) -> OsmApiClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        if element_type is ElementType.NODE:
            url = f"{self.endpoint}{element_type.value}/{element_id}.json"
        else:
            url = f"{self.endpoint}{element_type.value}/{element_id}/full.json"

        try:
            payload = self._get(url)
        except httpx.HTTPStatusError as exc:
            # 410 (hard-deleted) is treated as Unknown; surfacing it as Deleted
            # would require the /history endpoint, which is out of scope.
            if exc.response.status_code in (404, 410):
                return None, []
            raise

        raw_elements = payload.get("elements", []) or []
        if not raw_elements:
            return None, []

        if element_type is ElementType.NODE:
            return element_from_overpass(raw_elements[0]), []

        return split_root_and_children(raw_elements, (element_type, element_id))

    def _get(self, url: str) -> dict[str, Any]:
        last_response: httpx.Response | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = self._client.get(
                url,
                headers={"User-Agent": self.user_agent},
            )
            last_response = response
            if response.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                self._sleep(BASE_BACKOFF * (2 ** (attempt - 1)))  # type: ignore[operator]
                continue
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError(f"OSM API response was not a JSON object: {type(data).__name__}")
            return data
        assert last_response is not None
        last_response.raise_for_status()
        raise RuntimeError("unreachable")  # pragma: no cover
