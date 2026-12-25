"""Tests for `parse` and the ordinate parsers."""

from __future__ import annotations

import sys
import time

import lark
import pytest

from true_wkt.model import (
    Dim,
    Geometry,
    GeometryCollection,
    LineString,
    ModelFault,
    MultiLineString,
    MultiPoint,
    MultiPolygon,
    Point,
    Polygon,
    SyntaxFault,
)
from true_wkt.ordinates import decimal, decimal_or_non_finite
from true_wkt.parse import (
    _GRAMMAR,  # pyright: ignore[reportPrivateUsage]
    parse,
)


@pytest.mark.parametrize(
    ("wkt", "expected"),
    [
        ("point m (1 2 3)", Point(Dim.XYM, (1, 2, 3))),
        ("linestring m (1 2 3, 4 5 6)", LineString(Dim.XYM, ((1, 2, 3), (4, 5, 6)))),
        (
            "polygon m ((1 2 3, 4 5 6), (7 8 9, 1 1 1))",
            Polygon(Dim.XYM, (((1, 2, 3), (4, 5, 6)), ((7, 8, 9), (1, 1, 1)))),
        ),
        (
            "multipoint m ((1 2 3), (4 5 6))",
            MultiPoint(Dim.XYM, ((1, 2, 3), (4, 5, 6))),
        ),
        (
            "multilinestring m ((1 2 3, 4 5 6), (7 8 9, 1 1 1))",
            MultiLineString(Dim.XYM, (((1, 2, 3), (4, 5, 6)), ((7, 8, 9), (1, 1, 1)))),
        ),
        (
            "multipolygon m (((1 2 3), (4 5 6)), ((7 8 9)))",
            MultiPolygon(Dim.XYM, ((((1, 2, 3),), ((4, 5, 6),)), (((7, 8, 9),),))),
        ),
        (
            "geometrycollection m (point m empty, point m (1 2 3))",
            GeometryCollection(
                Dim.XYM, (Point(Dim.XYM, None), Point(Dim.XYM, (1, 2, 3)))
            ),
        ),
        ("geometrycollection m empty", GeometryCollection(Dim.XYM, ())),
        (
            "geometrycollection(point(1 2 3))",
            GeometryCollection(Dim.XYZ, (Point(Dim.XYZ, (1, 2, 3)),)),
        ),
    ],
    ids=[
        "point",
        "linestring",
        "polygon",
        "multipoint",
        "multilinestring",
        "multipolygon",
        "geometrycollection",
        "empty-geometrycollection",
        "untagged-geometrycollection",
    ],
)
def test_reads_the_whole_geometry(wkt: str, expected: Geometry) -> None:
    """The geometry has the text's type, dimension, and every part in order.

    Checking only the type would miss a lost part, e.g., a polygon without its hole.
    """
    assert parse(wkt) == expected


@pytest.mark.parametrize(
    "keyword",
    [
        "POINT",
        "LINESTRING",
        "POLYGON",
        "MULTIPOINT",
        "MULTILINESTRING",
        "MULTIPOLYGON",
        "GEOMETRYCOLLECTION",
    ],
)
@pytest.mark.parametrize("tag", ["", " Z", " M", " ZM"])
def test_parses_empty_in_every_type_and_tag(keyword: str, tag: str) -> None:
    """Every type and tag has an empty form, so none of them refuses `EMPTY`."""
    assert not isinstance(parse(f"{keyword}{tag} EMPTY"), SyntaxFault | ModelFault)


@pytest.mark.parametrize(
    ("wkt", "expected"),
    [
        ("POINT(0 0)", Dim.XY),
        ("POINT Z (0 0 5)", Dim.XYZ),
        ("POINT M (0 0 9)", Dim.XYM),
        ("POINT ZM (0 0 5 9)", Dim.XYZM),
        ("POINT(0 0 5)", Dim.XYZ),
        ("POINT(0 0 5 9)", Dim.XYZM),
        ("pointz(0 0 5)", Dim.XYZ),
    ],
    ids=[
        "bare",
        "tagged-z",
        "tagged-m",
        "tagged-zm",
        "untagged-3",
        "untagged-4",
        "no-space-tag",
    ],
)
def test_reads_dimensionality_from_the_tag_then_the_count(
    wkt: str, expected: Dim
) -> None:
    """The tag decides the dimension, and the ordinate count does without a tag."""
    parsed = parse(wkt)

    assert isinstance(parsed, Point)
    assert parsed.dim is expected


