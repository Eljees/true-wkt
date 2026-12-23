# Conformance to the WKT standard

This document says which Well-Known Text (WKT) true-wkt accepts and refuses, compared
with **OGC 06-103r4**, *OpenGIS Implementation Standard for Geographic information -
Simple feature access - Part 1: Common architecture*, version 1.2.1, which the standard
says is also called ISO 19125.

WKT for geometry is **Clause 7**, and its whole grammar is in Section 7.2:

| Section | Contents |
| --- | --- |
| 7.2.1 | Introduction to the BNF: basic types, `<signed numeric literal>`, the coordinate-type rule, and case insensitivity |
| 7.2.2 | Productions for two-dimensional geometry |
| 7.2.3 | Productions for three-dimensional (`Z`) geometry |
| 7.2.4 | Productions for two-dimensional measured (`M`) geometry |
| 7.2.5 | Productions for three-dimensional measured (`ZM`) geometry |
| 7.2.6 | Examples |

Clause 6 defines the geometries that the text describes. The standard is available from
the [OGC standard page](https://www.ogc.org/standards/sfa/) and the
[Internet Archive](https://archive.org/details/ogc-06-103r4).

## Geometry types

`<geometry tagged text>` in Section 7.2.2 defines ten types. true-wkt reads seven of
them:

| Type | Status |
| --- | --- |
| `POINT` | read |
| `LINESTRING` | read |
| `POLYGON` | read |
| `MULTIPOINT` | read, in both forms |
| `MULTILINESTRING` | read |
| `MULTIPOLYGON` | read |
| `GEOMETRYCOLLECTION` | read, nested to any depth |
| `TRIANGLE` | **refused** |
| `POLYHEDRALSURFACE` | **refused** |
| `TIN` | **refused** |

`TRIANGLE` uses `<polygon text>`, and `POLYHEDRALSURFACE` and `TIN` both use
`<polyhedralsurface text>`, which is a list of `<polygon text>`.

## Text features

| Feature | Status |
| --- | --- |
| Keywords in any case (Section 7.2.1: "Well known text is case insensitive") | accepted |
| Extra whitespace between tokens, tabs included | accepted |
| `Z`, `M`, and `ZM` tags (Sections 7.2.3 to 7.2.5) | read, and recorded as `Dim` |
| A tag without a space before it (`POINTZ`), as in the note in Section 7.2.6 | accepted |
| `EMPTY` for every type that true-wkt reads, with or without a tag | read |
| Three ordinates without a tag | read as `Z` |
| Four ordinates without a tag | read as `ZM` |
| Parenthesized `MULTIPOINT((0 0), (1 1))`, the only form in Section 7.2.2 | accepted |
| Bare `MULTIPOINT(0 0, 1 1)`, which is not in the BNF | accepted as an extension |
| A multipoint that mixes the two forms | refused |
| A signed numeric literal with an exponent (Section 7.2.1) | accepted |
| Empty parentheses (`POINT()`) | refused, because the standard writes `EMPTY` |

Section 7.2.2 builds `<multipoint text>` from `<point text>`, which has parentheses of
its own, so the BNF has only the parenthesized form. true-wkt also accepts the bare
form, because GEOS and PostGIS read it.

## Rules checked outside the grammar

| Rule | Where | Why it is not in the grammar |
| --- | --- | --- |
| Every coordinate of a geometry contains the same ordinates, those of its tag | `_check_dimension` in `parse.py` | The rule relates one coordinate to the next, which a context-free grammar can do only with a separate set of rules for each tag. |
| Every member of a collection has the collection's dimension | `_check_dimension` in `parse.py` | The same reason. |
| An ordinate is a number | `decimal` in `coordinates.py` | The grammar takes everything between two delimiters as one token, so a fault can quote a bad ordinate whole. Splitting `1_000` into a valid `1` and a rest would report the wrong fault. |

The first two rules come from a note in Section 7.2.1:

> All productions are segregated by coordinate type. This means that any two
> subelements of any element will always have the same coordinate type, which will be
> the coordinate type of the larger containing element.

The standard applies the note by writing a separate set of productions for each
coordinate type (Sections 7.2.2 to 7.2.5). true-wkt has one set, and checks the rule
after the parse. The grammar is then about a quarter of the size, and a fault can say
which coordinate breaks the rule.

## The standard does not define a lexer

The geometry productions are written in terms of tokens, but the standard does not say
how characters become tokens. It defines `<space>`, but uses it only in `<special>`,
which lists the characters allowed inside a *name*, and no geometry production uses it.
The words "whitespace", "white space", and "blank" do not appear in the document.

Read literally, with nothing added, the productions give:

| Text | Ways to read it |
| --- | --- |
| `POINT(12)` | 1, the point `(1, 2)` |
| `POINT(123)` | 2, `(1, 23)` and `(12, 3)` |
| `POINT(1234)` | 3 |
| `POINT(10 10)` | **0** |

The last row is an example from the standard's own Table 6. So every implementation has
to add a lexer that the standard does not describe, and that choice decides what a text
means.

### The lexer that true-wkt uses

> Delimiters are whitespace, `(`, `)`, and `,`. Whitespace separates tokens and is
> otherwise insignificant. A coordinate token is the longest run of characters that are
> not delimiters, and is checked as a `<signed numeric literal>` only once it is
> complete. Keywords are matched without regard to case wherever the grammar expects
> one.

With this rule, there is exactly one way to split any text into tokens:

| Text | Read literally | With this lexer |
| --- | --- | --- |
| `POINT(123)` | 2 ways | one token, so one ordinate: **refused** |
| `POINT(1234)` | 3 ways | one token, so one ordinate: **refused** |
| `POINT(10 10)` | 0 ways | two tokens: accepted as `(10, 10)` |
| `POINT(1 2)` | 0 ways | two tokens: accepted as `(1, 2)` |

true-wkt refuses `POINT(123)` because the standard does not say which of the two
readings is right, and picking one silently could give a caller the wrong point.

The alternative is maximal munch: take the longest prefix that is already a valid
`<signed numeric literal>`. It also reads each of these texts in one way, but true-wkt
does not use it, for two reasons.

**It is inconsistent about what separates two ordinates:**

| Text | Maximal munch | This lexer |
| --- | --- | --- |
| `POINT(123)` | `['123']`: one token, refused | `['123']`: one token, refused |
| `POINT(1-2)` | `['1', '-2']`: two tokens, **accepted as `(1, -2)`** | `['1-2']`: one token, refused |

With maximal munch, whether two ordinates need whitespace between them depends on
whether the second one starts with a sign. With the delimiter rule, only a delimiter
separates two ordinates.

**It reports a bad ordinate from inside the ordinate:**

| Text | Maximal munch | This lexer |
| --- | --- | --- |
| `POINT(1_000 0)` | `['1']`, then it stops at `_`, so the fault is an unexpected character in the middle of the ordinate | `['1_000', '0']`, so the fault is "a coordinate must not use digit separators; got '1_000'." |

The cost of the delimiter rule is that true-wkt refuses `POINT(1-2)`, which the BNF
accepts.

### How other work treats the missing lexer

OGC's [opengeospatial/wkt](https://github.com/opengeospatial/wkt) repository is for "a
standalone reference describing the Well-known Text Representation of Geometry". Its
[issue 4](https://github.com/opengeospatial/wkt/issues/4), *Ambiguous decimal
separator*, reports that a comma is both a decimal point and a separator, and proposes
to accept only the period, as true-wkt does. No issue there reports the missing lexer.
OGC GeoSPARQL (22-047r1) normatively references ISO 19125-1 and does not define a lexer
either. OGC is restructuring Simple Features into three parts, the second of which is
WKT, but declares the restructuring backward compatible, without normative changes
beyond deprecating Annotation Text.

In practice, the closest thing to a specification of the lexer is JTS's `WKTReader`,
whose approach GEOS, and Shapely through GEOS, follow. Its documentation includes a
grammar of its own. Its lexer reads letters, digits, `-`, `+`, and `.` as parts of a
word, and the characters from 0 to the space as whitespace, so parentheses and commas
delimit words. It reports a bad ordinate as "Invalid number: " followed by the whole
word. So JTS made the same two choices as true-wkt: only delimiters separate ordinates,
and a fault quotes a bad ordinate whole.

JTS's grammar has the seven types that true-wkt reads, and `LINEARRING`. It does not
have `TRIANGLE`, `TIN`, or `POLYHEDRALSURFACE`.

true-wkt and JTS differ on these texts:

| Text | JTS | true-wkt |
| --- | --- | --- |
| `POINT(NaN NaN)`, `POINT(-Inf 0)` | accepted, and documented | refused by default, and accepted with `decimal_or_non_finite` |
| `POINT(1d 2)`, `POINT(0x1p3 0)` | accepted, because its number is "a Java-style floating-point number", which can have a type suffix or be hexadecimal | refused, because a `<signed numeric literal>` can do neither |
| `LINEARRING(0 0, 1 0, 1 1, 0 0)` | accepted as a documented non-standard tag | refused |
| `MULTIPOINT(EMPTY, (1 1))` | accepted, because its `CoordinateSingleton` can be `EMPTY` | refused |
| `POINT(1_000 0)` | refused in the middle of the ordinate, because `_` is not part of a word | refused, with the whole ordinate quoted |

For the first two rows, JTS accepts what Java reads as a number. true-wkt accepts what
the standard defines, and a caller can ask for the words `nan` and `inf` as well.

## Deliberate differences from the BNF

The geometry BNF accepts each of these texts and true-wkt refuses it, or the reverse:

* **A comma as a decimal point.** Section 7.2.1 defines
  `<decimal point> ::= <period> | <comma>`, while Section 7.2.2 separates points with
  `<comma>`, and nothing tells the two apart. true-wkt accepts only the period, because
  a rule that accepts the comma has to decide what `LINESTRING(1 2,3 4)` means, which
  other readers accept as two points.

  There are two ways to decide, and they disagree. Maximal munch reads
  `LINESTRING(1 2,3,4 5,6)` as the points `(1, 2.3)` and `(4, 5.6)`. Requiring
  whitespace after a comma that separates two points makes the same text an error,
  because `2,3,4` is then one token with two decimal points. The standard does not
  choose between them.
* **`EMPTY` as a member of a multipoint.** `<multipoint text>` is built from
  `<point text>`, which can be `<empty set>`, so the BNF accepts
  `MULTIPOINT(EMPTY, (1 1))`. true-wkt refuses it, because an empty member does not have
  a position.
* **Ordinates that are not finite.** A `<signed numeric literal>` cannot be the
  word `nan` or `inf`, but GEOS and PostGIS read and write both. The caller chooses:
  `decimal`, the default, follows the standard, and `decimal_or_non_finite` accepts
  both.
* **Two ordinates without whitespace between them.** The BNF accepts `POINT(1-2)`, and
  true-wkt refuses it, as "The lexer that true-wkt uses" explains.

A literal too large for a 64-bit float, e.g., in `POINT(1e400 0)`, is not a difference.
The text is well formed, so true-wkt accepts it as infinity, and leaves judging the
value to the caller.

Two other texts that may look like differences are not:

* **A number without digits.** Section 7.2.1 defines
  `<unsigned integer> ::= (<digit>)*`, and `*` as "the optional use of multiple
  instances of that token", which true-wkt reads as one or more. The productions for
  lists write zero or more differently, with braces (`{<comma> <point>}*`). So
  `<unsigned integer>` has at least one digit, and true-wkt refuses `POINT(. 0)` and
  accepts `POINT(1. 0)` and `POINT(.5 0)`.
* **Square brackets.** Section 7.2.1 defines
  `<left delimiter> ::= <left paren>|<left bracket>`, but the geometry productions in
  Sections 7.2.2 to 7.2.5 use `<left paren>`. Clause 9, WKT for spatial reference
  systems, is what uses `<left delimiter>`. So true-wkt refuses `POINT[0 0]`.

## Geometry rules that true-wkt does not check

These rules belong to Clause 6, which defines geometries rather than text. true-wkt
reads the text as it is, and leaves these rules to the caller:

| Rule | What true-wkt does |
| --- | --- |
| A linear ring is closed: its first and last vertices are equal | accepts `POLYGON((0 0, 1 0, 1 1, 0 1))` |
| A linear ring has at least four vertices | accepts `POLYGON((0 0, 1 0, 0 0))` |
| A linestring has at least two vertices | accepts `LINESTRING(0 0)` |
| A polygon's rings do not cross, and its interior is connected (Section 6.1.11.1) | accepts `POLYGON((0 0, 1 1, 1 0, 0 1, 0 0))` |
| A multipoint is simple: no two of its points are equal | accepts `MULTIPOINT((0 0), (0 0))`, which the standard allows, because a multipoint need not be simple |

## Out of scope

* **Well-Known Binary** (Clause 8) and **WKT for spatial reference systems** (Clause 9),
  which are separate formats in the same standard
* **Curved types** from SQL/MM, e.g., `CIRCULARSTRING`, `COMPOUNDCURVE`, `CURVEPOLYGON`,
  `MULTICURVE`, and `MULTISURFACE`, which are not in the standard's
  `<geometry tagged text>`, and which true-wkt refuses
* **Extended WKT (EWKT)**, PostGIS's variant with an `SRID=` prefix, which true-wkt
  refuses
