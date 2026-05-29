"""Tests for :class:`osmpid_core.osm_client.geoparquet.GeoParquetClient`.

Builds a tiny synthetic ``osm-pbf-parquet``-shaped Hive-partitioned dataset in
``tmp_path`` so the test is hermetic — no dependency on a checked-in extract.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")

from osmpid_core import ElementType, GeoParquetClient  # noqa: E402

_SCHEMA = pa.schema(
    [
        pa.field("id", pa.int64(), nullable=False),
        pa.field("tags", pa.map_(pa.string(), pa.string())),
        pa.field("lat", pa.float64()),
        pa.field("lon", pa.float64()),
        pa.field("nds", pa.list_(pa.struct([pa.field("ref", pa.int64())]))),
        pa.field(
            "members",
            pa.list_(
                pa.struct(
                    [
                        pa.field("type", pa.string()),
                        pa.field("ref", pa.int64()),
                        pa.field("role", pa.string()),
                    ]
                )
            ),
        ),
        pa.field("changeset", pa.int64()),
        pa.field("timestamp", pa.timestamp("ms")),
        pa.field("uid", pa.int32()),
        pa.field("user", pa.string()),
        pa.field("version", pa.int32()),
        pa.field("visible", pa.bool_()),
    ]
)


def _ts(year: int) -> datetime:
    return datetime(year, 1, 1, 0, 0, 0)


def _row(
    *,
    eid: int,
    version: int,
    year: int = 2024,
    tags: dict[str, str] | None = None,
    nds: list[int] | None = None,
    members: list[tuple[str, int, str]] | None = None,
    visible: bool = True,
) -> dict[str, object]:
    return {
        "id": eid,
        "tags": list((tags or {}).items()),
        "lat": None,
        "lon": None,
        "nds": [{"ref": n} for n in (nds or [])],
        "members": [
            {"type": t, "ref": r, "role": role} for (t, r, role) in (members or [])
        ],
        "changeset": 1,
        "timestamp": _ts(year),
        "uid": 1,
        "user": "u",
        "version": version,
        "visible": visible,
    }


def _write(path: Path, partition: str, rows: list[dict[str, object]]) -> None:
    target = path / f"type={partition}"
    target.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows, schema=_SCHEMA)
    pq.write_table(table, target / f"{partition}_0000.parquet")


@pytest.fixture()
def dataset_root(tmp_path: Path) -> Path:
    """Tiny self-contained dataset: way 100 has nodes 1,2; relation 200 wraps way 100 + node 3."""
    root = tmp_path / "parquet"

    _write(
        root,
        "node",
        [
            _row(eid=1, version=2, tags={"name": "n1"}),
            _row(eid=2, version=1),
            _row(eid=3, version=1, tags={"role": "standalone"}),
        ],
    )
    _write(
        root,
        "way",
        [_row(eid=100, version=4, tags={"highway": "track"}, nds=[1, 2])],
    )
    _write(
        root,
        "relation",
        [
            _row(
                eid=200,
                version=3,
                tags={"type": "route"},
                members=[("way", 100, "outer"), ("node", 3, "via")],
            )
        ],
    )
    return root


def test_get_node_no_children(dataset_root: Path) -> None:
    client = GeoParquetClient(dataset_root)
    root, kids = client.get_element_and_children(ElementType.NODE, 1)
    assert root is not None
    assert root.element_type is ElementType.NODE
    assert root.element_id == 1
    assert root.version == 2
    assert root.tags == {"name": "n1"}
    assert root.timestamp.tzinfo == UTC
    assert kids == []


def test_get_way_fetches_node_children(dataset_root: Path) -> None:
    client = GeoParquetClient(dataset_root)
    root, kids = client.get_element_and_children(ElementType.WAY, 100)
    assert root is not None
    assert root.element_id == 100
    assert root.member_refs == ((ElementType.NODE, 1), (ElementType.NODE, 2))
    assert {(c.element_type, c.element_id) for c in kids} == {
        (ElementType.NODE, 1),
        (ElementType.NODE, 2),
    }


def test_get_relation_recursively_descends(dataset_root: Path) -> None:
    client = GeoParquetClient(dataset_root)
    root, kids = client.get_element_and_children(ElementType.RELATION, 200)
    assert root is not None
    keys = {(c.element_type, c.element_id) for c in kids}
    # Way 100 + its two node members + the directly-referenced node 3.
    assert keys == {
        (ElementType.WAY, 100),
        (ElementType.NODE, 1),
        (ElementType.NODE, 2),
        (ElementType.NODE, 3),
    }


def test_missing_element_returns_none(dataset_root: Path) -> None:
    client = GeoParquetClient(dataset_root)
    root, kids = client.get_element_and_children(ElementType.NODE, 9_999_999)
    assert root is None
    assert kids == []


def test_unresolved_child_ref_is_silently_dropped(tmp_path: Path) -> None:
    """Mirror Overpass/Fake: missing referenced children don't blow up the root."""
    root_path = tmp_path / "parquet"
    _write(root_path, "node", [_row(eid=1, version=1)])
    _write(
        root_path,
        "way",
        [_row(eid=500, version=1, nds=[1, 42])],  # 42 doesn't exist
    )
    _write(root_path, "relation", [])

    client = GeoParquetClient(root_path)
    root, kids = client.get_element_and_children(ElementType.WAY, 500)
    assert root is not None
    assert root.member_refs == ((ElementType.NODE, 1), (ElementType.NODE, 42))
    assert [(c.element_type, c.element_id) for c in kids] == [(ElementType.NODE, 1)]


def test_single_file_mode_requires_element_type(tmp_path: Path) -> None:
    p = tmp_path / "nodes.parquet"
    table = pa.Table.from_pylist([_row(eid=1, version=1)], schema=_SCHEMA)
    pq.write_table(table, p)

    with pytest.raises(ValueError, match="element_type"):
        GeoParquetClient(p)

    client = GeoParquetClient(p, element_type=ElementType.NODE)
    root, kids = client.get_element_and_children(ElementType.NODE, 1)
    assert root is not None
    assert kids == []


def test_missing_source_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        GeoParquetClient(tmp_path / "does-not-exist")
