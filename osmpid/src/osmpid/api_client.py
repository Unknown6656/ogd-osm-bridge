"""OSM API client for fetching element data."""

import datetime
import time
import threading
import xml.etree.ElementTree as ET

import requests

from .exceptions import APIError, DeletedError, NotFoundError, RateLimitError
from .models import OSMElementData, OSMElementType


class _RateLimiter:
    """Simple token bucket rate limiter."""

    def __init__(self, rate_per_second: float):
        self._interval = 1.0 / rate_per_second
        self._last_request = 0.0
        self._lock = threading.Lock()

    def acquire(self):
        with self._lock:
            elapsed = time.monotonic() - self._last_request
            if elapsed < self._interval:
                time.sleep(self._interval - elapsed)
            self._last_request = time.monotonic()


class OSMAPIClient:
    """Sync client for the OSM API 0.6."""

    BASE_URL = "https://www.openstreetmap.org/api/0.6"

    def __init__(
        self,
        session: requests.Session | None = None,
        user_agent: str = "osmpid/0.1.0",
        max_retries: int = 3,
        retry_delay: float = 1.0,
        rate_per_second: float = 1.0,
    ):
        self._session = session or requests.Session()
        self._session.headers.update({"User-Agent": user_agent})
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._rate_limiter = _RateLimiter(rate_per_second)

    def close(self):
        """Close the underlying requests session."""
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def fetch_element(self, element_type: OSMElementType, element_id: int) -> OSMElementData:
        """Fetch a single OSM element by type and ID.

        Args:
            element_type: node, way, or relation.
            element_id: The numeric OSM element ID.

        Returns:
            OSMElementData with parsed element attributes.

        Raises:
            NotFoundError: If the element does not exist (HTTP 404).
            DeletedError: If the element exists but is deleted (visible=false).
            APIError: On other HTTP errors.
        """
        url = f"{self.BASE_URL}/{element_type.value}/{element_id}.xml"
        response = self._request(url)
        root = ET.fromstring(response.content)

        if root.tag == "not_found":
            hint = root.get("text", "")
            if "There is no" in hint:
                raise NotFoundError(f"Element {element_type.value}/{element_id} not found: {hint}")
            # "There is no node with this ID" vs "The queried-object has been deleted"
            if "deleted" in hint.lower():
                raise DeletedError(f"Element {element_type.value}/{element_id} is deleted")
            raise NotFoundError(f"Element {element_type.value}/{element_id} not found: {hint}")

        if root.tag == "generator":
            # API returned empty/generator-only response
            raise NotFoundError(f"Element {element_type.value}/{element_id} not found")

        element = root if root.tag in ("node", "way", "relation") else root.find(
            element_type.value
        )
        if element is None:
            raise NotFoundError(f"Cannot find {element_type.value} element in response")

        return self._parse_element(element, element_type, element_id)

    def fetch_full(self, element_type: OSMElementType, element_id: int) -> list[OSMElementData]:
        """Fetch an element with all its children via the /full endpoint.

        For nodes, this is the same as fetch_element (returned as a single-item list).
        For ways, returns [way, node1, node2, ...].
        For relations, returns [relation, way1, node1, relation2, ...].

        Args:
            element_type: node, way, or relation.
            element_id: The numeric OSM element ID.

        Returns:
            List of OSMElementData — the root element first, then all children.

        Raises:
            NotFoundError: If the element does not exist.
            DeletedError: If the element is deleted.
            APIError: On other HTTP errors.
        """
        if element_type == OSMElementType.NODE:
            return [self.fetch_element(element_type, element_id)]

        url = f"{self.BASE_URL}/{element_type.value}/{element_id}/full.xml"
        response = self._request(url)
        root = ET.fromstring(response.content)

        elements: list[OSMElementData] = []

        for elem in root:
            if elem.tag in ("node", "way", "relation"):
                etype = OSMElementType(elem.tag)
                eid = int(elem.get("id"))
                parsed = self._parse_element(elem, etype, eid)
                elements.append(parsed)

        return elements

    def _request(self, url: str, attempt: int = 0) -> requests.Response:
        """Make a rate-limited HTTP GET with retry logic."""
        self._rate_limiter.acquire()
        response = self._session.get(url, timeout=30)

        if response.status_code == 200:
            return response

        # Retryable status codes
        if response.status_code in (429, 500, 502, 503, 504) and attempt < self._max_retries:
            retry_after = float(response.headers.get("Retry-After", self._retry_delay * (2**attempt)))
            time.sleep(retry_after)
            if response.status_code == 429:
                raise RateLimitError(f"Rate limited by OSM API (attempt {attempt + 1}/{self._max_retries})")
            return self._request(url, attempt + 1)

        if response.status_code == 404:
            return response

        if response.status_code == 429:
            raise RateLimitError("Rate limited by OSM API, max retries exceeded")

        raise APIError(f"OSM API error {response.status_code}: {response.text[:200]}")

    @staticmethod
    def _parse_element(elem: ET.Element, element_type: OSMElementType, element_id: int) -> OSMElementData:
        """Parse an XML element into OSMElementData."""
        ts_str = elem.get("timestamp", "")
        timestamp = datetime.datetime.fromisoformat(ts_str.replace("Z", "+00:00")) if ts_str else datetime.datetime.now(datetime.timezone.utc)

        tags: dict[str, str] = {}
        for tag_elem in elem.findall("tag"):
            k = tag_elem.get("k", "")
            v = tag_elem.get("v", "")
            if k:
                tags[k] = v

        node_refs = None
        if element_type == OSMElementType.WAY:
            node_refs = [int(nd.get("ref")) for nd in elem.findall("nd")]

        members = None
        if element_type == OSMElementType.RELATION:
            members = []
            for member in elem.findall("member"):
                mtype = OSMElementType(member.get("type", "node"))
                mrole = member.get("role", "")
                mref = int(member.get("ref", "0"))
                members.append((mtype, mrole, mref))

        return OSMElementData(
            element_type=element_type,
            element_id=element_id,
            version=int(elem.get("version", 0)),
            timestamp=timestamp,
            visible=elem.get("visible", "true") == "true",
            tags=tags,
            node_refs=node_refs,
            members=members,
        )

