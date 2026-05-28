"""FastAPI application factory and ``osmpid-service`` console entrypoint.

Public API:

* :func:`create_app` — construct an ``app`` with routes, middleware, lifespan.
* :func:`run`        — uvicorn launcher referenced by ``[project.scripts]``.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import osmpid_core
import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from osmpid_core.osm_client.osm_api import OsmApiClient
from osmpid_core.osm_client.overpass import OverpassClient
from osmpid_observability import instrument

from . import __version__
from .config import Settings, get_settings
from .routes import generate as generate_route
from .routes import health as health_route
from .routes import validate as validate_route


def _contract_422_handler(request: Request, exc: Exception) -> JSONResponse:
    """Map FastAPI's 422 payload onto the per-path contract schemas.

    * ``/validate`` returns the :class:`ValidationResult` shape with
      ``status=malformed`` so the response satisfies the contract's 422
      schema for that operation.
    * Every other path returns the :class:`ErrorResponse` shape
      (``error`` + optional ``detail``) defined in the contract.
    """
    path = request.url.path
    if path == "/validate":
        return JSONResponse(
            status_code=422,
            content={"status": "malformed"},
        )
    detail_text: str = str(exc)
    if isinstance(exc, RequestValidationError):
        detail_text = "; ".join(
            str(err.get("msg", "")) for err in exc.errors() if isinstance(err, dict)
        ) or str(exc)
    return JSONResponse(
        status_code=422,
        content={"error": "invalid_request", "detail": detail_text},
    )


def _verify_openapi_shape(app: FastAPI) -> None:
    """At startup, sanity-check our generated OpenAPI against the frozen one.

    Loads ``contracts/openapi.yaml`` if it can be found via the repo layout and
    logs a *warning* on path-set divergence. Strict conformance is enforced by
    :mod:`tests.test_openapi_conformance`; this is a cheap belt-and-braces.
    """
    log = structlog.get_logger("osmpid_service.openapi")
    try:
        import yaml  # type: ignore[import-untyped]

        # Walk upwards from this file to find ``contracts/openapi.yaml``.
        here = Path(__file__).resolve()
        for parent in [here, *here.parents]:
            candidate = parent / "contracts" / "openapi.yaml"
            if candidate.exists():
                spec = yaml.safe_load(candidate.read_text(encoding="utf-8"))
                break
        else:
            log.info("openapi_contract_not_found_on_disk")
            return

        generated = app.openapi()
        contract_paths = set(spec.get("paths", {}).keys())
        generated_paths = set(generated.get("paths", {}).keys())
        missing = contract_paths - generated_paths
        extra = generated_paths - contract_paths
        if missing or extra:
            log.warning(
                "openapi_path_mismatch",
                missing_from_app=sorted(missing),
                extra_in_app=sorted(extra),
            )
        else:
            log.info("openapi_paths_match", paths=sorted(generated_paths))
    except Exception as exc:  # pragma: no cover - never crash on this check
        log.warning("openapi_verification_failed", error=str(exc))


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Build the shared OSM client + bind core for the app's lifetime."""
    settings: Settings = app.state.settings
    # If a test has already injected a client onto app.state, keep it.
    # Otherwise, construct the production client based on settings.
    if getattr(app.state, "osm_client", None) is None:
        backend = settings.osm_backend.lower()
        if backend == "osm_api":
            app.state.osm_client = OsmApiClient(
                endpoint=settings.osm_api_endpoint,
                timeout=settings.osm_api_timeout_s,
            )
        else:
            # Default to Overpass for any unrecognised value as well.
            app.state.osm_client = OverpassClient(
                endpoint=settings.overpass_endpoint,
                timeout=settings.overpass_timeout_s,
            )
        owns_client = True
    else:
        owns_client = False
    app.state.core = osmpid_core
    _verify_openapi_shape(app)
    try:
        yield
    finally:
        if owns_client:
            close = getattr(app.state.osm_client, "close", None)
            if callable(close):
                close()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct the FastAPI app.

    Args:
        settings: Optional pre-built settings; defaults to env-driven load.
    """
    settings = settings or get_settings()

    app = FastAPI(
        title="OSMPID Service",
        version=__version__,
        summary="OpenStreetMap Persistent ID (OSMPID) generation and validation service.",
        license_info={"name": "MIT"},
        lifespan=_lifespan,
    )
    app.state.settings = settings
    # Initialise the osm_client slot so lifespan can detect a pre-injected
    # test client and skip the production constructor.
    app.state.osm_client = None

    # Observability is the single source of truth for request-id, structured
    # logging, Prometheus metrics, and OTel tracing. ``instrument()`` mounts
    # ``/metrics`` and installs the request-id + timing middlewares.
    instrument(
        app,
        service_name="osmpid-service",
        otlp_endpoint=settings.otlp_endpoint,
        log_level=settings.log_level,
        json_logs=True,
    )

    # CORS is service-policy, not observability — keep it locally configured.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "Last-Modified"],
    )

    app.add_exception_handler(RequestValidationError, _contract_422_handler)

    app.include_router(validate_route.router)
    app.include_router(generate_route.router)
    app.include_router(health_route.router)

    return app


def run() -> None:  # pragma: no cover - thin uvicorn wrapper
    """Entrypoint for ``osmpid-service`` console script."""
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "osmpid_service.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


# Convenience for ``uvicorn osmpid_service.app:app`` style invocations.
app: Any = None
