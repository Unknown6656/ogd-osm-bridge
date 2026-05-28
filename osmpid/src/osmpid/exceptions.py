"""Custom exceptions for the osmpid package."""


class OSMPIDError(Exception):
    """Base exception for all OSMPID errors."""


class ParseError(OSMPIDError):
    """Raised when an OSMPID string cannot be parsed."""


class APIError(OSMPIDError):
    """Raised when an OSM API request fails."""


class RateLimitError(APIError):
    """Raised when the OSM API returns 429 Too Many Requests."""


class NotFoundError(APIError):
    """Raised when the OSM API returns 404 (element never existed)."""


class DeletedError(APIError):
    """Raised when an OSM element exists but is deleted (visible=false)."""
