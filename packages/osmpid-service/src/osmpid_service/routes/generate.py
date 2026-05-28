"""``GET /generate`` route."""

from __future__ import annotations

from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from ..deps import CoreDep, OsmClientDep
from ..schemas import ElementType, GenerateResponse, Tag

router = APIRouter(tags=["generation"])
log = structlog.get_logger(__name__)


def _iso_z(ts: datetime) -> str:
    return ts.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_tags_param(raw: str | None, core: object) -> tuple[object, ...]:
    """Split ``"amenity,building=yes"`` into a tuple of core ``Tag``s.

    Entries stay URL-encoded byte-for-byte; the OSMPID grammar requires it.
    """
    if not raw:
        return ()
    tag_cls = core.Tag  # type: ignore[attr-defined]
    out: list[object] = []
    for piece in raw.split(","):
        piece = piece.strip()
        if not piece:
            continue
        if "=" in piece:
            k, v = piece.split("=", 1)
            out.append(tag_cls(key=k, value=v))
        else:
            out.append(tag_cls(key=piece, value=None))
    return tuple(out)


_TYPE_QUERY = Query(..., description="OSM element type.")
_ID_QUERY = Query(..., ge=1, description="OSM source-local numeric element id.")
_TAGS_QUERY = Query(None, description="Optional comma-separated tag list (URL-encoded).")


@router.get(
    "/generate",
    summary="Generate an OSMPID for a given OSM element.",
    operation_id="generateOsmpid",
    response_model=GenerateResponse,
    response_model_exclude_none=True,
    responses={
        404: {"description": "Referenced OSM object does not exist."},
        422: {"description": "Invalid query parameters."},
    },
)
def generate_osmpid(
    core: CoreDep,
    client: OsmClientDep,
    type: ElementType = _TYPE_QUERY,
    id: int = _ID_QUERY,
    tags: str | None = _TAGS_QUERY,
) -> GenerateResponse | JSONResponse:
    """Generate a fresh OSMPID for the given OSM element."""
    parsed_tags = _parse_tags_param(tags, core)

    try:
        pid = core.generate(
            core.ElementType(type.value),
            id,
            client,
            parsed_tags or None,
        )
    except ValueError as exc:
        # ``core.generate`` raises ``ValueError`` for both missing elements
        # (→ 404) and tag-validation failures (→ 422).
        message = str(exc)
        if "does not exist" in message:
            log.info("generate_not_found", type=type.value, id=id, error=message)
            return JSONResponse(
                status_code=404,
                content={
                    "error": "not_found",
                    "detail": f"OSM object not found: {type.value}/{id}",
                },
            )
        log.info("generate_bad_tags", type=type.value, id=id, error=message)
        return JSONResponse(
            status_code=422,
            content={"error": "invalid_tags", "detail": message},
        )

    return GenerateResponse(
        persistent_id=core.serialize(pid),
        element_type=ElementType(pid.element_type.value),
        element_id=pid.element_id,
        version=pid.element_version,
        latest_child_timestamp=(
            _iso_z(pid.latest_child_timestamp) if pid.latest_child_timestamp is not None else None
        ),
        tags=([Tag(key=t.key, value=t.value) for t in pid.tags] if pid.tags else None),
    )
