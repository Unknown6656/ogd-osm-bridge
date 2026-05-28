"""HTTP route modules mounted by :func:`osmpid_service.app.create_app`."""

from . import generate, health, validate

__all__ = ["generate", "health", "validate"]
