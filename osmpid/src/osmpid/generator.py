"""Generate OSMPIDs from live OSM data."""

from .models import OSMElementData, OSMElementType, OSMPermanentID
from .api_client import OSMAPIClient
from .recursion import compute_latest_timestamp
from .exceptions import DeletedError, NotFoundError


def generate_osmpid(
    element_type: OSMElementType,
    element_id: int,
    client: OSMAPIClient | None = None,
    tags: dict[str, str | None] | None = None,
) -> OSMPermanentID:
    """Generate an OSMPID for a live OSM element.

    Fetches the element from the OSM API, determines its current version
    and the latest timestamp across all children, then constructs an OSMPID.

    Args:
        element_type: node, way, or relation.
        element_id: The numeric OSM element ID.
        client: OSMAPIClient instance. A new client is created if not provided.
        tags: Optional tags to include in the OSMPID.
            If None, the element's actual tags are used.

    Returns:
        OSMPermanentID with current version and computed timestamp.

    Raises:
        NotFoundError: If the element does not exist.
        DeletedError: If the element is deleted.
    """
    client_owned = client is None
    actual_client = client or OSMAPIClient()

    try:
        full_elements = actual_client.fetch_full(element_type, element_id)

        if not full_elements:
            raise NotFoundError(f"Element {element_type.value}/{element_id} not found")

        root = full_elements[0]

        if not root.visible:
            raise DeletedError(f"Element {element_type.value}/{element_id} is deleted")

        # Compute latest timestamp across all children
        latest_ts = compute_latest_timestamp(full_elements)

        tags = tags or {}

        for key in tags:
            if key not in root.tags:
                raise ValueError(f"Tag '{key}' not found in element {element_type.value}/{element_id}")

        return OSMPermanentID(
            element_type=element_type,
            osm_id=element_id,
            version_number=root.version,
            timestamp=latest_ts,
            tags=tags,
        )
    finally:
        if client_owned:
            actual_client.close()
