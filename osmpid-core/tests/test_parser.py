"""Parser & serializer tests for ``osmpid_core.parser``.

Covers:

* Round-trip of the four SPECS §3.3 canonical examples.
* Per-component happy paths (element type / id / version / timestamp / tags).
* Negative tests covering every error branch documented in the grammar.
* Property-based round-tripping via Hypothesis.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from osmpid_core import (
    ElementType,
    MalformedOsmpidError,
    PersistentId,
    Tag,
    parse,
    serialize,
)

# ---------------------------------------------------------------------------
# Canonical examples — must round-trip exactly.
# ---------------------------------------------------------------------------

SPECS_EXAMPLES = [
    "node/2641352539@7",
    "node/2641352539@7?amenity=bar&building&name=key%61value",
    "way/99887766@12;2026-03-10T08:00:00Z?amenity",
    "relation/445566@3;2026-03-01T14:30:00Z",
]


class TestSpecsExamples:
    @pytest.mark.parametrize("example", SPECS_EXAMPLES)
    def test_examples_parse(self, example: str) -> None:
        pid = parse(example)
        assert isinstance(pid, PersistentId)

    @pytest.mark.parametrize("example", SPECS_EXAMPLES)
    def test_examples_roundtrip(self, example: str) -> None:
        pid = parse(example)
        # SPECS example 2 uses %61 (== 'a') which decodes to 'keyavalue' and
        # would re-encode as plain "keyavalue" — so serialize(parse(s)) need
        # not be byte-identical for percent-encoded forms. Instead we check
        # that the value is preserved structurally.
        if "%" in example:
            re_parsed = parse(serialize(pid))
            assert re_parsed == pid
        else:
            assert serialize(pid) == example

    def test_example_1_structure(self) -> None:
        pid = parse("node/2641352539@7")
        assert pid == PersistentId(
            element_type=ElementType.NODE,
            element_id=2641352539,
            element_version=7,
        )

    def test_example_2_structure(self) -> None:
        pid = parse("node/2641352539@7?amenity=bar&building&name=key%61value")
        assert pid.element_type is ElementType.NODE
        assert pid.element_id == 2641352539
        assert pid.element_version == 7
        assert pid.latest_child_timestamp is None
        assert pid.tags == (
            Tag("amenity", "bar"),
            Tag("building"),
            Tag("name", "keyavalue"),
        )

    def test_example_3_structure(self) -> None:
        pid = parse("way/99887766@12;2026-03-10T08:00:00Z?amenity")
        assert pid.element_type is ElementType.WAY
        assert pid.element_id == 99887766
        assert pid.element_version == 12
        assert pid.latest_child_timestamp == datetime(
            2026, 3, 10, 8, 0, 0, tzinfo=UTC
        )
        assert pid.tags == (Tag("amenity"),)

    def test_example_4_structure(self) -> None:
        pid = parse("relation/445566@3;2026-03-01T14:30:00Z")
        assert pid.element_type is ElementType.RELATION
        assert pid.element_id == 445566
        assert pid.element_version == 3
        assert pid.latest_child_timestamp == datetime(
            2026, 3, 1, 14, 30, 0, tzinfo=UTC
        )
        assert pid.tags == ()


# ---------------------------------------------------------------------------
# Component happy paths
# ---------------------------------------------------------------------------


class TestComponentParsing:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("node/1@1", ElementType.NODE),
            ("way/1@1", ElementType.WAY),
            ("relation/1@1", ElementType.RELATION),
        ],
    )
    def test_each_element_type(self, text: str, expected: ElementType) -> None:
        assert parse(text).element_type is expected

    def test_large_id_and_version(self) -> None:
        pid = parse("way/9999999999@9999")
        assert pid.element_id == 9999999999
        assert pid.element_version == 9999

    def test_empty_tag_value(self) -> None:
        pid = parse("node/1@1?key=")
        assert pid.tags == (Tag("key", ""),)

    def test_tag_with_url_encoded_key(self) -> None:
        pid = parse("node/1@1?addr%3Acity=Zurich")
        assert pid.tags == (Tag("addr:city", "Zurich"),)

    def test_multiple_tags_preserve_order(self) -> None:
        pid = parse("node/1@1?z=1&a=2&m=3")
        assert pid.tags == (Tag("z", "1"), Tag("a", "2"), Tag("m", "3"))

    def test_timestamp_without_tags(self) -> None:
        pid = parse("way/1@1;2026-01-01T00:00:00Z")
        assert pid.latest_child_timestamp == datetime(2026, 1, 1, tzinfo=UTC)
        assert pid.tags == ()

    def test_tags_without_timestamp(self) -> None:
        pid = parse("node/1@1?amenity=bar")
        assert pid.latest_child_timestamp is None
        assert pid.tags == (Tag("amenity", "bar"),)


# ---------------------------------------------------------------------------
# Negative cases
# ---------------------------------------------------------------------------


class TestMalformed:
    def test_empty_string(self) -> None:
        with pytest.raises(MalformedOsmpidError):
            parse("")

    def test_non_string_input(self) -> None:
        with pytest.raises(MalformedOsmpidError):
            parse(12345)  # type: ignore[arg-type]

    def test_whitespace_inside(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="whitespace"):
            parse("node/1 @1")

    def test_trailing_newline(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="whitespace"):
            parse("node/1@1\n")

    def test_missing_slash(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="missing '/'"):
            parse("node1@1")

    def test_missing_at(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="missing '@'"):
            parse("node/1")

    def test_unknown_element_type(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_type"):
            parse("building/1@1")

    def test_uppercase_element_type(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_type"):
            parse("Node/1@1")

    def test_empty_element_type(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_type"):
            parse("/1@1")

    def test_id_with_leading_zero(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_id"):
            parse("node/01@1")

    def test_id_zero(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_id"):
            parse("node/0@1")

    def test_id_negative(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_id"):
            parse("node/-5@1")

    def test_id_non_numeric(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_id"):
            parse("node/abc@1")

    def test_id_empty(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_id"):
            parse("node/@1")

    def test_version_zero(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_version"):
            parse("node/1@0")

    def test_version_negative(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_version"):
            parse("node/1@-3")

    def test_version_empty(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_version"):
            parse("node/1@")

    def test_version_leading_zero(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="element_version"):
            parse("node/1@01")

    def test_timestamp_without_z(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="timestamp"):
            parse("way/1@1;2026-01-01T00:00:00")

    def test_timestamp_with_offset(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="timestamp"):
            parse("way/1@1;2026-01-01T00:00:00+00:00")

    def test_timestamp_fractional_seconds(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="timestamp"):
            parse("way/1@1;2026-01-01T00:00:00.123Z")

    def test_timestamp_bad_calendar_month(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="timestamp"):
            parse("way/1@1;2026-13-01T00:00:00Z")

    def test_timestamp_bad_calendar_day(self) -> None:
        # Feb 30 — passes regex but fails datetime construction.
        with pytest.raises(MalformedOsmpidError, match="calendar"):
            parse("way/1@1;2026-02-30T00:00:00Z")

    def test_timestamp_empty(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="timestamp"):
            parse("way/1@1;")

    def test_timestamp_on_node_rejected(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="nodes have no children"):
            parse("node/1@1;2026-01-01T00:00:00Z")

    def test_timestamp_on_node_with_tags_rejected(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="nodes have no children"):
            parse("node/1@1;2026-01-01T00:00:00Z?amenity=bar")

    def test_tag_section_empty(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="tag list"):
            parse("node/1@1?")

    def test_duplicate_tag_keys(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="duplicate"):
            parse("node/1@1?amenity=bar&amenity=cafe")

    def test_duplicate_after_url_decode(self) -> None:
        # 'amenity' and 'ameni%74y' (where %74 == 't') decode to the same key.
        with pytest.raises(MalformedOsmpidError, match="duplicate"):
            parse("node/1@1?amenity=bar&ameni%74y=cafe")

    def test_empty_tag_entry(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="empty tag entry"):
            parse("node/1@1?amenity&&building")

    def test_empty_tag_key(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="tag key"):
            parse("node/1@1?=value")

    def test_invalid_chars_in_tag_key(self) -> None:
        # '<' is outside the URL-encoded unreserved set and is not whitespace,
        # so the failure must surface as a tag-key error (not a whitespace error).
        with pytest.raises(MalformedOsmpidError, match="tag key"):
            parse("node/1@1?bad<key=v")

    def test_bad_percent_encoding_in_key(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="tag key"):
            parse("node/1@1?bad%ZZkey=v")

    def test_bad_percent_encoding_in_value(self) -> None:
        with pytest.raises(MalformedOsmpidError, match="tag value"):
            parse("node/1@1?key=bad%ZZvalue")


# ---------------------------------------------------------------------------
# Serializer-specific tests
# ---------------------------------------------------------------------------


class TestSerialize:
    def test_serialize_minimal(self) -> None:
        pid = PersistentId(ElementType.NODE, 1, 1)
        assert serialize(pid) == "node/1@1"

    def test_serialize_with_timestamp(self) -> None:
        ts = datetime(2026, 3, 10, 8, 0, 0, tzinfo=UTC)
        pid = PersistentId(ElementType.WAY, 99887766, 12, latest_child_timestamp=ts)
        assert serialize(pid) == "way/99887766@12;2026-03-10T08:00:00Z"

    def test_serialize_with_tags(self) -> None:
        pid = PersistentId(
            ElementType.NODE,
            1,
            1,
            tags=(Tag("amenity", "bar"), Tag("building")),
        )
        assert serialize(pid) == "node/1@1?amenity=bar&building"

    def test_serialize_encodes_special_chars_in_value(self) -> None:
        pid = PersistentId(
            ElementType.NODE,
            1,
            1,
            tags=(Tag("name", "Cafe Zürich"),),
        )
        s = serialize(pid)
        # Round-trip is the proof that the encoding is grammar-compliant.
        assert parse(s) == pid

    def test_serialize_keeps_colon_in_key(self) -> None:
        pid = PersistentId(
            ElementType.NODE,
            1,
            1,
            tags=(Tag("addr:city", "Zurich"),),
        )
        s = serialize(pid)
        assert "addr:city" in s
        assert parse(s) == pid

    def test_serialize_rejects_non_pid(self) -> None:
        with pytest.raises(TypeError):
            serialize("node/1@1")  # type: ignore[arg-type]

    def test_serialize_normalizes_to_utc(self) -> None:
        # A UTC-equivalent tz with non-UTC tzinfo would be rejected by the
        # model. Here we only need to confirm UTC datetimes serialize as Z.
        ts = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)
        pid = PersistentId(ElementType.WAY, 1, 1, latest_child_timestamp=ts)
        assert serialize(pid).endswith("Z")


# ---------------------------------------------------------------------------
# Property-based round-trip tests
# ---------------------------------------------------------------------------

# Strategy for a *decoded* tag key: at least one printable, non-space char.
# We restrict to a safe character set to avoid Hypothesis chasing surrogates.
_KEY_ALPHABET = st.characters(
    min_codepoint=0x21,
    max_codepoint=0x7E,
    blacklist_characters=" \t\n\r",
)
_VALUE_ALPHABET = _KEY_ALPHABET

_tag_strategy = st.builds(
    Tag,
    key=st.text(_KEY_ALPHABET, min_size=1, max_size=8),
    value=st.one_of(st.none(), st.text(_VALUE_ALPHABET, min_size=0, max_size=8)),
)


def _unique_tags(tags: list[Tag]) -> tuple[Tag, ...]:
    """Deduplicate by key, preserving order of first occurrence."""
    seen: set[str] = set()
    out: list[Tag] = []
    for t in tags:
        if t.key not in seen:
            seen.add(t.key)
            out.append(t)
    return tuple(out)


_timestamp_strategy = st.datetimes(
    min_value=datetime(1970, 1, 1, 0, 0, 0),
    max_value=datetime(2099, 12, 31, 23, 59, 59),
).map(lambda dt: dt.replace(microsecond=0, tzinfo=UTC))


@st.composite
def _persistent_id_strategy(draw: st.DrawFn) -> PersistentId:
    element_type = draw(st.sampled_from(list(ElementType)))
    # Nodes have no children, so the model rejects a non-None timestamp on
    # them — keep the strategy in sync with that invariant.
    ts_strategy = (
        st.none()
        if element_type is ElementType.NODE
        else st.one_of(st.none(), _timestamp_strategy)
    )
    return PersistentId(
        element_type=element_type,
        element_id=draw(st.integers(min_value=1, max_value=2**63 - 1)),
        element_version=draw(st.integers(min_value=1, max_value=10_000)),
        latest_child_timestamp=draw(ts_strategy),
        tags=draw(st.lists(_tag_strategy, min_size=0, max_size=6).map(_unique_tags)),
    )


class TestPropertyRoundTrip:
    @settings(
        max_examples=200,
        suppress_health_check=[HealthCheck.too_slow],
        deadline=None,
    )
    @given(pid=_persistent_id_strategy())
    def test_roundtrip(self, pid: PersistentId) -> None:
        s = serialize(pid)
        re_parsed = parse(s)
        assert re_parsed == pid

    @settings(max_examples=100, deadline=None)
    @given(pid=_persistent_id_strategy())
    def test_serialize_then_parse_is_idempotent(self, pid: PersistentId) -> None:
        s1 = serialize(pid)
        s2 = serialize(parse(s1))
        assert s1 == s2
