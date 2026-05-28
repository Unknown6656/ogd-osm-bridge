"""Health probes.

* ``/healthz`` — liveness, returns 200 unconditionally so Kubernetes/Compose
  can detect a hung process via TCP failure rather than logical state.
* ``/readyz`` — readiness; probes the OSM upstream with a short timeout and
  reports ``degraded`` + 503 when the upstream is unreachable.
"""

from __future__ import annotations

import httpx
import structlog
from fastapi import APIRouter, Response, status

from ..deps import OsmClientDep, SettingsDep
from ..schemas import HealthResponse

router = APIRouter(tags=["health"])
log = structlog.get_logger(__name__)


@router.get(
    "/healthz",
    response_model=HealthResponse,
    summary="Liveness probe.",
    operation_id="liveness",
)
def liveness() -> HealthResponse:
    """Always returns ``status=ok`` while the event loop is responsive."""
    return HealthResponse(status="ok")


@router.get(
    "/readyz",
    response_model=HealthResponse,
    summary="Readiness probe (verifies upstream OSM connectivity).",
    operation_id="readiness",
    responses={
        503: {
            "description": "Service is not ready (e.g. cannot reach OSM data source).",
            "model": HealthResponse,
        }
    },
)
def readiness(
    response: Response,
    settings: SettingsDep,
    client: OsmClientDep,
) -> HealthResponse:
    """Probe Overpass with a 2 s timeout; degrade to 503 on any failure."""
    try:
        # A HEAD against the endpoint root is cheap and tells us the host is up.
        # We DO NOT care about the HTTP status — only that the socket opened.
        client.head(settings.overpass_url, timeout=settings.overpass_timeout_s)
    except httpx.HTTPError as exc:
        log.warning("readyz_upstream_unreachable", error=str(exc))
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="degraded", detail="Overpass unreachable")
    return HealthResponse(status="ok")
