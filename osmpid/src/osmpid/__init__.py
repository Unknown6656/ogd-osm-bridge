"""osmpid — OSM Persistent ID library.

Generate, parse, and validate persistent references to OpenStreetMap elements.

Usage:
    from osmpid import parse_osmpid, validate_osmpid, generate_osmpid

    # Parse
    ospid = parse_osmpid("node/2641352539@7;2026-03-12T10:15:00Z?amenity")

    # Validate
    result = validate_osmpid("node/2641352539@7")

    # Generate
    from osmpid import OSMElementType
    ospid = generate_osmpid(OSMElementType.NODE, 2641352539)
"""

from .models import OSMElementData, OSMElementType, OSMPermanentID
from .parser import parse_osmpid, serialize_osmpid
from .api_client import OSMAPIClient
from .generator import generate_osmpid
from .validator import (
    validate_osmpid,
    ValidationResult,
    ValidationStatus,
    ValidationReason,
    ValidationReasonType,
)
from .exceptions import (
    OSMPIDError,
    ParseError,
    APIError,
    RateLimitError,
    NotFoundError,
    DeletedError,
)

__version__ = "0.1.0"

__all__ = [
    # Models
    "OSMElementType",
    "OSMPermanentID",
    "OSMElementData",
    # Parser
    "parse_osmpid",
    "serialize_osmpid",
    # Client
    "OSMAPIClient",
    # Generator
    "generate_osmpid",
    # Validator
    "validate_osmpid",
    "ValidationResult",
    "ValidationStatus",
    "ValidationReason",
    "ValidationReasonType",
    # Exceptions
    "OSMPIDError",
    "ParseError",
    "APIError",
    "RateLimitError",
    "NotFoundError",
    "DeletedError",
]