def test_measure_is_not_confused_with_a_vertical_ordinate() -> None:
    """`M` and `Z` differ in `dim`, so a caller does not read a time as a height."""
    measured = parse("LINESTRING M (0 0 100, 1 1 200)")
    vertical = parse("LINESTRING Z (0 0 100, 1 1 200)")

    assert isinstance(measured, LineString)
    assert isinstance(vertical, LineString)
    assert (measured.dim, vertical.dim) == (Dim.XYM, Dim.XYZ)


@pytest.mark.parametrize(
    "wkt",
    ["MULTIPOINT((0 0), (1 1))", "MULTIPOINT(0 0, 1 1)"],
    ids=["parenthesized", "bare"],
)
def test_accepts_both_multipoint_forms(wkt: str) -> None:
    """Both forms give the same positions, so the form does not matter to a caller."""
    parsed = parse(wkt)

    assert isinstance(parsed, MultiPoint)
    assert parsed.coordinates == ((0.0, 0.0), (1.0, 1.0))


@pytest.mark.parametrize(
    "wkt",
    ["MULTIPOINT((0 0), 1 1)", "MULTIPOINT(0 0, (1 1))"],
    ids=["paren-then-bare", "bare-then-paren"],
)
def test_rejects_a_multipoint_that_mixes_forms(wkt: str) -> None:
    """A list uses one form throughout, so a mixture is refused rather than guessed."""
    assert isinstance(parse(wkt), SyntaxFault)


@pytest.mark.parametrize(
    ("wkt", "fragment"),
    [
        ("MULTIPOINT(0 0, 1 1 1)", "every coordinate must carry 2"),
        ("LINESTRING M (0 0 100, 1 1)", "every coordinate must carry 3"),
        ("POLYGON((0 0, 1 0, 1 1 1, 0 0))", "every coordinate must carry 2"),
        ("GEOMETRYCOLLECTION(POINT(0 0), POINT Z (1 1 1))", "every member must share"),
        ("POLYGON((0 0, 1 1), (0 0, 1 1 1))", "every coordinate must carry 2"),
        ("MULTILINESTRING((0 0, 1 1), (0 0, 1 1 1))", "every coordinate must carry 2"),
        ("MULTIPOLYGON(((0 0, 1 1), (0 0, 1 1 1)))", "every coordinate must carry 2"),
        ("GEOMETRYCOLLECTION(LINESTRING(0 0, 1 1 1))", "every coordinate must carry 2"),
    ],
    ids=[
        "multipoint",
        "tagged-linestring",
        "polygon-ring",
        "collection-member",
        "polygon-last-ring",
        "multilinestring-last-line",
        "multipolygon-last-ring",
        "inside-collection-member",
    ],
)
def test_requires_one_dimensionality_throughout(wkt: str, fragment: str) -> None:
    """A geometry with mixed dimensions gets a fault, not coordinates of two lengths."""
    parsed = parse(wkt)

    assert isinstance(parsed, ModelFault)
    assert fragment in parsed.detail


@pytest.mark.parametrize(
    ("token", "fragment"),
    [
        ("nan", "finite"),
        ("-Infinity", "finite"),
        ("1_000", "digit separators"),
        ("٢", "ASCII digits"),
        ("abc", "must be a number"),
    ],
    ids=["nan", "infinity", "separator", "non-ascii-digit", "letters"],
)
def test_explains_what_is_wrong_with_an_ordinate(token: str, fragment: str) -> None:
    """A fault quotes the whole ordinate and gives the most specific explanation."""
    parsed = parse(f"POINT({token} 0)")

    assert isinstance(parsed, SyntaxFault)
    assert parsed.token == token
    assert fragment in parsed.detail


def test_the_ordinate_parser_decides_whether_nan_is_read() -> None:
    """The parser that the caller passes decides whether `"nan"` is an ordinate."""
    assert isinstance(parse("POINT(nan 0)", parse_ordinate=decimal), SyntaxFault)
    assert isinstance(
        parse("POINT(nan 0)", parse_ordinate=decimal_or_non_finite), Point
    )


def test_an_overflowing_literal_becomes_infinity() -> None:
    """The text is well formed, so the parser leaves judging its value to the caller."""
    parsed = parse("POINT(1e400 0)")

    assert isinstance(parsed, Point)
    assert parsed.coordinate == (float("inf"), 0.0)


@pytest.mark.parametrize(
    ("wkt", "column"),
    [("POINT(0", 7), ("POINT(0 0)junk", 11), ("TRIANGLE(0 0)", 1)],
    ids=["unfinished", "trailing", "unknown-keyword"],
)
def test_locates_a_syntax_fault(wkt: str, column: int) -> None:
    """The column points at the fault, so whoever wrote the text can find it."""
    parsed = parse(wkt)

    assert isinstance(parsed, SyntaxFault)
    assert parsed.column == column


