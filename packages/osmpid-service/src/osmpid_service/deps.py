"""FastAPI dependency-injection wiring.

Exposes three injectables:

* :func:`get_settings_dep` — request-scoped :class:`Settings`.
* :func:`get_osm_client`   — an :class:`osmpid_core.OsmClient` (Overpass-backed
  in production, replaced with :class:`FakeOsmClient` in tests).
* :func:`get_core`         — the ``osmpid_core`` module. Kept as an
  injectable so tests can monkey-patch a subset of the API without having
  to mutate the real package.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import ModuleType
from typing import Annotated

import osmpid_core
from fastapi import Depends, Request
from osmpid_core.osm_client.base import OsmClient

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


def get_osm_client(request: Request) -> OsmClient:
    """Return the shared :class:`OsmClient` stashed on ``app.state``.

    In production this is an :class:`osmpid_core.OverpassClient`; in tests
    it's a :class:`osmpid_core.FakeOsmClient` constructed from the WP-F
    fixture directory.
    """
    client = getattr(request.app.state, "osm_client", None)
    if client is None:  # pragma: no cover - defensive
        raise RuntimeError("OSM client not initialised; check app lifespan")
    return client  # type: ignore[no-any-return]


OsmClientDep = Annotated[OsmClient, Depends(get_osm_client)]


def get_core(request: Request) -> ModuleType:
    """Return the ``osmpid_core`` module.

    Kept indirectable through ``app.state.core`` so tests can swap in a
    partial mock without touching the real package import.
    """
    core = getattr(request.app.state, "core", None)
    if core is None:
        return osmpid_core
    assert isinstance(core, ModuleType)
    return core


CoreDep = Annotated[ModuleType, Depends(get_core)]


def iter_dependencies() -> Iterator[str]:  # pragma: no cover - utility
    """Yield dependency names for diagnostics / `/__deps` endpoints (future)."""
    yield "settings"
    yield "osm_client"
    yield "core"
