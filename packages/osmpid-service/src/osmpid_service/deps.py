"""FastAPI dependency-injection wiring.

Exposes three injectables:

* :func:`get_settings_dep` — request-scoped :class:`Settings`.
* :func:`get_osm_client`   — an HTTP client used by ``/readyz`` (and, post-M3,
  by the real ``osmpid_core`` validator/generator).
* :func:`get_core`         — the OSMPID core API surface. Today this is the
  in-package mock (:mod:`._mock_core`); at M3 it will be replaced with
  ``import osmpid_core as core``.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import ModuleType
from typing import Annotated

import httpx
from fastapi import Depends, Request

from . import _mock_core
from .config import Settings, get_settings


def get_settings_dep(request: Request) -> Settings:
    """Return the singleton :class:`Settings` attached to ``app.state``.

    Falls back to a fresh load if the app didn't stash one (e.g. unit-level
    tests calling a route function directly without the lifespan).
    """
    settings = getattr(request.app.state, "settings", None)
    if isinstance(settings, Settings):
        return settings
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


def get_osm_client(request: Request) -> httpx.Client:
    """Return the shared :class:`httpx.Client` stashed on ``app.state``.

    The client is created in the app lifespan with a short timeout so
    ``/readyz`` probes never hang. In tests, a duck-typed stub may be
    swapped in — we only require ``head`` and ``close`` methods, not a
    real :class:`httpx.Client`.
    """
    client = getattr(request.app.state, "osm_client", None)
    if client is None:  # pragma: no cover - defensive
        raise RuntimeError("OSM client not initialised; check app lifespan")
    return client  # type: ignore[no-any-return]


OsmClientDep = Annotated[httpx.Client, Depends(get_osm_client)]


def get_core(request: Request) -> ModuleType:
    """Return the OSMPID core module.

    Today: the in-package mock. At M3, swap ``_mock_core`` for the real
    ``osmpid_core`` package and remove this indirection.
    """
    core = getattr(request.app.state, "core", None)
    if core is None:
        return _mock_core
    assert isinstance(core, ModuleType)
    return core


CoreDep = Annotated[ModuleType, Depends(get_core)]


def iter_dependencies() -> Iterator[str]:  # pragma: no cover - utility
    """Yield dependency names for diagnostics / `/__deps` endpoints (future)."""
    yield "settings"
    yield "osm_client"
    yield "core"
