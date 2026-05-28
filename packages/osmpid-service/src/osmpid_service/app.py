"""FastAPI application factory and ``osmpid-service`` console entrypoint.

Public API:

* :func:`create_app` — construct an ``app`` with routes, middleware, lifespan.
* :func:`run`        — uvicorn launcher referenced by ``[project.scripts]``.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__, _mock_core
from .config import Settings, get_settings
from .middleware import RequestIdMiddleware
from .routes import generate as generate_route
from .routes import health as health_route
from .routes import validate as validate_route


def _configure_logging(level: str) -> None:
    """Set up structlog with a JSON renderer for production-friendly logs."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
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
    """Build the shared httpx client + bind core for the app's lifetime."""
    settings: Settings = app.state.settings
    app.state.osm_client = httpx.Client(timeout=settings.overpass_timeout_s)
    # M3: replace `_mock_core` with `import osmpid_core as core`.
    app.state.core = _mock_core
    _verify_openapi_shape(app)
    try:
        yield
    finally:
        app.state.osm_client.close()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct the FastAPI app.

    Args:
        settings: Optional pre-built settings; defaults to env-driven load.
    """
    settings = settings or get_settings()
    _configure_logging(settings.log_level)

    app = FastAPI(
        title="OSMPID Service",
        version=__version__,
        summary="OpenStreetMap Persistent ID (OSMPID) generation and validation service.",
        license_info={"name": "MIT"},
        lifespan=_lifespan,
    )
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "Last-Modified"],
    )
    app.add_middleware(RequestIdMiddleware)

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
