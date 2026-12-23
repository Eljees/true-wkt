---
status: "accepted"
date: 2026-12-23
decision-makers: Chuck Daniels
---

# Name the Project true-wkt

## Context and Problem Statement

This project is a Python library that reads Well-Known Text (WKT), the text format for
geometries that OGC 06-103r4 defines in Section 7.2. Many geospatial libraries read some
form of WKT, and each decides for itself which departures from the standard to accept.
The name should tell users that this library follows the standard, and should not clash
with names that code working with WKT already uses. What name does both?

## Decision Drivers

* **Strictness.** Should say that the library reads WKT as the standard defines it.
* **Plain reading.** Should make sense to someone who does not get the pun, if it has
  one.
* **Discoverability.** Should include "wkt", so someone searching PyPI or GitHub for a
  WKT parser finds it.
* **Import collision.** Should not import as `wkt`, because `from shapely import wkt`
  binds that name, and `wkt` is the usual name for a variable that contains a WKT
  string.
* **Availability.** Should be free on PyPI and GitHub.

## Considered Options

* `flat-wkt`
* `good-wkt`
* `silly-point`
* `sticky-wkt`
* `true-wkt`
* `wkt-gate`
* `wkt-keeper`
* `wkts`

## Decision Outcome

Chosen option: "`true-wkt`", because it is the only option that states **Strictness**,
and it does so even without the pun (**Plain reading**). WKT reads as "wicket", and in
cricket a true wicket is a pitch with even, predictable bounce, so the name reads as
strict, valid WKT. A reader who does not know cricket still reads "true WKT". The
repository and the distribution are `true-wkt`, and the import package is `true_wkt`.

### Consequences

* Good, because the name commits the project to read whatever WKT it covers as the
  standard defines it, which makes a departure easy to question in review.
* Neutral, because the documentation imports names from `true_wkt`, or `true_wkt`
  itself, and never uses the alias `wkt` (**Import collision**).

### Confirmation

Before the first release, a maintainer checks that PyPI still does not have a project
named `true-wkt`, or `truewkt`, which PyPI would treat as too similar to allow both. If
it has one, a new record replaces this one before the release.

## Pros and Cons of the Options

### flat-wkt

* Good, because a flat wicket is an easy pitch for batting, so the name suggests a
  library that is easy to use.
* Bad, because "flat" also reads as two-dimensional, and the library reads `Z` and `M`
  coordinates too (**Plain reading**).

### good-wkt

* Good, because "on a good wicket" means in a favorable position, and without the pun
  the name still suggests valid WKT.
* Bad, because "good" does not say what the text is measured against, while "true"
  suggests the standard (**Strictness**).

### silly-point

* Good, because it puns on `POINT` with the name of a fielding position close to the
  batter.
* Bad, because it does not include "wkt" (**Discoverability**), and "silly" does not
  suit a strict parser (**Strictness**).

### sticky-wkt

* Good, because "sticky wicket" is a familiar phrase, also outside cricket, so readers
  get the pun.
* Bad, because a sticky wicket is a pitch with unpredictable bounce, and the phrase
  means a difficult situation, which is the opposite of **Strictness**.

### true-wkt

The chosen option.

* Good, because it satisfies every decision driver.

### wkt-gate

* Good, because a wicket is literally a small gate, and a parser is a gate for untrusted
  text.
* Bad, because "gate" suggests a library that only accepts or refuses WKT, rather than
  one that returns the geometry (**Plain reading**).

### wkt-keeper

* Good, because a wicket-keeper is a familiar cricket role, so the pun is easy to get.
* Bad, because "keeper" suggests a library that stores WKT rather than one that reads it
  (**Plain reading**).
* Bad, because it does not say anything about the standard (**Strictness**).

### wkts

* Good, because it is short, and it is the abbreviation for wickets on a cricket
  scorecard.
* Bad, because it is one letter away from `wkt`, an existing package on PyPI that
  generates WKT, so a typo installs the wrong one.
* Bad, because without the pun it reads only as the plural of WKT (**Plain reading**),
  and it does not say anything about the standard (**Strictness**).

## More Information

Checked on 2026-12-23: every considered option, and `truewkt`, was free on PyPI, and a
search of GitHub's repositories for `true-wkt` and for `truewkt` found nothing.

These names were not considered further: `howzat`, which an unrelated package on PyPI
already uses, and names built on the whole word "wicket", e.g., `wicket` and
`wicketkeeper`, because [Wicket](https://github.com/arthur-e/Wicket), a JavaScript
library for WKT, already uses that pun.
