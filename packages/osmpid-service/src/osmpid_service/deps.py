"""FastAPI dependency-injection wiring."""

from __future__ import annotations

from types import ModuleType
from typing import Annotated

import osmpid_core
from fastapi import Depends, Request
from osmpid_core.osm_client.base import OsmClient

from .config import Settings, get_settings


def get_settings_dep(request: Request) -> Settings:
    """Return the :class:`Settings` attached to ``app.state``."""
    settings = getattr(request.app.state, "settings", None)
    if isinstance(settings, Settings):
        return settings
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


def get_osm_client(request: Request) -> OsmClient:
    """Return the shared :class:`OsmClient` stashed on ``app.state``."""
    client = getattr(request.app.state, "osm_client", None)
    if client is None:  # pragma: no cover - defensive
        raise RuntimeError("OSM client not initialised; check app lifespan")
    return client  # type: ignore[no-any-return]


OsmClientDep = Annotated[OsmClient, Depends(get_osm_client)]


def get_core(request: Request) -> ModuleType:
    """Return the ``osmpid_core`` module via ``app.state.core``.

    Indirected so tests can swap in a partial mock without touching the
    real package import.
    """
    core = getattr(request.app.state, "core", None)
    if core is None:
        return osmpid_core
    assert isinstance(core, ModuleType)
    return core


CoreDep = Annotated[ModuleType, Depends(get_core)]
