"""``GET /validate`` route.

Parses the supplied OSMPID, dispatches to the core ``validate`` function, and
maps the resulting :class:`ValidationResult` to the JSON shape frozen in
``contracts/openapi.yaml``. Sets the ``Last-Modified`` response header from
the computed max-timestamp (RFC 7231 HTTP-date format).
"""

from __future__ import annotations

from datetime import UTC, datetime
from email.utils import format_datetime

import structlog
from fastapi import APIRouter, Query, Response
from fastapi.responses import JSONResponse

from ..deps import CoreDep, OsmClientDep
from ..schemas import ChangedReason, ValidationResult, ValidationStatus

router = APIRouter(tags=["validation"])
log = structlog.get_logger(__name__)


def _format_http_date(ts: datetime) -> str:
    """RFC 7231 HTTP-date: ``Sun, 06 Nov 1994 08:49:37 GMT`` style."""
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return format_datetime(ts.astimezone(UTC), usegmt=True)


def _iso_z(ts: datetime) -> str:
    """ISO 8601 UTC second-precision with literal ``Z`` (contract format)."""
    return ts.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


_ID_QUERY = Query(
    ...,
    min_length=5,
    description="The OSMPID string, URL-encoded.",
)


@router.get(
    "/validate",
    summary="Validate an OSMPID against current OSM state.",
    operation_id="validateOsmpid",
    response_model=ValidationResult,
    response_model_exclude_none=True,
    responses={
        200: {"model": ValidationResult},
        422: {"model": ValidationResult, "description": "Malformed OSMPID."},
    },
)
def validate_osmpid(
    response: Response,
    core: CoreDep,
    client: OsmClientDep,
    id: str = _ID_QUERY,
) -> ValidationResult | JSONResponse:
    """Validate ``id``; return one of five ``ValidationStatus`` outcomes."""
    try:
        pid = core.parse(id)
    except core.MalformedOsmpidError as exc:
        log.info("validate_malformed", id=id, error=str(exc))
        return JSONResponse(
            status_code=422,
            content={"status": ValidationStatus.MALFORMED.value},
        )

    result = core.validate(pid, client)

    # Build the body per contract: field presence depends on status.
    if result.status == core.ValidationStatus.UNCHANGED:
        # The real core's UNCHANGED result returns only ``latest_timestamp``;
        # the stored PID *is* the current PID by definition. We surface the
        # parsed input as the canonical persistent_id so callers can echo it.
        body = ValidationResult(
            status=ValidationStatus.UNCHANGED,
            persistent_id=core.serialize(pid),
            element_type=pid.element_type.value,
            element_id=pid.element_id,
            version=pid.element_version,
            latest_child_timestamp=(
                _iso_z(result.latest_timestamp)
                if result.latest_timestamp is not None
                else None
            ),
        )
    elif result.status == core.ValidationStatus.CHANGED:
        assert result.current_pid is not None
        assert result.changed_reason is not None
        cpid = result.current_pid
        cr = result.changed_reason
        body = ValidationResult(
            status=ValidationStatus.CHANGED,
            persistent_id=core.serialize(cpid),
            element_type=cpid.element_type.value,
            element_id=cpid.element_id,
            version=cpid.element_version,
            latest_child_timestamp=(
                _iso_z(result.latest_timestamp)
                if result.latest_timestamp is not None
                else (
                    _iso_z(cpid.latest_child_timestamp)
                    if cpid.latest_child_timestamp is not None
                    else None
                )
            ),
            changed_reason=ChangedReason(
                version_changed=cr.version_changed,
                child_changed=cr.child_changed,
                tag_changed=cr.tag_changed,
            ),
        )
    elif result.status == core.ValidationStatus.DELETED:
        body = ValidationResult(
            status=ValidationStatus.DELETED,
            element_type=pid.element_type.value,
            element_id=pid.element_id,
        )
    else:  # UNKNOWN
        body = ValidationResult(status=ValidationStatus.UNKNOWN)

    if result.latest_timestamp is not None:
        response.headers["Last-Modified"] = _format_http_date(result.latest_timestamp)

    return body
