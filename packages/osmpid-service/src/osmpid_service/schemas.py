"""Pydantic v2 response models mirroring ``contracts/openapi.yaml``.

Field names, optionality, and ``additionalProperties=False`` semantics must
stay in lock-step with the frozen contract. Conformance is enforced by
``tests/test_openapi_conformance.py``.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

# ISO 8601 UTC, second precision, literal trailing ``Z``.
_TIMESTAMP_PATTERN = (
    r"^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])"
    r"T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$"
)


class _Strict(BaseModel):
    """Forbid extra fields (matches ``additionalProperties: false``)."""

    model_config = ConfigDict(extra="forbid")


class ValidationStatus(StrEnum):
    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"
    MALFORMED = "malformed"


class ElementType(StrEnum):
    NODE = "node"
    WAY = "way"
    RELATION = "relation"


class Tag(_Strict):
    """A single OSM tag (``key`` mandatory, ``value`` optional)."""

    key: str
    value: str | None = None


class ChangedReason(_Strict):
    """All three flags are required."""

    version_changed: bool
    child_changed: bool
    tag_changed: bool


class ValidationResult(_Strict):
    """Response body for ``GET /validate``. Only ``status`` is required."""

    status: ValidationStatus
    persistent_id: str | None = None
    element_type: ElementType | None = None
    element_id: int | None = Field(default=None, ge=1)
    version: int | None = Field(default=None, ge=1)
    latest_child_timestamp: str | None = Field(default=None, pattern=_TIMESTAMP_PATTERN)
    changed_reason: ChangedReason | None = None


class GenerateResponse(_Strict):
    """Response body for ``GET /generate``."""

    persistent_id: str
    element_type: ElementType
    element_id: int = Field(ge=1)
    version: int = Field(ge=1)
    latest_child_timestamp: str | None = Field(default=None, pattern=_TIMESTAMP_PATTERN)
    tags: list[Tag] | None = None


class HealthResponse(_Strict):
    status: str = Field(pattern=r"^(ok|degraded)$")
    detail: str | None = None


class ErrorResponse(_Strict):
    error: str
    detail: str | None = None
