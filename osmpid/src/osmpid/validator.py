"""Validate OSMPIDs against live OSM data."""

import datetime
import enum
from dataclasses import dataclass, field

from .exceptions import DeletedError, NotFoundError, ParseError
from .models import OSMElementData, OSMElementType, OSMPermanentID
from .parser import parse_osmpid
from .api_client import OSMAPIClient
from .recursion import compute_latest_timestamp


class ValidationStatus(str, enum.Enum):
    """Result of validating an OSMPID."""

    UNCHANGED = "unchanged"
    CHANGED = "changed"
    DELETED = "deleted"
    UNKNOWN = "unknown"
    MALFORMED = "malformed"


class ValidationReasonType(str, enum.Enum):
    """Reason for a changed OSMPID."""

    VERSION_CHANGED = "version_changed"
    CHILD_CHANGED = "child_changed"
    TAG_CHANGED = "tag_changed"


@dataclass(frozen=True)
class ValidationReason:
    """A single reason why an OSMPID changed."""

    reason_type: ValidationReasonType
    details: str | None = None


@dataclass(frozen=True)
class ValidationResult:
    """Result of validating an OSMPID."""

    status: ValidationStatus
    reasons: list[ValidationReason] = field(default_factory=list)
    new_osmpid: OSMPermanentID | None = None
    current_version: int | None = None
    current_timestamp: datetime.datetime | None = None


def validate_osmpid(
    osmpid_input: OSMPermanentID | str,
    client: OSMAPIClient | None = None,
) -> ValidationResult:
    """Validate whether an OSMPID has changed.

    Checks:
    1. Parse the OSMPID string (if string input).
    2. Fetch the current element from OSM.
    3. Compare version numbers.
    4. Compare child timestamps.
    5. Compare tags.

    Args:
        osmpid_input: OSMPID string or OSMPermanentID object.
        client: OSMAPIClient instance. A new client is created if not provided.

    Returns:
        ValidationResult with status and optional details.
    """
    # Step 1: Parse if string
    if isinstance(osmpid_input, str):
        try:
            ospid = parse_osmpid(osmpid_input)
        except ParseError:
            return ValidationResult(status=ValidationStatus.MALFORMED)
    else:
        ospid = osmpid_input

    client_owned = client is None
    actual_client = client or OSMAPIClient()

    try:
        # Step 2: Fetch current element
        try:
            element = actual_client.fetch_element(ospid.element_type, ospid.osm_id)
        except NotFoundError:
            return ValidationResult(status=ValidationStatus.UNKNOWN)
        except DeletedError:
            return ValidationResult(status=ValidationStatus.DELETED)

        if not element.visible:
            return ValidationResult(status=ValidationStatus.DELETED)

        # Step 3: Check version
        version_changed = element.version != ospid.version_number

        # Step 4: Check child timestamps
        child_changed = False
        if not version_changed and ospid.timestamp is not None:
            full_elements = actual_client.fetch_full(ospid.element_type, ospid.osm_id)
            latest_ts = compute_latest_timestamp(full_elements)
            child_changed = latest_ts > ospid.timestamp
        else:
            full_elements = [element]
            latest_ts = element.timestamp

        # Step 5: Check tags
        tag_changed = False
        ospid_tags = ospid.tags or {}
        if ospid_tags:
            for key, expected_value in ospid_tags.items():
                actual_value = element.tags.get(key)
                if expected_value is None:
                    # Key presence check only
                    if key not in element.tags:
                        tag_changed = True
                elif actual_value != expected_value:
                    tag_changed = True

        # Build result
        is_changed = version_changed or child_changed or tag_changed

        if is_changed:
            reasons: list[ValidationReason] = []
            if version_changed:
                reasons.append(
                    ValidationReason(
                        ValidationReasonType.VERSION_CHANGED,
                        f"old={ospid.version_number}, new={element.version}",
                    )
                )
            if child_changed:
                reasons.append(
                    ValidationReason(
                        ValidationReasonType.CHILD_CHANGED,
                        f"stored={ospid.timestamp.isoformat()}"
                        if ospid.timestamp
                        else "no timestamp stored",
                    )
                )
            if tag_changed:
                reasons.append(
                    ValidationReason(
                        ValidationReasonType.TAG_CHANGED,
                        f"expected tags: {ospid_tags}",
                    )
                )

            # Build updated OSMPID
            new_osmpid = OSMPermanentID(
                element_type=ospid.element_type,
                osm_id=ospid.osm_id,
                version_number=element.version,
                timestamp=latest_ts,
                tags=ospid_tags if ospid_tags else None,
            )

            return ValidationResult(
                status=ValidationStatus.CHANGED,
                reasons=reasons,
                new_osmpid=new_osmpid,
                current_version=element.version,
                current_timestamp=latest_ts,
            )

        return ValidationResult(
            status=ValidationStatus.UNCHANGED,
            current_version=element.version,
            current_timestamp=latest_ts,
        )
    finally:
        if client_owned:
            actual_client.close()
