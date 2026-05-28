"""Health probes.

* ``/healthz`` — liveness, returns 200 unconditionally so Kubernetes/Compose
  can detect a hung process via TCP failure rather than logical state.
* ``/readyz`` — readiness; probes the OSM upstream by performing a single
  cheap ``get_element`` lookup and reports ``degraded`` + 503 if any
  exception is raised. With a :class:`FakeOsmClient` the probe always
  succeeds (the lookup just returns ``None``), which is the desired
  behaviour for hermetic tests.
"""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Response, status
from osmpid_core.model import ElementType

from ..deps import OsmClientDep
from ..schemas import HealthResponse

router = APIRouter(tags=["health"])
log = structlog.get_logger(__name__)


@router.get(
    "/healthz",
    response_model=HealthResponse,
    response_model_exclude_none=True,
    summary="Liveness probe.",
    operation_id="liveness",
)
def liveness() -> HealthResponse:
    """Always returns ``status=ok`` while the event loop is responsive."""
    return HealthResponse(status="ok")


@router.get(
    "/readyz",
    response_model=HealthResponse,
    response_model_exclude_none=True,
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
    client: OsmClientDep,
) -> HealthResponse:
    """Probe the OSM client with a tiny lookup; degrade to 503 on failure."""
    try:
        # A single cheap ``get_element`` is the canonical OsmClient probe:
        # Fake clients return ``None`` for unknown ids (still success); the
        # Overpass client performs a real round-trip and raises on a network
        # or upstream-status failure. Either way no element is required for
        # the probe to count as ``ok``.
        client.get_element(ElementType.NODE, 1)
    except Exception as exc:  # any failure means upstream is unhealthy
        log.warning("readyz_upstream_unreachable", error=str(exc))
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="degraded", detail="OSM upstream unreachable")
    return HealthResponse(status="ok")
