"""FastAPI application factory and ``osmpid-service`` console entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import osmpid_core
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from osmpid_core.osm_client.geoparquet import GeoParquetClient
from osmpid_core.osm_client.osm_api import OsmApiClient
from osmpid_core.osm_client.overpass import OverpassClient

from . import __version__
from .config import Settings, get_settings
from .routes import generate as generate_route
from .routes import health as health_route
from .routes import validate as validate_route


def _contract_422_handler(request: Request, exc: Exception) -> JSONResponse:
    """Map FastAPI's default 422 onto the per-path contract schemas."""
    if request.url.path == "/validate":
        return JSONResponse(status_code=422, content={"status": "malformed"})
    detail = str(exc)
    if isinstance(exc, RequestValidationError):
        detail = "; ".join(
            str(err.get("msg", "")) for err in exc.errors() if isinstance(err, dict)
        ) or detail
    return JSONResponse(
        status_code=422,
        content={"error": "invalid_request", "detail": detail},
    )


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Build the shared OSM client (unless a test pre-injected one)."""
    settings: Settings = app.state.settings
    owns_client = app.state.osm_client is None
    if owns_client:
        backend = settings.osm_backend.lower()
        if backend == "osm_api":
            app.state.osm_client = OsmApiClient(
                endpoint=settings.osm_api_endpoint,
                timeout=settings.osm_api_timeout_s,
            )
        elif backend == "geoparquet":
            if not settings.geoparquet_path:
                raise RuntimeError(
                    "osm_backend=geoparquet requires OSMPID_GEOPARQUET_PATH"
                )
            app.state.osm_client = GeoParquetClient(settings.geoparquet_path)
        else:
            app.state.osm_client = OverpassClient(
                endpoint=settings.overpass_endpoint,
                timeout=settings.overpass_timeout_s,
            )
    app.state.core = osmpid_core
    try:
        yield
    finally:
        if owns_client:
            close = getattr(app.state.osm_client, "close", None)
            if callable(close):
                close()


settings = get_settings()

app = FastAPI(
    title="OSMPID Service",
    version=__version__,
    summary="OpenStreetMap Persistent ID (OSMPID) generation and validation service.",
    license_info={"name": "MIT"},
    lifespan=_lifespan,
)
app.state.settings = settings
app.state.osm_client = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(RequestValidationError, _contract_422_handler)

@app.get("/")
async def root():
    return {"message": "OSMPID Service is running."}

app.include_router(validate_route.router)
app.include_router(generate_route.router)
app.include_router(health_route.router)

