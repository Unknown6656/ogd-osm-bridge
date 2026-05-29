"""FastAPI application for OSMPID validation."""

from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

from osmpid import validate_osmpid, generate_osmpid, ValidationStatus, OSMElementType

app = FastAPI(
    title="OSMPID Service",
    description="OSM Persistent ID validation service",
    version="0.1.0",
)

def parse_tags(tags: list[str]) -> dict[str, str]:
    result = {}
    for item in tags:
        if "=" in item:
            key, value = item.split("=", 1)
            result[key] = value
        else:
            result[item] = None
    return result

@app.get("/generate")
async def generate(
    type: OSMElementType, 
    id: int = Query("OSM ID..."),
    tags: list[str]= Query(default=[])):
    """Generate an OSMPID."""

    try:
        osm_pid = generate_osmpid(element_type=type, element_id=id, tags=parse_tags(tags))
        return JSONResponse(status_code=200, content={"osmpid": str(osm_pid)})
    except ValueError as e:
        return JSONResponse(
            status_code=422,
            content={"status": "malformed"}
        )



@app.get("/validate")
async def validate(id: str = Query(..., description="OSMPID string to validate")):
    """Validate an OSMPID and return its current status."""

    result = validate_osmpid(id)

    if result.status == ValidationStatus.MALFORMED:
        return JSONResponse(
            status_code=422,
            content={"status": "malformed"},
        )

    response_body = _build_response(result)
    response = JSONResponse(content=response_body)

    # Add Last-Modified header with the computed max timestamp
    if result.current_timestamp is not None:
        from email.utils import formatdate
        from time import mktime
        response.headers["Last-Modified"] = formatdate(
            timeval=mktime(result.current_timestamp.timetuple()),
            localtime=False,
            usegmt=True,
        )

    return response


def _build_response(result):
    """Build the JSON response body from a ValidationResult."""

    base = {"status": result.status.value}

    if result.status == ValidationStatus.CHANGED:
        reasons = {r.reason_type.value: True for r in result.reasons}
        body = {
            "status": result.status.value,
            "permanent_id": str(result.new_osmpid) if result.new_osmpid else None,
            "version": result.current_version,
            "latest_child_timestamp": (
                result.current_timestamp.isoformat() if result.current_timestamp else None
            ),
            "changed_reason": reasons,
        }
        return body

    if result.status == ValidationStatus.UNCHANGED:
        return {
            "status": "unchanged",
            "version": result.current_version,
            "latest_child_timestamp": (
                result.current_timestamp.isoformat() if result.current_timestamp else None
            ),
        }

    # deleted, unknown
    return base
