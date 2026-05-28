"""Shared HTTP plumbing for the live :class:`OsmClient` backends.

:class:`OverpassClient` and :class:`OsmApiClient` differ in how they build
queries and which 4xx codes they treat as "not found", but the
``httpx.Client`` lifecycle and the retry/backoff loop are identical. Both
live here.
"""

from __future__ import annotations

from typing import Any, Self

import httpx

DEFAULT_USER_AGENT = "osmpid/0.1.0 (+https://github.com/ogd-osm-bridge/ogd-osm-bridge)"
DEFAULT_TIMEOUT = 30.0

RETRY_STATUSES: frozenset[int] = frozenset({429, 504})
MAX_ATTEMPTS = 3
BASE_BACKOFF = 0.5


class _HttpOsmClientBase:
    """Lifecycle + retry-loop shared by all HTTP-backed OSM clients."""

    # Subclasses override to flavour the "not a JSON object" error message.
    _service_name: str = "OSM"

    def __init__(
        self,
        endpoint: str,
        user_agent: str,
        timeout: float,
        *,
        client: httpx.Client | None,
        sleep: object,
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

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _request(
        self,
        method: str,
        url: str,
        *,
        data: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Issue ``method`` against ``url`` with retry/backoff."""
        last_response: httpx.Response | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = self._client.request(
                method,
                url,
                data=data,
                headers={"User-Agent": self.user_agent},
            )
            last_response = response
            if response.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                self._sleep(BASE_BACKOFF * (2 ** (attempt - 1)))  # type: ignore[operator]
                continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError(
                    f"{self._service_name} response was not a JSON object: "
                    f"{type(payload).__name__}"
                )
            return payload
        assert last_response is not None
        last_response.raise_for_status()
        raise RuntimeError("unreachable")  # pragma: no cover
