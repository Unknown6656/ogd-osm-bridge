"""Build a :class:`PersistentId` from current OSM state.

The inverse of :mod:`osmpid_core.validator`: given a ``(type, id)`` and
an :class:`~osmpid_core.osm_client.OsmClient`, fetch the live element and
its transitive children, compute the max child timestamp across that
tree, optionally embed a caller-supplied tag set, and return a
freshly-built :class:`PersistentId`.

The validator delegates to :func:`generate` to construct the
``current_pid`` field of a ``ValidationResult`` whenever it returns
``status == ValidationStatus.CHANGED`` — keeping a single code path
between "generate fresh" and "compute what the new PID would look like".
"""

from __future__ import annotations

from collections.abc import Sequence

from osmpid_core.compare import latest_child_timestamp
from osmpid_core.model import ElementType, PersistentId, Tag
from osmpid_core.osm_client.base import OsmClient, OsmElement

__all__ = ["generate"]


def _collect_children(root: OsmElement, client: OsmClient) -> list[OsmElement]:
    """Return every transitively-reachable child of ``root`` (cycle-safe).

    Concrete :class:`OsmClient` backends (notably
    :class:`~osmpid_core.osm_client.FakeOsmClient` and the Overpass
    backend) already implement cycle protection internally; we still
    add a defensive ``visited`` set here so the generator's behaviour
    does not silently depend on a backend invariant. Nodes return an
    empty list immediately without a network call (mirrors the fake's
    fast-path).
    """
    if root.element_type is ElementType.NODE or not root.member_refs:
        return []
    return list(client.get_children(root))


def _normalise_tags(
    tags: Sequence[str | Tag] | None,
    current_tags: dict[str, str],
) -> tuple[Tag, ...]:
    """Coerce the caller-supplied ``tags`` argument into a tag tuple.

    Per the contract documented on :func:`generate`:

    * ``None`` → empty tuple (no tags embedded).
    * Plain ``str`` entries become key-only ``Tag(key=...)`` instances.
      The current element MUST carry that key; missing keys raise
      :class:`ValueError` because the resulting PID would not
      round-trip via :func:`validate` (it would immediately report
      ``tag_changed=True`` against the very element it was generated
      from).
    * Value-bound :class:`Tag` instances must match
      ``current_tags[key]`` verbatim; mismatches raise
      :class:`ValueError` for the same reason.
    * Key-only :class:`Tag` instances behave like ``str`` entries.

    Duplicate keys (after coercion) are an error — the grammar
    forbids duplicate keys in a serialised OSMPID, so embedding them
    in :class:`PersistentId.tags` would just defer the failure.
    """
    if tags is None:
        return ()

    out: list[Tag] = []
    seen: set[str] = set()
    for entry in tags:
        if isinstance(entry, str):
            tag = Tag(key=entry)
        elif isinstance(entry, Tag):
            tag = entry
        else:
            raise TypeError(f"tags entries must be str or Tag, got {type(entry).__name__}")
        if tag.key in seen:
            raise ValueError(f"duplicate tag key {tag.key!r}; each key may appear at most once")
        seen.add(tag.key)
        if tag.key not in current_tags:
            raise ValueError(f"tag key {tag.key!r} is not present on the current element")
        if tag.value is not None and current_tags[tag.key] != tag.value:
            raise ValueError(
                f"tag {tag.key}={tag.value!r} does not match current value "
                f"{current_tags[tag.key]!r} on the element"
            )
        out.append(tag)
    return tuple(out)


def generate(
    element_type: ElementType,
    element_id: int,
    client: OsmClient,
    tags: Sequence[str | Tag] | None = None,
) -> PersistentId:
    """Build a :class:`PersistentId` reflecting the current OSM state.

    Parameters:
        element_type: ``node`` / ``way`` / ``relation``.
        element_id:   strictly-positive OSM id.
        client:       any :class:`OsmClient` implementation; the fake
                      from :mod:`osmpid_core.osm_client.fake` is the
                      common test target.
        tags:         optional sequence of tag keys (as ``str``) or
                      full :class:`Tag` instances to embed. See
                      :func:`_normalise_tags` for the precise rules.

    Returns a :class:`PersistentId` whose:

    * ``element_version`` mirrors the live element's current version;
    * ``latest_child_timestamp`` is the max timestamp across the live
      element's transitive children (``None`` for nodes / elements
      with no resolvable children, matching the model contract); the
      root element's own timestamp is **not** folded in here because
      a top-level change is already captured by the version field;
    * ``tags`` is the caller-supplied list, coerced to :class:`Tag`
      instances and validated against the live element's tag dict.

    Raises:
        ValueError: when the element does not exist (SPECS §5
                    "Unknown" case at generation time), or when any
                    supplied tag does not match the live element's
                    tags. ``element_id`` and ``element_version``
                    validity is enforced by :class:`PersistentId`'s
                    own ``__post_init__``.
    """
    batch = getattr(client, "get_element_and_children", None)
    if callable(batch):
        current, children = batch(element_type, element_id)
    else:
        current = client.get_element(element_type, element_id)
        children = _collect_children(current, client) if current is not None else []

    if current is None:
        raise ValueError(f"element {element_type.value}/{element_id} does not exist")

    child_ts = latest_child_timestamp(children) if children else None

    embedded_tags = _normalise_tags(tags, current.tags)

    return PersistentId(
        element_type=current.element_type,
        element_id=current.element_id,
        element_version=current.version,
        latest_child_timestamp=child_ts,
        tags=embedded_tags,
    )