def test_does_not_mistake_text_for_the_end_of_the_text() -> None:
    """A fault quotes `$END`, lark's name for the end, when the text contains it."""
    parsed = parse("POINT(0 0) $END")

    assert isinstance(parsed, SyntaxFault)
    assert (parsed.column, parsed.token) == (12, "$END")


@pytest.mark.skipif(
    lark.__version__ in {"1.1.3", "1.1.4", "1.1.5"},
    reason="lark before 1.1.6 does not have the strict mode",
)
def test_no_two_grammar_rules_compete_for_the_same_text() -> None:
    """Strict mode refuses two rules that match the same text.

    Without it, lark picks one of the rules without saying so, and a text could be read
    in a way that nobody chose.
    """
    lark.Lark(_GRAMMAR, start="geometry", parser="lalr", strict=True)


def test_nests_collections() -> None:
    """A collection keeps its members' own structure rather than flattening it."""
    parsed = parse("GEOMETRYCOLLECTION(POINT(0 0), GEOMETRYCOLLECTION(POINT(1 1)))")

    assert isinstance(parsed, GeometryCollection)
    assert isinstance(parsed.geometries[1], GeometryCollection)


@pytest.mark.parametrize(
    ("start", "repeated", "end"),
    [("MULTIPOINT(", "0 0 , ", "X)"), ("POINT(", "1111", "x 0)")],
    ids=["many-ordinates", "one-long-ordinate"],
)
def test_rejects_a_long_malformed_value_in_linear_time(
    start: str, repeated: str, end: str
) -> None:
    """Refusing text takes time linear in its length, however malformed it is.

    The text may come from an untrusted source, so a refusal that took quadratic time
    would let one long text tie up the process.
    """
    # The first parse also builds the parser, which would make the short text look slow.
    parse("POINT(0 0)")
    elapsed: list[float] = []

    for count in (500, 5000):
        wkt = start + repeated * count + end
        began = time.perf_counter()
        parse(wkt)
        elapsed.append(time.perf_counter() - began)

    # The second text is 10 times as long, so it takes about 10 times as long to refuse
    # in linear time, and about 100 times in quadratic time. 40 is between the two, with
    # room for timing noise.
    assert elapsed[1] < elapsed[0] * 40, "rejection is not scaling linearly"
    assert elapsed[1] < 2.0


@pytest.mark.parametrize(
    "wkt",
    [
        "TRIANGLE((0 0, 1 0, 1 1, 0 0))",
        "POLYHEDRALSURFACE Z (((0 0 0, 0 0 1, 0 1 1, 0 0 0)))",
        "TIN Z (((0 0 0, 0 0 1, 0 1 1, 0 0 0)))",
    ],
    ids=["triangle", "polyhedralsurface", "tin"],
)
def test_refuses_the_standard_types_that_it_does_not_read(wkt: str) -> None:
    """The parser refuses three types that the standard defines.

    When this fails because the parser reads one of them, remove that type here, and
    update `README.md`, `docs/conformance.md`, and the docstring of `Geometry`.
    """
    assert isinstance(parse(wkt), SyntaxFault)


@pytest.mark.parametrize(
    ("wkt", "why"),
    [
        ("POINT(1,5 2,5)", "a comma decimal point cannot be told from a separator"),
        ("MULTIPOINT(EMPTY, (1 1))", "refusing an empty member is a known defect"),
    ],
    ids=["comma-decimal", "empty-member"],
)
def test_refuses_text_the_bnf_admits(wkt: str, why: str) -> None:
    """The parser refuses some text that the standard's grammar accepts.

    `why` gives the reason in short, and `docs/conformance.md` gives it in full.
    """
    assert isinstance(parse(wkt), SyntaxFault | ModelFault), why


@pytest.mark.parametrize(
    ("wkt", "ordinates"),
    [("POINT(123)", 1), ("POINT(1234)", 1), ("POINT(1 2 3 4 5)", 5)],
    ids=["three-digits", "four-digits", "five-ordinates"],
)
def test_a_digit_run_is_one_token_not_two_ordinates(wkt: str, ordinates: int) -> None:
    """A run of digits is one ordinate, so `POINT(123)` is refused rather than guessed.

    The standard does not say how to split text into tokens. Read literally, it lets a
    run of digits split anywhere, so `POINT(123)` could mean `(1, 23)` or `(12, 3)`.
    """
    parsed = parse(wkt)

    assert isinstance(parsed, ModelFault)
    assert f"carries {ordinates}" in parsed.detail


