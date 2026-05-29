"""GeoParquet-backed :class:`OsmClient`.

Reads an ``osm-pbf-parquet`` dataset
(see https://github.com/OvertureMaps/osm-pbf-parquet) and answers element
queries via Arrow dataset predicate pushdown.

The source path can be either:

* A directory containing a Hive-partitioned dataset
  (``type=node/``, ``type=way/``, ``type=relation/``) — the common case for
  BBBike-style regional extracts.
* A single ``.parquet`` file holding one element type — the caller must
  declare which type via ``element_type``.

This indirection (one path, partitioning-driven routing) keeps the public
surface tiny while letting Arrow scan only the shards that match the
``(type, id)`` predicate. Future region-sharded layouts work without code
changes — Arrow follows whatever Hive scheme the directory uses.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.dataset as ds

from osmpid_core.model import ElementType
from osmpid_core.osm_client.base import OsmElement

_PARTITION_FROM_TYPE: dict[ElementType, str] = {
    ElementType.NODE: "node",
    ElementType.WAY: "way",
    ElementType.RELATION: "relation",
}
_TYPE_FROM_PARTITION: dict[str, ElementType] = {
    v: k for k, v in _PARTITION_FROM_TYPE.items()
}

_BASE_COLUMNS: tuple[str, ...] = (
    "id",
    "version",
    "timestamp",
    "visible",
    "tags",
    "nds",
    "members",
)


class GeoParquetClient:
    """:class:`OsmClient` backed by an ``osm-pbf-parquet`` dataset."""

    def __init__(
        self,
        source: str | Path,
        *,
        element_type: ElementType | None = None,
    ) -> None:
        path = Path(source)
        if path.is_dir():
            dataset = ds.dataset(  # type: ignore[no-untyped-call]
                str(path), partitioning="hive", format="parquet"
            )
            self._single_type: ElementType | None = None
            # Materialize each type's base columns once + build (id -> row) index so queries are in-memory lookups.
            self._tables: dict[ElementType, pa.Table] = {}
            self._id_index: dict[ElementType, dict[int, int]] = {}
            for etype, partition in _PARTITION_FROM_TYPE.items():
                # combine_chunks() merges per-file chunks into one contiguous array so Table.take is O(1) per index instead of walking every chunk.
                table = dataset.to_table(
                    columns=list(_BASE_COLUMNS),
                    filter=ds.field("type") == partition,  # type: ignore[attr-defined, no-untyped-call]
                ).combine_chunks()
                self._tables[etype] = table
                self._id_index[etype] = {
                    int(eid): i
                    for i, eid in enumerate(table.column("id").to_pylist())
                }
        elif path.is_file():
            if element_type is None:
                raise ValueError(
                    "single-file GeoParquetClient requires element_type — "
                    "individual parquet files have no 'type' column"
                )
            dataset = ds.dataset(str(path), format="parquet")  # type: ignore[no-untyped-call]
            self._single_type = element_type
            table = dataset.to_table(columns=list(_BASE_COLUMNS)).combine_chunks()
            self._tables = {element_type: table}
            self._id_index = {
                element_type: {
                    int(eid): i
                    for i, eid in enumerate(table.column("id").to_pylist())
                }
            }
        else:
            raise FileNotFoundError(f"GeoParquet source not found: {path}")
        self._source = path

    def __enter__(self) -> GeoParquetClient:
        return self

    def __exit__(self, *_: object) -> None:
        # pyarrow.dataset holds no resources requiring explicit cleanup.
        return None

    def get_element_and_children(
        self, element_type: ElementType, element_id: int
    ) -> tuple[OsmElement | None, list[OsmElement]]:
        root = self._fetch_one(element_type, element_id)
        if root is None:
            return None, []
        if element_type is ElementType.NODE:
            return root, []
        return root, self._descend(root)

    def _fetch_one(
        self, element_type: ElementType, element_id: int
    ) -> OsmElement | None:
        elements = self._fetch_many({(element_type, element_id)})
        return elements.get((element_type, element_id))

    def _descend(self, root: OsmElement) -> list[OsmElement]:
        """BFS through child refs, one batched in-memory lookup per level."""
        visited: set[tuple[ElementType, int]] = {
            (root.element_type, root.element_id)
        }
        out: list[OsmElement] = []
        frontier: set[tuple[ElementType, int]] = {
            ref for ref in root.member_refs if ref not in visited
        }
        while frontier:
            fetched = self._fetch_many(frontier)
            visited.update(frontier)
            next_frontier: set[tuple[ElementType, int]] = set()
            for ref in frontier:
                elem = fetched.get(ref)
                if elem is None:
                    # Mirror the Overpass/Fake clients: unresolved refs drop silently.
                    continue
                out.append(elem)
                for child_ref in elem.member_refs:
                    if child_ref not in visited:
                        next_frontier.add(child_ref)
            frontier = next_frontier
        return out

    def _fetch_many(
        self, refs: set[tuple[ElementType, int]]
    ) -> dict[tuple[ElementType, int], OsmElement]:
        if not refs:
            return {}

        if self._single_type is not None:
            for t, _ in refs:
                if t is not self._single_type:
                    raise ValueError(
                        f"single-file dataset only contains "
                        f"{self._single_type.value} elements; cannot fetch {t.value}"
                    )

        by_type: dict[ElementType, list[int]] = {}
        for etype, eid in refs:
            by_type.setdefault(etype, []).append(eid)

        out: dict[tuple[ElementType, int], OsmElement] = {}
        for etype, ids in by_type.items():
            table = self._tables.get(etype)
            index = self._id_index.get(etype)
            if table is None or index is None:
                continue
            # Missing ids drop silently — mirrors the Overpass/Fake clients' behavior on unresolved refs.
            row_indices = [index[eid] for eid in ids if eid in index]
            if not row_indices:
                continue
            sub = table.take(row_indices)
            out.update(self._table_to_elements(sub, force_type=etype))
        return out

    @staticmethod
    def _table_to_elements(
        table: pa.Table, *, force_type: ElementType | None = None
    ) -> dict[tuple[ElementType, int], OsmElement]:
        out: dict[tuple[ElementType, int], OsmElement] = {}
        if table.num_rows == 0:
            return out
        type_col = table.column("type") if "type" in table.column_names else None
        for i in range(table.num_rows):
            etype = (
                force_type
                if force_type is not None
                else _TYPE_FROM_PARTITION[str(type_col[i].as_py())]  # type: ignore[index]
            )
            elem = _row_to_element(table, i, etype)
            out[(elem.element_type, elem.element_id)] = elem
        return out


def _row_to_element(
    table: pa.Table, i: int, element_type: ElementType
) -> OsmElement:
    element_id = int(table.column("id")[i].as_py())
    version = int(table.column("version")[i].as_py())
    timestamp = _ensure_utc(table.column("timestamp")[i].as_py())
    visible_raw = table.column("visible")[i].as_py()
    visible = True if visible_raw is None else bool(visible_raw)
    tags = _tags_from_arrow(table.column("tags")[i].as_py())
    member_refs = _member_refs_from_row(table, i, element_type)
    return OsmElement(
        element_type=element_type,
        element_id=element_id,
        version=version,
        timestamp=timestamp,
        visible=visible,
        tags=tags,
        member_refs=member_refs,
    )


def _ensure_utc(value: Any) -> datetime:
    if not isinstance(value, datetime):
        raise ValueError(
            f"timestamp column had unexpected type {type(value).__name__}"
        )
    if value.tzinfo is None:
        # osm-pbf-parquet stores wall-clock UTC without a tz annotation.
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _tags_from_arrow(raw: Any) -> dict[str, str]:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return {str(k): str(v) for k, v in raw.items() if v is not None}
    if isinstance(raw, Iterable):
        out: dict[str, str] = {}
        for entry in raw:
            if isinstance(entry, tuple) and len(entry) == 2:
                k, v = entry
                if k is None or v is None:
                    continue
                out[str(k)] = str(v)
        return out
    return {}


def _member_refs_from_row(
    table: pa.Table, i: int, element_type: ElementType
) -> tuple[tuple[ElementType, int], ...]:
    if element_type is ElementType.NODE:
        return ()
    if element_type is ElementType.WAY:
        nds = table.column("nds")[i].as_py() or []
        refs: list[tuple[ElementType, int]] = []
        for entry in nds:
            if isinstance(entry, dict):
                ref = entry.get("ref")
                if isinstance(ref, int):
                    refs.append((ElementType.NODE, ref))
        return tuple(refs)
    members = table.column("members")[i].as_py() or []
    out: list[tuple[ElementType, int]] = []
    for m in members:
        if not isinstance(m, dict):
            continue
        mtype = m.get("type")
        mref = m.get("ref")
        if not isinstance(mtype, str) or not isinstance(mref, int):
            continue
        try:
            out.append((ElementType(mtype), mref))
        except ValueError:
            continue
    return tuple(out)
