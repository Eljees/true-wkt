---
status: "accepted"
date: 2026-12-24
decision-makers: Chuck Daniels
---

# Read WKT with a Grammar

## Context and Problem Statement

This library turns Well-Known Text (WKT), e.g., `POINT(1 2)`, into a geometry. OGC
06-103r4 defines the text in Section 7.2 as a grammar: a list of productions, each of
which says what one part of the text consists of. The library should follow the
standard, and say where a bad text goes wrong
([ADR-0005](0005-write-a-new-wkt-reader.md)), and the text may come from an untrusted
source, e.g., a web request. How should the library read the text, so that a maintainer
can check it against the standard, and a user can tell what is wrong with a bad text?

## Decision Drivers

* **Traceability.** Should let a maintainer compare the code with the standard's
  productions, one by one.
* **Clear faults.** Should say what is wrong with a bad text, and where.
* **Untrusted text.** Should not let a short text take a long time to read.
* **Install size.** Should add little to an application's environment, because reading a
  short text is a small part of what an application does.

## Considered Options

* A regular expression for each geometry type
* A hand-written recursive-descent parser
* A lark LALR grammar

## Decision Outcome

Chosen option: "A lark LALR grammar", because it is the only option whose source has the
same form as the standard's productions (**Traceability**), and it also meets the other
drivers.

* `wkt.lark` contains the grammar, built from the productions of Section 7.2. It
  describes the text's structure: keywords, parentheses, commas, and nesting.
* The grammar has one set of productions, where the standard has one for each coordinate
  type (`Z`, `M`, `ZM`, and none). `parse()` checks after the grammar that a geometry's
  coordinates all contain the same ordinates.
* The grammar finds where each ordinate starts and ends, and a function called an
  ordinate parser decides whether it is a number. The caller chooses between two:
  `decimal`, the default, which follows the standard, and `decimal_or_non_finite`, which
  also accepts words such as `nan` and `inf`. Whether a caller can supply an ordinate
  parser of their own is outside the scope of this record.

The standard leaves some questions open, e.g., how characters become tokens.
[Conformance to the WKT standard](../conformance.md) says how the library answers them,
and where it departs from the standard on purpose.

### Consequences

* Good, because a maintainer can check a rule of `wkt.lark` against the production that
  it comes from.
* Good, because lark checks the grammar itself. In its strict mode, it refuses to build
  a parser from a grammar in which two rules compete for the same text, and it builds
  one from `wkt.lark`.
* Good, because the time to read a text grows in proportion to its length.
* Good, because the ordinate parser receives a bad ordinate whole, so a fault can quote
  it, e.g., `1_000`, and give its column.
* Bad, because the library depends on lark, and its maintainers have to know lark's
  notation.
* Bad, because the rule about a geometry's coordinates is in Python rather than in the
  grammar, so the grammar alone does not say everything that the library refuses.
* Bad, because lark runs in Python for each token, so a long text takes milliseconds
  where a compiled reader takes microseconds
  ([ADR-0005](0005-write-a-new-wkt-reader.md) gives times).

### Confirmation

* The tests in `tests/test_parse.py` read each geometry type and each tag, and check the
  faults for bad text.
* A test in `tests/test_parse.py` builds a parser from `wkt.lark` in lark's strict mode,
  so it fails when two rules compete for the same text.
* A review of a change to `wkt.lark` compares each changed rule with the production of
  Section 7.2 that it comes from, and `docs/conformance.md` records any departure.

## Pros and Cons of the Options

### A regular expression for each geometry type

* Good, because it needs only Python's standard library.
* Bad, because a geometry collection can contain further collections, to any depth, and
  Python's `re` cannot match nesting of any depth. Collections would need a second
  method.
* Bad, because a regular expression that does not match does not say where or why
  (**Clear faults**).
* Bad, because some regular expressions take exponential time on text that almost
  matches, so each one would have to be checked for that (**Untrusted text**).

### A hand-written recursive-descent parser

This is a set of Python functions, one for each part of the text, that call each other
as the parts nest.

* Good, because it needs only Python's standard library (**Install size**).
* Good, because the code controls every fault, so it can say exactly what is wrong
  (**Clear faults**).
* Bad, because the standard's productions are spread through the code that reads
  characters and builds geometries, so comparing the two means reading all of it
  (**Traceability**).
* Bad, because nothing checks that the functions agree with each other, as lark checks
  the rules of a grammar.

### A lark LALR grammar

The chosen option. [lark](https://github.com/lark-parser/lark) is a Python library that
builds a parser from a grammar. LALR is the kind of parser that it builds here, which
reads the text once, from left to right, without going back.

* Good, because the grammar is a file of its own, with rules that correspond to the
  standard's productions (**Traceability**).
* Good, because lark gives the position at which a text stops matching the grammar
  (**Clear faults**).
* Good, because reading the text once makes the time linear (**Untrusted text**).
* Good, because lark is written in Python and does not have required dependencies, so it
  adds about 0.35 MB (**Install size**).
* Bad, because it is a dependency, which the standard library options avoid.
