"""DataService implementation backed by the live OSM API 0.6."""

from datetime import datetime
from typing import Any

import httpx

from .data_service import Element, DataServiceHistory
from .osmpid import ElementType, Tag

OSM_API_BASE = "https://api.openstreetmap.org"


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _to_element(
    data: dict[str, Any], latest_child_timestamp: datetime | None
) -> Element:
    return Element(
        type=data["type"],
        id=data["id"],
        version=data["version"],
        latest_child_timestamp=latest_child_timestamp,
        visible=data.get("visible", True),
        tags=[Tag(k, v) for k, v in data.get("tags", {}).items()],
    )


class OsmFetchService(DataServiceHistory):
    """Fetches OSM elements from the public OSM API 0.6.

    Conforms structurally to ``DataServiceHistory`` (and to ``DataService``,
    since ``version`` is optional). The returned :class:`Element` carries a
    ``latest_child_timestamp`` computed by walking the *current* descendant
    tree — even when a historic version was requested, since the field
    tracks data freshness rather than historic descendant state.
    """

    def __init__(
        self,
        base_url: str = OSM_API_BASE,
        client: httpx.Client | None = None,
        user_agent: str = "osm-bridge-osmpid/0.1",
        timeout: float = 30.0,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent},
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "OsmFetchService":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def get_element(
        self, type: ElementType, id: int, version: int | None = None
    ) -> Element | None:
        if version is None:
            url = f"{self._base}/api/0.6/{type}/{id}.json"
        else:
            url = f"{self._base}/api/0.6/{type}/{id}/{version}.json"

        r = self._client.get(url)
        if r.status_code == 404:
            return None
        if r.status_code == 410 and version is None:
            return self._fetch_deleted(type, id)
        r.raise_for_status()
        element_data = r.json()["elements"][0]
        return _to_element(element_data, self._latest_child_timestamp(type, id))

    def _latest_child_timestamp(
        self, type: ElementType, id: int
    ) -> datetime | None:
        if type == "node":
            return None
        if type == "way":
            data = self._fetch_full("way", id)
            if data is None:
                return None
            timestamps = [
                _parse_ts(el["timestamp"])
                for el in data["elements"]
                if (el["type"], el["id"]) != ("way", id)
            ]
            return max(timestamps) if timestamps else None
        return self._latest_relation_descendant_ts(id)

    def _fetch_full(
        self, type: ElementType, id: int
    ) -> dict[str, Any] | None:
        url = f"{self._base}/api/0.6/{type}/{id}/full.json"
        r = self._client.get(url)
        # A currently-deleted element has no walkable child tree.
        if r.status_code in (404, 410):
            return None
        r.raise_for_status()
        return r.json()

    def _fetch_deleted(self, type: ElementType, id: int) -> Element | None:
        url = f"{self._base}/api/0.6/{type}/{id}/history.json"
        r = self._client.get(url)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        elements = r.json().get("elements", [])
        if not elements:
            return None
        # No descendant walk for a deleted element.
        return _to_element(elements[-1], None)

    def _latest_relation_descendant_ts(self, root_id: int) -> datetime | None:
        # /relation/{id}/full inlines member nodes and ways (and the ways'
        # nodes) but NOT member relations — those must be fetched separately.
        # BFS over the relation tree with a visited set to break cycles.
        visited: set[int] = set()
        latest: datetime | None = None
        stack: list[int] = [root_id]

        while stack:
            rel_id = stack.pop()
            if rel_id in visited:
                continue
            visited.add(rel_id)

            data = self._fetch_full("relation", rel_id)
            if data is None:
                continue

            for el in data["elements"]:
                t, i = el["type"], el["id"]
                if t == "relation":
                    if i != root_id:
                        ts = _parse_ts(el["timestamp"])
                        if latest is None or ts > latest:
                            latest = ts
                    if i == rel_id:
                        for m in el.get("members", []):
                            if m["type"] == "relation" and m["ref"] not in visited:
                                stack.append(m["ref"])
                else:
                    ts = _parse_ts(el["timestamp"])
                    if latest is None or ts > latest:
                        latest = ts

        return latest
