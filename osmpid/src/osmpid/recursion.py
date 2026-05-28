"""Recursive timestamp computation for OSM elements and their children."""

import datetime

from .models import OSMElementData, OSMElementType


def compute_latest_timestamp(
    elements: list[OSMElementData],
    seen: set[tuple[OSMElementType, int]] | None = None,
) -> datetime.datetime:
    """Compute the latest timestamp across an element and all its children.

    For a node, returns the node's own timestamp.
    For a way, returns max(way.timestamp, all node timestamps).
    For a relation, returns max(relation.timestamp, all member timestamps recursively).

    Cycle protection is done via the `seen` set. If a cycle is detected,
    the already-visited element's timestamp is used instead of recursing again.

    Args:
        elements: List of elements from a /full API response.
            First element is the root, rest are children.
        seen: Set of (type, id) pairs already visited. Used internally for recursion.

    Returns:
        The latest (max) datetime across all visited elements.

    Raises:
        ValueError: If elements is empty.
    """
    if not elements:
        raise ValueError("Cannot compute timestamp of empty element list")

    if seen is None:
        seen = set()

    root = elements[0]
    key = (root.element_type, root.element_id)
    seen.add(key)

    latest = root.timestamp

    # Process child elements (not the root)
    for child in elements[1:]:
        child_key = (child.element_type, child.element_id)

        if child_key in seen:
            # Cycle detected — skip recursion but still consider this child's timestamp
            latest = max(latest, child.timestamp)
            continue

        seen.add(child_key)
        child_ts = child.timestamp
        latest = max(latest, child_ts)

        # Ways nested in relations may have their own node children
        # The /full response for a relation includes all resolved elements,
        # so we don't need to make additional API calls here.

    return latest
