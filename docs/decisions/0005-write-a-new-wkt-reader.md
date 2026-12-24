---
status: "accepted"
date: 2026-12-24
decision-makers: Chuck Daniels
---

# Write a New WKT Reader

## Context and Problem Statement

Some services accept geometries from people as Well-Known Text (WKT), e.g., in a web
request, and have their own types for the geometries that they work with. Such a service
needs a reader mainly to check its input: to refuse a bad text with a clear reason,
rather than to guess what it means, and to hand over the geometry exactly as the text
gives it. A wrong guess gives an answer to a question that nobody asked, e.g.,
statistics for the wrong area.

Several Python libraries already read WKT: Shapely, pygeoif, geomet, and
wkb-wkt-converter. Each has bugs, as any library does, and a bug is a reason to
contribute a fix, not to write another library. A new one is justified only if an
existing library would have to be redesigned to do what such a service needs. What does
it need from a WKT reader, and does any existing library's design allow it?

## Decision Drivers

* **Strict by default.** Should refuse text that the standard, OGC 06-103r4, does not
  admit, unless the caller asks for it.
* **No dead end.** Should let a caller accept text that departs from the standard, e.g.,
  `nan` as an ordinate, through a parameter, rather than by editing the text first or
  forking the library.
* **Structured faults.** Should describe a bad text in fields that a program can use:
  where the text goes wrong, which part of it is wrong, and why.
* **Complete dimensions.** Should tell a height (`Z`) from a measure (`M`), and should
  read both together (`ZM`), because the standard defines all three.
* **Faithful result.** Should return the geometry that the text gives, without repairing
  it or refusing it for a reason that is not about the text, e.g., a ring that is not
  closed. A caller can then decide what to do about it.
* **Typed geometry.** Should return the geometry as Python objects whose types say what
  they contain, so that a type checker can check the code that uses them.
* **Small scope.** Should read WKT and do nothing else, so that an application does not
  take on features that it does not use.
* **Small install.** Should add little to an application's environment.

## Considered Options

* Use an existing library as it is
* Contribute to an existing library
* Write a new library

## Decision Outcome

Chosen option: "Write a new library", because each existing library conflicts with at
least two of the drivers, always including **Strict by default** and **Small scope**, in
ways that cannot be fixed without breaking its current users or changing its purpose.
Problems that a compatible pull request could fix are left out of the comparison, or
marked "could be added", because they are reasons to contribute, not to write another
library.

| Driver | Shapely 2.2.0 | pygeoif 1.6.0 | geomet 1.1.0 | wkb-wkt-converter 0.6.3 |
| --- | --- | --- | --- | --- |
| **Strict by default** | no | no | no | no |
| **No dead end** | could be added | could be added | could be added | could be added |
| **Structured faults** | could be added | could be added | could be added | could be added |
| **Complete dimensions** | yes | no | could be added | yes |
| **Faithful result** | no | no | yes | yes |
| **Typed geometry** | yes | yes | could be added | no |
| **Small scope** | no | no | no | no |
| **Small install** | no | yes | yes | yes |

