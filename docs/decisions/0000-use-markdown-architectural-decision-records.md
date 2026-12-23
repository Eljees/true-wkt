---
status: "accepted"
date: 2026-12-23
decision-makers: Chuck Daniels
---

# Use Markdown Architectural Decision Records

## Context and Problem Statement

This repo needs to record architecture decisions from the start, because its design (the
grammar, the rules for reading coordinates, and the scope) is being settled before the
first release. Which format and structure should these records follow?

## Decision Drivers

* Should not require tooling beyond a text editor to author, read, or maintain.
* Should be a well-established, widely recognized community standard rather than a
  bespoke house format, so contributors (and any future readers) already know the shape.
* Should have a structured place to record considered-and-rejected alternatives and why,
  not just the final choice, because a reader who prefers a rejected alternative needs
  the reasons.

## Considered Options

* [MADR](https://adr.github.io/madr/) 4.0.0: Markdown Architectural Decision Records
*
  [Michael Nygard's template](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions):
  the original ADR format
*
  [Sustainable Architectural Decisions](https://www.infoq.com/articles/sustainable-architectural-design-decisions/):
  the Y-Statements
* Formless: no conventions for file format or structure

## Decision Outcome

Chosen option: "MADR 4.0.0", because it is a plain-markdown, tool-independent format
backed by an actively maintained project, its structure is detailed enough to capture
considered alternatives and their tradeoffs rather than just the outcome, and adopting
it costs nothing beyond copying its template.

### Consequences

* Good, because every ADR records the options considered and why each was rejected, not
  just the final choice.
* Good, because a text editor is all it takes to author or read one.
* Bad, because MADR's own quick-start convention (`docs/decisions/`, `nnnn-title.md`)
  has to be established once in this repo.

## Pros and Cons of the Options

### MADR 4.0.0

<https://adr.github.io/madr/>

* Good, because it is actively maintained (its latest commit is from 2026-12-04) and
  versioned under Semantic Versioning. 4.0.0, released 2024-09-17, is its latest
  release.
* Good, because it separates "Considered Options" from "Pros and Cons of the Options"
  from "Decision Outcome", making a decision's reasoning easy to scan without tooling.
* Good, because its own documentation gives a plain, tool-free quick start: copy the
  template into `docs/decisions/`, and copy it again to `nnnn-title.md` for each new
  record.
* Neutral, because it offers several template weights (full, minimal, bare,
  bare-minimal). This repo uses the full template, since these records will often need
  to justify a choice among several real alternatives.

### Michael Nygard's template

* Good, because it is the simplest possible format: Title, Status, Context, Decision,
  Consequences.
* Bad, because it does not have a structured place to record considered-and-rejected
  alternatives, which is a routine need for the decisions ahead of this repo.

### Sustainable Architectural Decisions (Y-Statements)

* Good, because a Y-statement is extremely compact: a single sentence.
* Bad, because that compactness is a poor fit for decisions with several real
  alternatives and non-obvious tradeoffs, which is most of what this repo needs to
  record.

### Formless

* Good, because it does not require any setup.
* Bad, because it does not produce a consistent, scannable record across many decisions,
  or give future readers a structure to rely on.
