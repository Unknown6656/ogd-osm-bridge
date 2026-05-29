"""Liveness (``/healthz``) and readiness (``/readyz``) probes."""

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
    """Probe the OSM client with a cheap lookup; degrade to 503 on failure."""
    try:
        client.get_element_and_children(ElementType.NODE, 1)
    except Exception as exc:
        log.warning("readyz_upstream_unreachable", error=str(exc))
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="degraded", detail="OSM upstream unreachable")
    return HealthResponse(status="ok")