"No" means that a fix would change what the library's users get today, or what the
library is for. [More Information](#more-information) gives the evidence for each row.

### Consequences

* Good, because the library can take each driver as a rule from the start, without
  breaking existing users.
* Good, because an application that only reads WKT does not have to install a geometry
  library.
* Bad, because there is one more WKT reader to maintain, with bugs of its own, and users
  of the existing libraries do not benefit from it.
* Neutral, because the library is not for every application that reads WKT. One that
  already uses a geometry library should read WKT with that library, because it needs
  the geometry in that library's types.
* Bad, because a reader written in Python is slower than one in a compiled language.
  That does not matter to an application that reads one geometry at a time, e.g., from a
  web request, but one that loads many thousands of geometries should use Shapely. Speed
  is not a driver, because the existing libraries are already fast enough for most uses,
  so it is not a reason to write another.

### Confirmation

A review of a change to the public API checks it against the drivers. In particular, a
feature that does not help to read WKT is outside the library's scope.

## Pros and Cons of the Options

### Use an existing library as it is

* Good, because there is nothing to write or maintain.
* Good, because it is the right choice for an application that already uses one of them
  for something else, or that loads geometries in bulk, for which Shapely is much
  faster.
* Bad, because none of them meets **Strict by default**, **No dead end**, **Structured
  faults**, or **Small scope**.

### Contribute to an existing library

* Good, because the library's current users would benefit, and there would not be
  another reader to maintain.
* Good, because it is the right way to fix a bug, and to add what the comparison marks
  "could be added".
* Bad, because refusing text by default that a library reads today breaks the users who
  rely on it (**Strict by default**).
* Bad, because pygeoif's users get a height where the text has a measure, and a closed
  ring where the text has an open one, so **Complete dimensions** and **Faithful
  result** mean changing both results.
* Bad, because wkb-wkt-converter, which is the closest to what we need, exists to turn
  one format into another. It returns Well-Known Binary (WKB), so **Typed geometry**
  means adding a geometry model that its own purpose does not need.
* Bad, because each library's scope is its purpose, and Shapely's size comes from GEOS
  and NumPy, which it is built on. A contribution cannot remove either (**Small scope**,
  **Small install**).

### Write a new library

The chosen option.

* Good, because it can meet every driver.
* Bad, because it starts without users, and without the testing that years of use give.

## More Information

This is what each library does, checked on 2026-12-24 by reading its source and running
it.

**Strict by default.** Each one reads text that the standard does not admit, and does
not have a setting that refuses it. A setting could be added, but refusing the text by
default would break the users who read it today:

| Text | Why the standard does not admit it | Read by |
| --- | --- | --- |
| `POINT(1 2 3)` | three ordinates need a tag, e.g., `Z` | Shapely, pygeoif, geomet |
| `MULTIPOINT(0 0, 1 1)` | each point needs parentheses | all four |
| `MULTIPOINT((0 0), 1 1)` | the second point needs parentheses | pygeoif, geomet, wkb-wkt-converter |
| `POINT(nan 0)`, `POINT(-inf 0)` | a number consists of digits | Shapely, geomet |
| `SRID=4326;POINT(1 2)` | the prefix is an addition of PostGIS | pygeoif, geomet, wkb-wkt-converter |
| `LINEARRING(0 0, 1 0, 1 1, 0 0)` | it is not one of the standard's geometry types | Shapely, pygeoif |

**No dead end.** None has a parameter that changes which text it accepts. Shapely's
`from_wkt()` takes `on_invalid`, which says what to do about an invalid text or
geometry, but not which text is valid. For example, pygeoif and wkb-wkt-converter refuse
`POINT(nan 0)`, and a caller who needs to read it cannot ask them to. An optional
parameter could be added to each library without breaking its users.

**Structured faults.** Each one raises an exception that contains only a message. For
`LINESTRING(0 0, abc 1)`, the messages are:

| Library | Message |
| --- | --- |
| Shapely | `ParseException: Expected number but encountered word: 'abc'` |
| pygeoif | `Cannot parse LINESTRING(0 0, ABC 1)` |
| geomet | `could not convert string to float: 'abc'` |
| wkb-wkt-converter | `invalid WKT: expected number at position 16, got "abc 1)"` |

Only wkb-wkt-converter says where `abc` is, and a program has to take the position out
of the message. Fields could be added to each library's exceptions without breaking its
users.

**Complete dimensions.** Shapely and wkb-wkt-converter read `Z`, `M`, and `ZM`.
pygeoif's points have at most three ordinates, the third of which is a height, so it
reads `POINT M (1 2 3)` as `POINT Z (1 2 3)`. geomet refuses all three tags, and does
not say what the third number of an untagged point means, but it could read the tags and
add the dimension to the `dict` that it returns, as it does for the SRID.

**Faithful result.** For `POLYGON((0 0, 1 0, 1 1, 0 1))`, whose ring is not closed,
pygeoif adds a fifth vertex, and Shapely refuses the text. geomet and wkb-wkt-converter
return the four vertices.

**Typed geometry.** Shapely and pygeoif return objects of a class for each geometry
type. geomet returns a GeoJSON-style `dict` without type annotations, but it could
describe that `dict` with a `TypedDict` without changing what its users get.
wkb-wkt-converter returns `bytes`, because WKB is what it is for.

**Small scope.** Reading WKT is one feature among several:

| Library | What else it does |
| --- | --- |
| Shapely | geometry operations, e.g., intersections and buffers, through the GEOS library |
| pygeoif | geometry and feature classes that provide `__geo_interface__`, convex hulls, centroids, and test data for Hypothesis |
| geomet | converts between WKT, WKB, GeoJSON, Esri JSON, and GeoPackage geometries, with a command-line tool |
| wkb-wkt-converter | converts between WKT and WKB in both directions, and edits the SRID of a WKB geometry |

**Small install.** These are the installed sizes with dependencies, without bytecode,
for Python 3.11 on Linux x86_64: Shapely 65 MB, of which NumPy is 57 MB,
wkb-wkt-converter 0.59 MB, geomet 0.55 MB, and pygeoif 0.28 MB. Where NumPy is already
installed, Shapely adds only about 8 MB, or 5 MB on macOS.

**Speed.** This is the time to read a text, on an Apple silicon Mac with Python 3.11:

| Reader | A point | A polygon with 1,001 vertices |
| --- | --- | --- |
| wkb-wkt-converter | 0.1 us | 0.03 ms |
| Shapely | 1.3 us | 0.07 ms |
| pygeoif | 1.2 us | 1.0 ms |
| geomet | 5.6 us | 4.8 ms |
| This library, at commit `acee1dc` | 13 us | 6.6 ms |

**Not considered further.** [parsewkt](https://github.com/cleder/parsewkt) also reads
WKT with a parser generated from a grammar, but it is not maintained. Its last release
was in 2013, its repository is archived, and it fails to import on Python 3.11 with the
newest release of grako, the library that generated its parser. The PyPI packages
simple-wkt and wktgeo read WKT with Shapely, and custom-wkt has only a compiled build
for Python 3.6 on macOS.