@pytest.mark.parametrize(
    "wkt",
    [
        "POINT(10 10)",
        "LineString ( 10 10, 20 20, 30 40)",
        "MULTIPOINT((10 10), (20 20))",
    ],
    ids=["point", "linestring", "multipoint"],
)
def test_parses_the_standards_own_examples(wkt: str) -> None:
    """The parser reads examples from Table 6 of the standard.

    Read literally, the standard's productions do not allow whitespace in a geometry,
    so they refuse these examples.
    """
    assert not isinstance(parse(wkt), SyntaxFault | ModelFault)


def test_only_a_delimiter_separates_two_ordinates() -> None:
    """A sign does not separate two ordinates, so `1-2` is one bad ordinate, not two.

    Otherwise, whether two ordinates need whitespace between them would depend on
    whether the second one starts with a sign.
    """
    for wkt in ("POINT(123)", "POINT(1-2)"):
        assert isinstance(parse(wkt), SyntaxFault | ModelFault), wkt


def test_a_bad_ordinate_is_quoted_whole_not_split() -> None:
    """A fault points at the start of a bad ordinate, not at a character inside it."""
    parsed = parse("POINT(1_000 0)")

    assert isinstance(parsed, SyntaxFault)
    assert parsed.token == "1_000"
    assert parsed.column == 7


@pytest.mark.parametrize(
    "wkt",
    ["LINEARRING(0 0, 1 0, 1 1, 0 0)", "POINT(1d 2)", "POINT(0x1p3 0)"],
    ids=["linearring", "java-float-suffix", "java-hex-float"],
)
def test_refuses_text_that_only_jts_reads(wkt: str) -> None:
    """Text that JTS reads but the standard does not define is refused.

    JTS reads numbers as Java does, with type suffixes and hexadecimal, and it documents
    `LINEARRING` as a non-standard tag.
    """
    assert isinstance(parse(wkt), SyntaxFault)


def test_the_non_finite_extension_is_opt_in_not_default() -> None:
    """`"NaN"` and `"Inf"`, in any case, are read only when the caller asks for them."""
    for wkt in ("POINT(NaN NaN)", "POINT(-Inf 0)"):
        assert isinstance(parse(wkt), SyntaxFault), wkt
        assert isinstance(parse(wkt, parse_ordinate=decimal_or_non_finite), Point), wkt


@pytest.mark.parametrize("wkt", ["", " \n\t"], ids=["empty", "whitespace"])
def test_reports_text_without_a_geometry(wkt: str) -> None:
    """Text without a geometry gets a fault, so an empty file does not raise."""
    parsed = parse(wkt)

    assert isinstance(parsed, SyntaxFault)
    assert (parsed.column, parsed.token) == (1, None)


def test_ignores_newlines_and_tabs_between_tokens() -> None:
    """Whitespace between tokens is not significant, so text from a file parses."""
    parsed = parse(" \n\tPOINT\n(1\n2)\n")

    assert parsed == Point(dim=Dim.XY, coordinate=(1.0, 2.0))


def test_quotes_a_byte_order_mark() -> None:
    """The fault quotes the mark, which is invisible where the text is displayed."""
    parsed = parse("\ufeffPOINT(1 2)")

    assert isinstance(parsed, SyntaxFault)
    assert (parsed.column, parsed.token) == (1, "\ufeffPOINT")


def test_overlapping_parses_do_not_mix() -> None:
    """Threads share a parser, so a parse in the middle of another changes neither."""
    template = (
        "GEOMETRYCOLLECTION {0} (POINT {0} ({1}), LINESTRING {0} ({1}, {1}),"
        " POLYGON {0} (({1}, {1})), MULTIPOINT {0} (({1}), ({1})),"
        " MULTILINESTRING {0} (({1}, {1})), MULTIPOLYGON {0} ((({1}, {1}))))"
    )
    outer, inner = template.format("Z", "1 2 3"), template.format("M", "4 5 6")
    expected_outer, expected_inner = parse(outer), parse(inner)
    inners: set[object] = set()

    # Python calls this at each function call and return during the outer parse, so
    # the overlaps do not depend on when threads switch.
    def interrupt(*_: object) -> None:
        inners.add(parse(inner))

    previous = sys.getprofile()
    sys.setprofile(interrupt)

    try:
        parsed = parse(outer)
    finally:
        sys.setprofile(previous)

    assert parsed == expected_outer
    assert inners == {expected_inner}
