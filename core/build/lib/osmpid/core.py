"""OSMPID generation and validation (SPECS §5)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Sequence

from .data_service import DataService
from .osmpid import ElementType, OSMPID, Tag

Status = Literal["unchanged", "changed", "deleted", "unknown"]


@dataclass(frozen=True)
class ChangedReason:
    version_changed: bool
    child_changed: bool
    tag_changed: bool


@dataclass(frozen=True)
class ValidationResult:
    status: Status
    osmpid: OSMPID | None = None
    changed_reason: ChangedReason | None = None


class Core:
    """Generates and validates OSMPIDs against an injected ``DataService``."""

    def __init__(self, data_service: DataService) -> None:
        self._service = data_service

    def generate(
        self,
        type: ElementType,
        id: int,
        tags: Sequence[Tag] | None = None,
    ) -> OSMPID | None:
        """Build an OSMPID for the current state of an OSM element.

        Returns ``None`` if the element is unknown or currently deleted.
        Tags are caller-supplied; this method does not derive them from the
        element's own tag set.
        """
        el = self._service.get_element(type, id)
        if el is None or not el.visible:
            return None
        return OSMPID.from_components(
            type=el.type,
            id=el.id,
            version=el.version,
            latest_child_timestamp=el.latest_child_timestamp,
            tags=list(tags) if tags else [],
        )

    def validate(self, pid: OSMPID) -> ValidationResult:
        """Validate an OSMPID against the current OSM state (SPECS §4)."""
        el = self._service.get_element(pid.type, pid.osm_id)
        if el is None:
            return ValidationResult(status="unknown")
        if not el.visible:
            return ValidationResult(status="deleted")

        version_changed = el.version != pid.version
        child_changed = _child_changed(
            pid.latest_child_timestamp, el.latest_child_timestamp
        )
        tag_changed = not _tags_still_present(pid.tags, el.tags)

        if not (version_changed or child_changed or tag_changed):
            return ValidationResult(status="unchanged")

        reason = ChangedReason(
            version_changed=version_changed,
            child_changed=child_changed,
            tag_changed=tag_changed,
        )

        if tag_changed:
            # The caller's semantic identity is broken; no refreshed id.
            return ValidationResult(status="changed", changed_reason=reason)

        refreshed = OSMPID.from_components(
            type=el.type,
            id=el.id,
            version=el.version,
            latest_child_timestamp=el.latest_child_timestamp,
            tags=_refresh_tags(pid.tags, el.tags),
        )
        return ValidationResult(
            status="changed", osmpid=refreshed, changed_reason=reason
        )


def _child_changed(
    pid_ts: datetime | None, current_ts: datetime | None
) -> bool:
    if pid_ts is None:
        # Pid never tracked a child timestamp (e.g. node) → can't have changed.
        return False
    if current_ts is None:
        # Element no longer reports a child timestamp but pid did.
        return True
    return current_ts > pid_ts


def _tags_still_present(
    expected: Sequence[Tag], current: Sequence[Tag]
) -> bool:
    if not expected:
        return True
    current_map = {t.key: t.value for t in current}
    for tag in expected:
        if tag.key not in current_map:
            return False
        # Tag(key, None) requires only key presence; Tag(key, value) requires exact match.
        if tag.value is not None and current_map[tag.key] != tag.value:
            return False
    return True


def _refresh_tags(
    caller_tags: Sequence[Tag], current_tags: Sequence[Tag]
) -> list[Tag]:
    # Only invoked when every caller tag matched, so each key exists in current.
    current_map = {t.key: t.value for t in current_tags}
    refreshed: list[Tag] = []
    for tag in caller_tags:
        if tag.value is None:
            refreshed.append(Tag(tag.key))
        else:
            refreshed.append(Tag(tag.key, current_map[tag.key]))
    return refreshed
